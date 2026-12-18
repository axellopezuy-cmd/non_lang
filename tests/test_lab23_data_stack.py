"""Lab 23 red-first boundary tests: exact data-stack snapshots."""
import unittest
from non_lang.ir import Instruction as I, encode, run, CONST, HALT, PUSH, POP


class Lab23DataStackTests(unittest.TestCase):
    def test_33rd_push_preserves_full_stack_and_pointer(self):
        value = 0x12345678
        base = [I(CONST, dst=0, imm=value)] + [I(PUSH, a=0) for _ in range(32)]
        before = run(encode(base + [I(HALT, a=0)]), diagnostic=True)
        after = run(encode(base + [I(PUSH, a=0), I(HALT, a=0)]), diagnostic=True)
        self.assertEqual(before.dsp, 256)
        self.assertEqual(before.data_stack, value.to_bytes(8, "little") * 32)
        self.assertEqual(after.kind, "error")
        self.assertEqual(after.dsp, before.dsp)
        self.assertEqual(after.data_stack, before.data_stack)
        self.assertEqual(after.registers, before.registers)
        self.assertEqual(after.memory, before.memory)
        self.assertEqual(after.steps, before.steps)

    def test_empty_pop_preserves_full_stack_and_pointer(self):
        before = run(encode([I(HALT)]), diagnostic=True)
        after = run(encode([I(POP, dst=0), I(HALT)]), diagnostic=True)
        self.assertEqual(after.kind, "error")
        self.assertEqual(after.dsp, before.dsp)
        self.assertEqual(after.data_stack, before.data_stack)
        self.assertEqual(after.registers, before.registers)
        self.assertEqual(after.memory, before.memory)
        self.assertEqual(after.steps, 1)


if __name__ == "__main__":
    unittest.main()
