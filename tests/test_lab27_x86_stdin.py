"""Lab 27 x86-64 stdin integration: exact 64-byte contract and full state."""
import platform
import subprocess
import re
import threading
import time
import tempfile
import unittest
from pathlib import Path

from non_lang.ir import run
from non_lang import ir_x86_64
from scripts.ir_differential_protocol import expected_native_bytes
from scripts.ir_lab26_nested_bubble_sort import make_program


@unittest.skipUnless(platform.machine().lower() in ("x86_64", "amd64"),
                     "requires native Linux x86-64")
class Lab27X86StdinTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.source = Path(self.directory.name) / "program.s"
        self.executable = Path(self.directory.name) / "program"
        base = [(1 << 64) - k for k in range(2, 10)]
        self.cases = (
            ("descending", base, 662),
            ("ascending", list(reversed(base)), 606),
            ("mixed", [base[i] for i in (3, 0, 5, 2, 7, 1, 6, 4)], 640),
        )

    def test_valid_fixed_inputs_match_full_interpreter_state(self):
        for name, values, expected_steps in self.cases:
            with self.subTest(case=name):
                program, _ = make_program(values, initialize=False)
                payload = b"".join(x.to_bytes(8, "little") for x in values)
                ir_x86_64.build(program, self.source, self.executable,
                                max_steps=993, stdin_memory=True)
                reference = run(program, max_steps=993, initial_memory=payload)
                native = subprocess.run([str(self.executable)], input=payload,
                                        capture_output=True, timeout=15)
                self.assertEqual(reference.steps, expected_steps)
                self.assertEqual(native.returncode, 0, native.stderr)
                self.assertEqual(native.stderr, b"")
                self.assertEqual(native.stdout, expected_native_bytes(reference))
                print(f"LAB27 x86 stdin {name}: interpreter_steps={reference.steps} "
                      f"native_exit={native.returncode} memory_bytes={len(payload)}",
                      flush=True)

    def test_fragmented_pipe_read(self):
        values = self.cases[0][1]
        program, _ = make_program(values, initialize=False)
        payload = b"".join(x.to_bytes(8, "little") for x in values)
        ir_x86_64.build(program, self.source, self.executable,
                        max_steps=993, stdin_memory=True)
        trace = Path(self.directory.name) / "read.trace"
        process = subprocess.Popen(["strace", "-e", "trace=read", "-o", str(trace), str(self.executable)],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE)
        def feed():
            try:
                for index, chunk in enumerate((payload[:13], payload[13:37], payload[37:])):
                    process.stdin.write(chunk)
                    process.stdin.flush()
                    if index < 2:
                        # Synchronize with observed read completion rather than
                        # relying on scheduling and a fixed sleep.
                        deadline = time.monotonic() + 5
                        while time.monotonic() < deadline:
                            trace_text = trace.read_text() if trace.exists() else ""
                            positive_reads = re.findall(r'read\\(0, [^\\n]*?\\)\\s+=\\s+([1-9]\\d*)', trace_text)
                            if len(positive_reads) >= index + 1:
                                break
                            time.sleep(0.01)
                        else:
                            raise AssertionError("timed out waiting for partial read")
                process.stdin.close()
            except BrokenPipeError:
                pass
        thread = threading.Thread(target=feed)
        thread.start()
        process.wait(timeout=15)
        thread.join(timeout=2)
        expected = run(program, max_steps=993, initial_memory=payload)
        self.assertEqual(process.returncode, 0)
        self.assertEqual(process.stdout.read(), expected_native_bytes(expected))
        self.assertEqual(process.stderr.read(), b"")
        positive = [int(n) for n in re.findall(r'read\(0, [^\n]*?\)\s+=\s+(\d+)', trace.read_text()) if int(n) > 0]
        self.assertGreaterEqual(len(positive), 2, trace.read_text())
        self.assertEqual(sum(positive), 64)
        print(f"LAB27 x86 fragmented stdin chunks=13,24,27 read_sizes={positive} result=pass", flush=True)

    def test_invalid_lengths_exit_202_before_any_ir_step(self):
        values = self.cases[0][1]
        program, _ = make_program(values, initialize=False)
        ir_x86_64.build(program, self.source, self.executable,
                        max_steps=993, stdin_memory=True)
        for length in (0, 1, 63, 65, 66, 128):
            with self.subTest(length=length):
                native = subprocess.run([str(self.executable)], input=bytes([0xA5]) * length,
                                        capture_output=True, timeout=15)
                self.assertEqual(native.returncode, 202)
                self.assertEqual(native.stdout, b"")
                self.assertEqual(len(native.stderr), 336)
                self.assertEqual(native.stderr[:8], b"NLIRDG01")
                self.assertEqual(native.stderr[8:328], bytes(320))
                self.assertEqual(int.from_bytes(native.stderr[328:336], "little"), 0)
                print(f"LAB27 x86 stdin invalid_length={length} exit=202 steps=0",
                      flush=True)


if __name__ == "__main__":
    unittest.main()
