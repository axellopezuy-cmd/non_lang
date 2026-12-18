"""Lab 23 red-first boundary tests: exact data-stack snapshots."""
import unittest
from non_lang.ir import Instruction as I, encode, run, CONST, HALT, PUSH, POP, CALL, RET, EQ, BR_IF, SUB, ADD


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

    def test_recursive_sum_three_preserves_each_activation(self):
        # Recursive sum(3): every activation saves its own n before CALL.
        program = [
            I(CONST, dst=0, imm=3),  # 0
            I(CALL, imm=4),          # 1
            I(HALT, a=0),            # 2
            I(HALT),                 # 3 unused
            I(PUSH, a=0),            # 4 save n
            I(CONST, dst=2, imm=0),  # 5
            I(EQ, dst=3, a=0, b=2),  # 6
            I(BR_IF, a=3, imm=14),   # 7 base case
            I(CONST, dst=2, imm=1),  # 8
            I(SUB, dst=0, a=0, b=2),# 9
            I(CALL, imm=4),          # 10 recurse
            I(POP, dst=2),           # 11 restore own n
            I(ADD, dst=0, a=0, b=2),# 12
            I(RET),                  # 13
            I(CONST, dst=0, imm=0),  # 14 base result
            I(POP, dst=2),           # 15 balance base frame
            I(RET),                  # 16
        ]
        result = run(encode(program), diagnostic=True)
        self.assertEqual(sum(range(1, 4)), 6)  # independent mathematical check
        self.assertEqual(result.exit_code, 6)
        self.assertEqual(result.registers[0], 6)
        self.assertEqual(result.dsp, 0)
        self.assertEqual(result.data_stack[:32], b"".join(
            n.to_bytes(8, "little") for n in (3, 2, 1, 0)))
        self.assertEqual(result.data_stack[32:], bytes(224))
        self.assertEqual(result.memory, bytes(256))
        print("LAB23_REF recursion-sum3 kind=halt steps=%d exit=%d regs=%s dsp=%d stack=%s" %
              (result.steps, result.exit_code, result.registers, result.dsp,
               result.data_stack[:32].hex()), flush=True)


if __name__ == "__main__":
    unittest.main()
