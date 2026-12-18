"""Lab 27: initial memory interface tests (reference interpreter only)."""
import unittest

from non_lang.ir import Instruction as I, HALT, LOAD64, encode, run, Result


class InitialMemoryTests(unittest.TestCase):
    def setUp(self):
        self.program = encode([I(HALT, a=0)])
        self.payload = bytes(range(64))

    def test_legacy_default_and_explicit_none_are_identical(self):
        old = run(self.program)
        explicit = run(self.program, initial_memory=None)
        self.assertEqual(old, explicit)
        self.assertEqual(old.memory, bytes(256))
        self.assertEqual(old.registers, (0,) * 8)
        self.assertEqual(old.steps, 1)

    def test_valid_memory_preload_and_zero_tail(self):
        outcome = run(self.program, initial_memory=self.payload)
        self.assertIsInstance(outcome, Result)
        self.assertEqual(outcome.memory, self.payload + bytes(192))
        self.assertEqual(outcome.registers, (0,) * 8)
        self.assertEqual(outcome.steps, 1)

    def test_same_bytecode_different_initial_memory(self):
        program = encode([I(LOAD64, dst=1, a=0), I(HALT, a=1)])
        a = run(program, initial_memory=bytes(64))
        b = run(program, initial_memory=bytes([7]) + bytes(63))
        self.assertEqual(a.registers[1], 0)
        self.assertEqual(b.registers[1], 7)
        self.assertNotEqual(a.memory, b.memory)
        self.assertEqual(a.steps, b.steps)

    def test_invalid_lengths_rejected_before_callbacks_and_execution(self):
        for n in (0, 63, 65, 128):
            with self.subTest(n=n):
                called = []
                with self.assertRaisesRegex(ValueError, "exactly 64 bytes"):
                    run(self.program, initial_memory=bytes(n),
                        on_control_event=lambda *args: called.append(args),
                        diagnostic=True)
                self.assertEqual(called, [])

    def test_wrong_types_rejected_as_interface_errors(self):
        for value in (bytearray(64), memoryview(bytes(64)), "x" * 64, [0] * 64, 1):
            with self.subTest(value=type(value).__name__):
                with self.assertRaisesRegex(TypeError, "must be bytes"):
                    run(self.program, initial_memory=value, diagnostic=True)

    def test_invalid_input_precedes_program_decode(self):
        with self.assertRaisesRegex(ValueError, "exactly 64 bytes"):
            run(b"", initial_memory=b"", diagnostic=True)


if __name__ == "__main__":
    unittest.main()
