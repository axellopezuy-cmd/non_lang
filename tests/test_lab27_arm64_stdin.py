"""Lab 27 ARM64 stdin integration: 88-case corpus, diagnostics and fragmented pipe."""
import hashlib
import json
import platform
import shutil
import subprocess
import re
import tempfile
import threading
import unittest
from pathlib import Path

from non_lang.ir import run
from non_lang import ir_arm64
from scripts.ir_differential_protocol import expected_native_bytes
from scripts.ir_lab26_nested_bubble_sort import corpus, make_program, SEEDS, N


@unittest.skipUnless(platform.machine().lower() in ("aarch64", "arm64") or
                     (shutil.which("qemu-aarch64") and shutil.which("aarch64-linux-gnu-gcc")),
                     "requires native ARM64 or qemu-aarch64 with cross compiler")
class Lab27Arm64StdinTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.exe = Path(self.temp.name) / "sort"
        values = [7] * 8
        self.code, _ = make_program(values, initialize=False)
        source = Path(self.temp.name) / "sort.s"
        source.write_text(ir_arm64.assembly(self.code, max_steps=993,
                                             stdin_memory=True))
        self.native = platform.machine().lower() in ("aarch64", "arm64")
        compiler = "gcc" if self.native else "aarch64-linux-gnu-gcc"
        subprocess.run([compiler, "-nostdlib", "-static", "-no-pie",
                        "-Wl,-e,_start", "-o", str(self.exe), str(source)],
                       check=True, capture_output=True)

    def command(self):
        return [str(self.exe)] if self.native else ["qemu-aarch64", str(self.exe)]

    def execute(self, payload):
        return subprocess.run(self.command(), input=payload,
                              capture_output=True, timeout=20)

    def test_same_executable_88_cases_and_hash(self):
        mask = (1 << 64) - 1
        fixed = (
            ("all_equal", [7] * 8),
            ("ascending", list(range(8))),
            ("descending", list(range(7, -1, -1))),
            ("duplicates", [7, 7, 5, 5, 3, 3, 1, 1]),
            ("extremes", [mask, 0, 1, mask, 9, 2, 3, 4]),
            ("large_distinct_descending", [mask - i for i in range(8)]),
            ("max_u64_first", [mask, 1, 2, 3, 4, 5, 6, 7]),
            ("max_u64_last", [1, 2, 3, 4, 5, 6, 7, mask]),
        )
        cases = [(seed, i, values) for seed in SEEDS
                 for i, values in enumerate(corpus(seed))]
        self.assertEqual(len(cases), 2 * N)
        cases += [("fixed:" + name, i, values)
                  for i, (name, values) in enumerate(fixed)]
        self.assertEqual(len(cases), 88)
        bytecode_sha = hashlib.sha256(self.code).hexdigest()
        exe_sha = hashlib.sha256(self.exe.read_bytes()).hexdigest()
        for seed, index, values in cases:
            with self.subTest(seed=seed, index=index):
                code, _ = make_program(values, initialize=False)
                self.assertEqual(code, self.code)
                payload = b"".join(x.to_bytes(8, "little") for x in values)
                reference = run(self.code, initial_memory=payload, max_steps=993)
                result = self.execute(payload)
                self.assertEqual(result.returncode, 0, (seed, index, result.stderr))
                self.assertEqual(result.stdout, expected_native_bytes(reference))
                self.assertEqual(result.stderr, b"")
                if seed == "fixed:large_distinct_descending":
                    self.assertEqual(reference.steps, 662)
                    print(json.dumps(dict(event="lab27_arm64_large_descending",
                                          interpreter_steps=reference.steps)), flush=True)
        self.assertEqual(hashlib.sha256(self.exe.read_bytes()).hexdigest(), exe_sha)
        print(json.dumps(dict(event="lab27_arm64_corpus_summary", cases=88,
                              bytecode_sha256=bytecode_sha,
                              executable_sha256=exe_sha, result="pass")), flush=True)

    def test_invalid_lengths_exit_202_zero_steps(self):
        for length in (0, 1, 63, 65, 66, 128):
            with self.subTest(length=length):
                result = self.execute(bytes([0xA5]) * length)
                self.assertEqual(result.returncode, 202, result.stderr)
                self.assertEqual(result.stdout, b"")
                self.assertEqual(result.stderr, b"NLIRDG01" + bytes(328))
                print(json.dumps(dict(event="lab27_arm64_invalid_length",
                                      length=length, exit=202, steps=0)), flush=True)

    def test_fragmented_pipe_read(self):
        values = [7] * 8
        payload = b"".join(x.to_bytes(8, "little") for x in values)
        trace = Path(self.temp.name) / "read.trace"
        process = subprocess.Popen(["strace", "-e", "trace=read", "-o", str(trace), *self.command()],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE)
        def feed():
            try:
                process.stdin.write(payload[:13])
                process.stdin.flush()
                import time
                time.sleep(0.05)
                process.stdin.write(payload[13:37])
                process.stdin.flush()
                time.sleep(0.05)
                process.stdin.write(payload[37:])
                process.stdin.close()
            except BrokenPipeError:
                pass
        thread = threading.Thread(target=feed)
        thread.start()
        process.wait(timeout=20)
        thread.join(timeout=2)
        stdout = process.stdout.read()
        stderr = process.stderr.read()
        reference = run(self.code, initial_memory=payload, max_steps=993)
        self.assertEqual(process.returncode, 0, stderr)
        self.assertEqual(stdout, expected_native_bytes(reference))
        self.assertEqual(stderr, b"")
        positive = [int(n) for n in re.findall(r'read\(0, [^\n]*?\)\s+=\s+(\d+)', trace.read_text()) if int(n) > 0]
        if self.native:
            self.assertGreaterEqual(len(positive), 2, trace.read_text())
        self.assertEqual(sum(positive), 64)
        print(json.dumps(dict(event="lab27_arm64_fragmented_pipe",
                              chunks=[13, 24, 27], read_sizes=positive,
                              result="pass")), flush=True)


if __name__ == "__main__":
    unittest.main()
