"""Lab 22 ABI acceptance: order-sensitive four-argument reference case.

The reference interpreter supplies the complete observable state for later
native differential comparison; independent arithmetic checks the intended
meaning rather than trusting three engines to agree on a wrong answer.
"""
import unittest

from non_lang.ir import Instruction as I, encode, run, CONST, ADD, CALL, RET, HALT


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


class Lab22AbiReferenceTests(unittest.TestCase):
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
