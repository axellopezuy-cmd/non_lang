"""Lab 27 native stdin behavioral contract; committed red before implementation."""
import platform
import random
import subprocess
import tempfile
import unittest
from pathlib import Path

from non_lang.ir import CONST, HALT, LOAD64, Instruction, encode, run
from scripts.ir_differential_protocol import expected_native_bytes, expected_native_exit


class NativeStdinContract(unittest.TestCase):
    def test_exact_64_bytes_and_invalid_lengths_match_interpreter(self):
        machine = platform.machine().lower()
        if machine in ('x86_64', 'amd64'):
            from non_lang.ir_x86_64 import build
        elif machine in ('aarch64', 'arm64'):
            from non_lang.ir_arm64 import build
        else:
            self.skipTest('native backend requires x86-64 or ARM64')

        program = encode([Instruction(CONST, dst=0, imm=0),
                          Instruction(LOAD64, dst=1, a=0), Instruction(HALT, a=1)])
        rng = random.Random(20261218)
        valid = [bytes(64), bytes(range(64)), bytes([255]) * 64]
        valid += [rng.randbytes(64) for _ in range(8)]
        with tempfile.TemporaryDirectory() as directory:
            source, executable = Path(directory) / 'stdin.S', Path(directory) / 'stdin.elf'
            build(program, source, executable)
            for payload in valid:
                with self.subTest(architecture=machine, size=64, prefix=payload[:8].hex()):
                    expected = run(program, initial_memory=payload, diagnostic=True)
                    actual = subprocess.run([str(executable)], input=payload,
                                            capture_output=True, timeout=10, check=False)
                    self.assertEqual(actual.returncode, expected_native_exit(expected))
                    self.assertEqual(actual.stdout, expected_native_bytes(expected))
                    self.assertEqual(actual.stderr, b'')
            for length in (0, 63, 65, 66):
                with self.subTest(architecture=machine, size=length):
                    expected = run(program, initial_memory=bytes(length), diagnostic=True)
                    self.assertEqual(expected.kind, 'invalid_input')
                    self.assertEqual(expected.steps, 0)
                    actual = subprocess.run([str(executable)], input=bytes(length),
                                            capture_output=True, timeout=10, check=False)
                    self.assertEqual(actual.returncode, 202)
                    self.assertEqual(actual.stdout, b'')
                    self.assertEqual(actual.stderr, b'')


if __name__ == '__main__':
    unittest.main()
