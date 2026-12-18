"""Lab 27: external initial-memory contract (red before implementation)."""
import unittest

from scripts.ir_differential_protocol import expected_native_exit

from non_lang.ir import Instruction as I, encode, run, HALT, CONST, LOAD64, DiagnosticOutcome, Result


class Lab27InitialMemoryTests(unittest.TestCase):
    def setUp(self):
        self.halt = encode([I(HALT)])
        self.load = encode([I(CONST, dst=0, imm=0), I(LOAD64, dst=1, a=0), I(HALT, a=1)])

    def test_exact_64_bytes_are_preloaded_little_endian(self):
        data = (0x0102030405060708).to_bytes(8, "little") + bytes(56)
        result = run(self.load, initial_memory=data)
        self.assertIsInstance(result, Result)
        self.assertEqual(result.registers[1], 0x0102030405060708)
        self.assertEqual(result.memory[:64], data)
        self.assertEqual(result.memory[64:], bytes(192))

    def test_invalid_lengths_have_distinct_diagnostic_and_zero_steps(self):
        for size in (0, 63, 65, 66):
            with self.subTest(size=size):
                result = run(self.halt, initial_memory=bytes(size), diagnostic=True)
                self.assertIsInstance(result, DiagnosticOutcome)
                self.assertEqual(result.kind, "invalid_input")
                self.assertEqual(result.steps, 0)
                self.assertEqual(result.registers, (0,) * 8)

    def test_wrong_input_type_is_interface_error(self):
        for value in (None, "x" * 64, [0] * 64):
            with self.subTest(value=type(value).__name__):
                if value is None:
                    continue  # None means backward-compatible zero memory.
                with self.assertRaises(TypeError):
                    run(self.halt, initial_memory=value)

    def test_invalid_input_maps_to_native_exit_202(self):
        for size in (0, 63, 65, 66):
            with self.subTest(size=size):
                outcome = run(self.halt, initial_memory=bytes(size), diagnostic=True)
                self.assertEqual(expected_native_exit(outcome), 202)

    def test_default_behavior_remains_unchanged(self):
        result = run(self.halt)
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(result.memory, bytes(256))


if __name__ == "__main__":
    unittest.main()
