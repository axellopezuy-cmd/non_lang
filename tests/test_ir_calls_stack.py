"""Reference interpreter tests for bounded CALL/RET semantics."""
import unittest

from non_lang.ir import (
    Instruction as I, encode, run, IRTrap, IRValidationError,
    CONST, ADD, BR, CALL, RET, HALT, RETURN_STACK_LIMIT,
)


def program(*instructions):
    return encode(instructions)


class CallStackTests(unittest.TestCase):
    def test_single_call_returns_to_next_instruction(self):
        code = program(I(CALL, imm=3), I(HALT, a=0), I(BR, imm=1),
                       I(CONST, dst=0, imm=7), I(RET))
        result = run(code)
        self.assertEqual(result.registers[0], 7)
        self.assertEqual(result.steps, 4)

    def test_nested_returns_in_lifo_order(self):
        code = program(I(CALL, imm=3), I(HALT, a=0), I(HALT),
                       I(CONST, dst=0, imm=2), I(CALL, imm=7),
                       I(CONST, dst=1, imm=5), I(RET),
                       I(CONST, dst=2, imm=9), I(RET))
        result = run(code)
        self.assertEqual(result.registers[:3], (2, 5, 9))
        self.assertEqual(result.steps, 8)

    def test_empty_return_is_deterministic_error(self):
        code = program(I(RET))
        outcome = run(code, diagnostic=True)
        self.assertEqual((outcome.kind, outcome.steps), ("error", 1))
        with self.assertRaisesRegex(IRTrap, "return without call"):
            run(code)

    def test_return_stack_overflow_traps_at_boundary(self):
        code = program(I(CALL, imm=0))
        outcome = run(code, max_steps=RETURN_STACK_LIMIT + 10, diagnostic=True)
        self.assertEqual((outcome.kind, outcome.steps),
                         ("error", RETURN_STACK_LIMIT + 1))
        with self.assertRaisesRegex(IRTrap, "return stack overflow"):
            run(code, max_steps=RETURN_STACK_LIMIT + 10)

    def test_budget_precedes_next_call(self):
        code = program(I(CALL, imm=0))
        outcome = run(code, max_steps=RETURN_STACK_LIMIT, diagnostic=True)
        self.assertEqual((outcome.kind, outcome.steps),
                         ("budget_exhausted", RETURN_STACK_LIMIT))

    def test_call_target_validated(self):
        with self.assertRaises(IRValidationError):
            run(program(I(CALL, imm=2), I(HALT)))

    def test_halt_with_outstanding_return_addresses(self):
        result = run(program(I(CALL, imm=2), I(HALT), I(HALT)))
        self.assertEqual(result.steps, 2)


if __name__ == "__main__":
    unittest.main()
