from scripts.ir_lab23_structured import structured
from scripts.ir_lab23_structured_gate import evaluate, negative_control
from scripts.ir_lab23_cross_stack import cross_stack_cases
from scripts.ir_differential_protocol import expected_native_bytes, expected_native_exit
"""Native x86-64 differential suite, including deterministic generated programs."""
import platform
import random
import subprocess
import tempfile
from pathlib import Path
from non_lang.ir import (Instruction as I, encode, run, DiagnosticOutcome, CALL, RET, PUSH, POP, RETURN_STACK_LIMIT, CONST, MOV, ADD, SUB,
                         EQ, LT_U, BR, BR_IF, HALT, LOAD64, STORE64)
from non_lang.ir_x86_64 import build, SPILL_COUNT
from scripts.ir_arm64_differential import cases

SEEDS = (0, 1, 42, 20261217, 0xDEADBEEF)
GENERATED_PER_SEED = 40

def generated(seed, count=GENERATED_PER_SEED):
    rng = random.Random(seed)
    # Lab 23: both native backends support the extended stack protocol.
    ops = (CONST, MOV, ADD, SUB, EQ, LT_U, LOAD64, STORE64, PUSH, POP)
    for index in range(count):
        # Reserve a HALT and ensure each generated case exercises control flow.
        length = rng.randint(3, 24)
        program = []
        for _ in range(length):
            op = rng.choice(ops)
            program.append(I(op, dst=rng.randrange(8), a=rng.randrange(8),
                             b=rng.randrange(8), imm=rng.getrandbits(32) if op == CONST else 0))
        # Mix unconditional/conditional and forward/backward edges. All targets
        # are valid instruction indices; loops are bounded by max_steps.
        branch_pc = rng.randrange(1, length)
        branch_op = BR if index % 2 == 0 else BR_IF
        if index % 4 < 2:
            target = rng.randrange(0, branch_pc)  # backward edge
        else:
            target = rng.randrange(branch_pc + 1, length + 1)  # forward edge, possibly HALT
        program[branch_pc] = I(branch_op, a=rng.randrange(8), imm=target)
        # Every fourth case has a second branch to exercise interacting edges.
        if index % 4 == 3:
            other = rng.randrange(0, branch_pc)
            program[other] = I(BR_IF, a=rng.randrange(8), imm=rng.randrange(other + 1, length + 1))
        program.append(I(HALT, a=0))
        yield f"seed-{seed}-case-{index}", program

def main():
    negative_control()
    if platform.machine().lower() not in ("x86_64", "amd64"):
        raise RuntimeError("native x86-64 required")
    total = 0
    generated_backward = 0
    generated_budget = 0
    generated_push = generated_pop = generated_stack_trap = 0
    with tempfile.TemporaryDirectory() as tmp:
        source, exe = Path(tmp)/"case.S", Path(tmp)/"case.elf"
        shared_cases = list(cases())
        lab23_cases = [
            ("lab23-x86-lifo", [I(CONST,dst=0,imm=17),I(PUSH,a=0),
                               I(CONST,dst=0,imm=29),I(PUSH,a=0),
                               I(POP,dst=1),I(POP,dst=2),I(HALT,a=1)]),
            ("lab23-x86-push33", [I(CONST,dst=0,imm=123)] +
                                [I(PUSH,a=0) for _ in range(33)]),
            ("lab23-x86-pop-empty", [I(POP,dst=0)]),
            ("lab23-x86-recursion", [
                I(CONST,dst=0,imm=3),I(CALL,imm=4),I(HALT,a=0),I(HALT),
                I(PUSH,a=0),I(CONST,dst=2,imm=0),I(EQ,dst=3,a=0,b=2),
                I(BR_IF,a=3,imm=14),I(CONST,dst=2,imm=1),
                I(SUB,dst=0,a=0,b=2),I(CALL,imm=4),
                I(POP,dst=2),I(ADD,dst=0,a=0,b=2),I(RET),
                I(CONST,dst=0,imm=0),I(POP,dst=2),I(RET)]),
        ]
        suites = shared_cases + lab23_cases + list(cross_stack_cases()) + [item for seed in SEEDS for item in generated(seed)] + evaluate(structured())
        for name, program in suites:
            code = encode(program)
            backward_edges = []
            budget = (64 if name == 'lab23-cross-budget-first' else RETURN_STACK_LIMIT if name == 'call-budget-before-33' else 1000)
            stack_events = []
            expected = run(code, max_steps=budget, diagnostic=True,
                           on_backward_branch=lambda pc, target: backward_edges.append((pc, target)),
                           on_stack_op=lambda op, success: stack_events.append((op, success)))
            budget_exhausted = isinstance(expected, DiagnosticOutcome) and expected.kind == "budget_exhausted"
            if name.startswith("seed-"):
                generated_backward += bool(backward_edges)
                generated_budget += budget_exhausted
                generated_push += ("push", True) in stack_events
                generated_pop += ("pop", True) in stack_events
                generated_stack_trap += any(not success for _, success in stack_events)
            if name == 'call-overflow-33':
                assert isinstance(expected, DiagnosticOutcome) and expected.kind == 'error' and expected.steps == 33
            if name == 'call-budget-before-33':
                assert isinstance(expected, DiagnosticOutcome) and expected.kind == 'budget_exhausted' and expected.steps == 32
            if name == 'lab23-x86-recursion':
                assert expected.exit_code == 6 and expected.steps == 40 and expected.dsp == 0
            if name == 'lab23-x86-push33':
                assert expected.steps == 34 and expected.dsp == 256
                print('REF x86 push33 stack=', expected.data_stack.hex(), 'dsp=', expected.dsp, flush=True)
            if name.startswith("lab23-cross-"):
                target_kind = "budget_exhausted" if name.endswith("budget-first") else "error"
                target_steps = {"lab23-cross-budget-first": 64, "lab23-cross-push-first": 66,
                                "lab23-cross-call-first": 65}.get(name, expected.steps)
                target_dsp = 256 if name in ("lab23-cross-push-first", "lab23-cross-call-both-full") else 248
                assert expected.kind == target_kind and expected.steps == target_steps and expected.dsp == target_dsp, (
                    name, expected)
                if name == "lab23-cross-call-both-full":
                    assert expected.data_stack == (123).to_bytes(8, "little") * 32
                    assert expected.dsp == 256
                    before_call = run(encode(program[:-1] + [I(HALT)]), diagnostic=True)
                    assert expected.data_stack == before_call.data_stack
                    assert expected.dsp == before_call.dsp
                    assert expected.registers == before_call.registers
                    assert expected.memory == before_call.memory
                    print("REF both-full stack=", expected.data_stack.hex(),
                          "dsp=", expected.dsp, flush=True)
                print("REF", name, "steps=", expected.steps, "kind=", expected.kind,
                      "dsp=", expected.dsp, flush=True)
            build(code, source, exe, max_steps=budget)
            result = subprocess.run([str(exe)], capture_output=True, check=False, timeout=10)
            expected_bytes = expected_native_bytes(expected, data_stack=any(i.op in (PUSH, POP) for i in program))
            expected_code = expected_native_exit(expected)
            actual = result.stderr if isinstance(expected, DiagnosticOutcome) else result.stdout
            other = result.stdout if isinstance(expected, DiagnosticOutcome) else result.stderr
            assert result.returncode == expected_code and not other and actual == expected_bytes, (
                name, getattr(expected, "kind", "halt"), expected.steps,
                result.returncode, actual.hex(), expected_bytes.hex())
            total += 1
            print('PASS', name, 'steps=', expected.steps, 'kind=', getattr(expected, 'kind', 'halt'), flush=True)
    print(f"PASS total={total}, fixed={len(shared_cases)}, generated={len(SEEDS)*GENERATED_PER_SEED}")
    print(f"coverage stack generated: push_success={generated_push}/200, pop_success={generated_pop}/200, stack_trap={generated_stack_trap}/200")
    print(f"coverage generated: executed_backward_branch={generated_backward}/{len(SEEDS)*GENERATED_PER_SEED}, budget_exhausted={generated_budget}/{len(SEEDS)*GENERATED_PER_SEED}")
    print(f"seed list: {SEEDS}; x86-64 virtual register spills={SPILL_COUNT}")
    print("NOTE: timing benchmarks pending; CALL/RET cases restored.")

if __name__ == "__main__":
    main()
