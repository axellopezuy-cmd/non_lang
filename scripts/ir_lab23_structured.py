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
        # Seed-driven independent structural decisions (not merely constants).
        body_variant = rng.randrange(4)
        extra_depth = rng.randrange(3)
        nested_call = rng.randrange(2) == 0
        invalid = index % 40
        if invalid == 0:  # intentionally invalid: POP empty
            p = [I(CONST, dst=1, imm=v), I(POP, dst=0)]
        elif invalid == 1:  # intentionally invalid: 33rd PUSH
            p = [I(CONST, dst=0, imm=v)] + [I(PUSH, a=0)] * 33
        elif invalid == 2:  # intentionally invalid: 33rd CALL
            p = [I(CONST, dst=1, imm=v), I(CALL, imm=1)]
        elif invalid == 3:  # intentionally invalid: RET empty
            p = [I(CONST, dst=1, imm=v), I(RET)]
        else:
            # A live value survives a nested CALL, and a counted loop runs
            # with dsp > 0. The loop body varies in length and stack depth.
            depth = 1 + (index % 6) + extra_depth
            loop_count = 1 + ((index // 20) % 8)
            p = [I(CONST, dst=0, imm=v), I(CONST, dst=3, imm=0),
                 I(CONST, dst=4, imm=1), I(CONST, dst=5, imm=loop_count)]
            p += [I(PUSH, a=0)] * depth
            # CALL jumps over main's POP/HALT to a callee that returns.
            call_at = len(p)
            p.append(I(CALL, imm=0))
            loop_start = len(p)
            p += [I(ADD, dst=3, a=3, b=4)]
            if body_variant in (0, 2):
                p += [I(PUSH, a=3), I(POP, dst=6)]
            if body_variant in (1, 2):
                p += [I(ADD, dst=6, a=3, b=4)]
            if body_variant == 3:
                p += [I(PUSH, a=4), I(POP, dst=6), I(SUB, dst=6, a=3, b=6)]
            p += [I(EQ, dst=7, a=3, b=5), I(BR_IF, a=7, imm=0),
                  I(BR, imm=loop_start)]
            end_loop = len(p)
            p[-2] = I(BR_IF, a=7, imm=end_loop)
            p += [I(POP, dst=2)] * depth
            p += [I(HALT, a=2)]
            callee_at = len(p)
            p[call_at] = I(CALL, imm=callee_at)
            # Nested calls for a subset; all retain live data on stack.
            if nested_call:
                nested_at = callee_at + 2
                p += [I(CALL, imm=nested_at), I(RET), I(RET)]
            else:
                p += [I(RET)]
        yield f"structured-{seed}-{index}", p
