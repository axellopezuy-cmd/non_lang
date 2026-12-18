"""Cross-stack precedence fixtures shared by both native differential runners."""
from non_lang.ir import Instruction as I, CONST, PUSH, CALL, RETURN_STACK_LIMIT


def cross_stack_cases():
    # 32 CALL instructions fill the independent return stack. Their
    # destinations are the next instruction, so none executes RET.
    calls = [I(CALL, imm=i + 1) for i in range(RETURN_STACK_LIMIT)]
    prefix = calls + [I(CONST, dst=0, imm=123)]
    # The data stack is almost full (31 entries) when CALL traps first.
    yield "lab23-cross-call-first", prefix + [I(PUSH, a=0)] * 31 + [
        I(CALL, imm=RETURN_STACK_LIMIT + 32)]
    # Both stacks are full; the 33rd PUSH must trap before another CALL.
    yield "lab23-cross-push-first", prefix + [I(PUSH, a=0)] * 33
    # Both stacks are full; the 33rd CALL must trap on return-stack overflow.
    yield "lab23-cross-call-both-full", prefix + [I(PUSH, a=0)] * 32 + [
        I(CALL, imm=RETURN_STACK_LIMIT + 33)]
    # A budget checked before the next instruction wins over CALL overflow.
    yield "lab23-cross-budget-first", prefix + [I(PUSH, a=0)] * 31 + [
        I(CALL, imm=RETURN_STACK_LIMIT + 32)]
