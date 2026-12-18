"""Lab 22 ABI acceptance: order-sensitive four-argument reference case.

The reference interpreter supplies the complete observable state for later
native differential comparison; independent arithmetic checks the intended
meaning rather than trusting three engines to agree on a wrong answer.
"""
import unittest

from non_lang.ir import Instruction as I, encode, run, CONST, ADD, SUB, EQ, BR_IF, CALL, RET, HALT, LOAD64, STORE64


def positional_arguments_program():
    """Return v0 + 2*v1 + 4*v2 + 8*v3 using only existing IR instructions."""
    return encode([
        I(CONST, dst=0, imm=3),   # 0: positional argument 1
        I(CONST, dst=1, imm=5),   # 1: positional argument 2
        I(CONST, dst=2, imm=7),   # 2: positional argument 3
        I(CONST, dst=3, imm=11),  # 3: positional argument 4
        I(CALL, imm=6),          # 4
        I(HALT, a=0),            # 5
        I(ADD, dst=1, a=1, b=1), # 6: 2*v1
        I(ADD, dst=2, a=2, b=2), # 7: 2*v2
        I(ADD, dst=2, a=2, b=2), # 8: 4*v2
        I(ADD, dst=3, a=3, b=3), # 9: 2*v3
        I(ADD, dst=3, a=3, b=3), # 10: 4*v3
        I(ADD, dst=3, a=3, b=3), # 11: 8*v3
        I(ADD, dst=0, a=0, b=1), # 12
        I(ADD, dst=0, a=0, b=2), # 13
        I(ADD, dst=0, a=0, b=3), # 14
        I(RET),                  # 15
    ])



def nested_explicit_saves_program():
    """Two callers preserve distinct live values at offsets 0 and 8."""
    return encode([
        I(CONST, dst=0, imm=9),       # 0: main's live value
        I(CONST, dst=4, imm=0),       # 1: slot 0
        I(STORE64, a=4, b=0),        # 2: save 9
        I(CALL, imm=6),              # 3: outer
        I(LOAD64, dst=1, a=4),       # 4: recover main's 9
        I(HALT, a=0),                # 5: outer returned 11
        I(CONST, dst=0, imm=4),      # 6: outer's live value
        I(CONST, dst=5, imm=8),      # 7: slot 8
        I(STORE64, a=5, b=0),        # 8: save 4
        I(CONST, dst=0, imm=2),      # 9: inner argument
        I(CALL, imm=14),             # 10: inner
        I(LOAD64, dst=2, a=5),       # 11: recover outer's 4
        I(ADD, dst=0, a=0, b=2),     # 12: inner's 7 + 4 = 11
        I(RET),                      # 13
        I(CONST, dst=0, imm=7),      # 14: inner's return
        I(RET),                      # 15
    ])


def recursive_fixed_slot_overwrite_program():
    """Intentionally incorrect recursion: every frame reuses address zero."""
    return encode([
        I(CONST,dst=0,imm=3),      # 0: compute 3+2+1 (mathematical answer 6)
        I(CALL,imm=4),             # 1
        I(HALT,a=0),               # 2
        I(HALT),                   # 3: unused
        I(CONST,dst=1,imm=0),     # 4: fixed slot shared by all frames
        I(STORE64,a=1,b=0),       # 5: overwrites caller's saved value
        I(CONST,dst=2,imm=0),     # 6
        I(EQ,dst=3,a=0,b=2),      # 7
        I(BR_IF,a=3,imm=14),      # 8: base case
        I(CONST,dst=2,imm=1),     # 9
        I(SUB,dst=0,a=0,b=2),     # 10: n-1
        I(CALL,imm=4),            # 11
        I(LOAD64,dst=2,a=1),      # 12: gets overwritten zero
        I(ADD,dst=0,a=0,b=2),     # 13
        I(RET),                   # 14
    ])

class Lab22AbiReferenceTests(unittest.TestCase):
    def test_recursion_fixed_slot_negative(self):
        outcome = run(recursive_fixed_slot_overwrite_program())
        # Correct mathematical sum is 6, but shared fixed-slot storage
        # cannot preserve the live value for each recursive activation.
        self.assertEqual(sum(range(1, 4)), 6)
        self.assertEqual(outcome.registers, (0, 0, 0, 1, 0, 0, 0, 0))
        self.assertEqual(outcome.steps, 42)
        self.assertNotEqual(outcome.registers[0], 6)
        self.assertEqual(outcome.memory, bytes(256))
        self.assertEqual(outcome.exit_code, 0)
        print("LAB22_REF recursion-fixed-slot kind=halt steps=%d exit=%d regs=%s memory_nonzero=%d mathematical=6" %
              (outcome.steps, outcome.exit_code, outcome.registers,
               sum(x != 0 for x in outcome.memory)))

    def test_nested_explicit_saves_disjoint_slots(self):
        outcome = run(nested_explicit_saves_program())
        self.assertEqual(outcome.registers[0], 7 + 4)
        self.assertEqual(outcome.registers[1], 9)
        self.assertEqual(outcome.memory[:16],
                         (9).to_bytes(8, "little") + (4).to_bytes(8, "little"))
        self.assertEqual(outcome.memory[16:], bytes(240))
        self.assertEqual(outcome.exit_code, 11)
        self.assertEqual(outcome.steps, 16)
        print("LAB22_REF nested kind=halt steps=%d exit=%d regs=%s slots=%s" %
              (outcome.steps, outcome.exit_code, outcome.registers,
               (int.from_bytes(outcome.memory[:8], "little"),
                int.from_bytes(outcome.memory[8:16], "little"))))

    def test_positional_arguments_one_return(self):
        outcome = run(positional_arguments_program())
        self.assertEqual(outcome.registers[0], 3 + 2 * 5 + 4 * 7 + 8 * 11)
        self.assertEqual(outcome.registers, (129, 10, 28, 88, 0, 0, 0, 0))
        self.assertEqual(outcome.exit_code, 129)
        self.assertEqual(outcome.memory, bytes(256))
        self.assertEqual(outcome.steps, 16)
        print("LAB22_REF weighted4 kind=halt steps=%d exit=%d regs=%s memory_nonzero=%d" %
              (outcome.steps, outcome.exit_code, outcome.registers,
               sum(x != 0 for x in outcome.memory)))


if __name__ == "__main__":
    unittest.main()
