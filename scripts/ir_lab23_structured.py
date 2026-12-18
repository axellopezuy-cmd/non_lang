"""Deterministic Lab 23 structured IR programs; independent from random fuzzing."""
import random
from non_lang.ir import Instruction as I, CONST, PUSH, POP, CALL, RET, BR, BR_IF, HALT, ADD, SUB, EQ


def structured(seed=20261217, count=200):
    rng = random.Random(seed)
    for index in range(count):
        v = rng.randrange(1, 2**32)
        n = 1 + (index % 8)
        # Distinct control-flow shapes and stack depths, not just constants.
        kind = index % 20
        if kind == 0:  # intentionally invalid: POP empty
            p = [I(POP, dst=0)]
        elif kind == 1:  # intentionally invalid: 33rd PUSH
            p = [I(CONST, dst=0, imm=v)] + [I(PUSH, a=0)] * 33
        elif kind == 2:  # intentionally invalid: 33rd CALL
            p = [I(CALL, imm=0)]
        elif kind == 3:  # intentionally invalid: RET empty
            p = [I(RET)]
        elif kind == 4:  # intentionally invalid: POP after balanced pair
            p = [I(CONST, dst=0, imm=v), I(PUSH, a=0), I(POP, dst=1), I(POP, dst=2)]
        else:
            # A live value survives a nested CALL, and a counted loop runs
            # with dsp > 0. The loop body varies in length and stack depth.
            depth = 1 + (index % 6)
            loop_count = 1 + ((index // 20) % 8)
            p = [I(CONST, dst=0, imm=v), I(CONST, dst=3, imm=0),
                 I(CONST, dst=4, imm=1), I(CONST, dst=5, imm=loop_count)]
            p += [I(PUSH, a=0)] * depth
            # CALL jumps over main's POP/HALT to a callee that returns.
            call_at = len(p)
            p.append(I(CALL, imm=0))
            loop_start = len(p)
            p += [I(ADD, dst=3, a=3, b=4)]
            if kind % 2 == 0:
                p += [I(PUSH, a=3), I(POP, dst=6)]
            p += [I(EQ, dst=7, a=3, b=5), I(BR_IF, a=7, imm=0),
                  I(BR, imm=loop_start)]
            end_loop = len(p)
            p[-2] = I(BR_IF, a=7, imm=end_loop)
            p += [I(POP, dst=2)] * depth
            p += [I(HALT, a=2)]
            callee_at = len(p)
            p[call_at] = I(CALL, imm=callee_at)
            # Nested calls for a subset; all retain live data on stack.
            if kind % 3 == 0:
                nested_at = callee_at + 2
                p += [I(CALL, imm=nested_at), I(RET), I(RET)]
            else:
                p += [I(RET)]
        yield f"structured-{seed}-{index}", p
