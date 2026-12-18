"""Lab 22 ABI acceptance: first positive vertical slice (reference interpreter).

No backend changes. A subsequent differential test must use this exact encoded
program and the complete reference outcome as its oracle.
"""
import unittest

from non_lang.ir import Instruction as I, encode, run, CONST, ADD, CALL, RET, HALT


def four_argument_sum_program():
    """v0..v3 are positional arguments; callee returns their sum in v0."""
    return encode([
        I(CONST, dst=0, imm=3),   # 0: argument 1
        I(CONST, dst=1, imm=5),   # 1: argument 2
        I(CONST, dst=2, imm=7),   # 2: argument 3
        I(CONST, dst=3, imm=11),  # 3: argument 4
        I(CALL, imm=6),          # 4: call sum4
        I(HALT, a=0),            # 5: observe v0
        I(ADD, dst=0, a=0, b=1), # 6: sum4
        I(ADD, dst=0, a=0, b=2), # 7
        I(ADD, dst=0, a=0, b=3), # 8
        I(RET),                  # 9
    ])


class Lab22AbiReferenceTests(unittest.TestCase):
    def test_four_arguments_one_return(self):
        # The reference interpreter is the executable oracle, not a
        # manually invented backend expectation.
        outcome = run(four_argument_sum_program())
        # Independent semantic check guards against a consistently wrong oracle.
        self.assertEqual(outcome.registers[0], 3 + 5 + 7 + 11)
        self.assertEqual(outcome.exit_code, outcome.registers[0] & 255)
        self.assertEqual(outcome.registers[1:4], (5, 7, 11))
        self.assertEqual(outcome.memory, bytes(256))
        self.assertEqual(outcome.steps, 10)
        print("LAB22_REF sum4 kind=halt steps=%d exit=%d regs=%s memory_nonzero=%d" %
              (outcome.steps, outcome.exit_code, outcome.registers,
               sum(x != 0 for x in outcome.memory)))


if __name__ == "__main__":
    unittest.main()
