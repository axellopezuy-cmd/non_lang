from scripts.ir_lab23_structured import structured
from scripts.ir_lab23_structured_gate import evaluate, negative_control
from scripts.ir_lab23_cross_stack import cross_stack_cases
from scripts.ir_differential_protocol import expected_native_bytes, expected_native_exit
"""Native ARM64 differential testing: every program compared with IR oracle."""
import platform
import subprocess
import tempfile
import time
from pathlib import Path
from non_lang.ir import (Instruction as I, encode, run, DiagnosticOutcome,
                         CONST, MOV, ADD, SUB, EQ, LT_U, BR, BR_IF, HALT, LOAD64, STORE64, CALL, RET, PUSH, POP, RETURN_STACK_LIMIT)
from non_lang.ir_arm64 import build

def cases():
    # Run an empty RET first, before any CALL case.
    yield "ret-empty-first", [I(RET)]
    yield "arithmetic", [I(CONST,0,imm=15),I(CONST,1,imm=3),I(SUB,2,0,1),
                         I(CONST,3,imm=2),I(SUB,4,2,3),I(CONST,5,imm=10),
                         I(EQ,6,4,5),I(BR_IF,a=6,imm=9),I(CONST,4,imm=99),I(HALT,a=4)]
    yield "overflow", [I(CONST,0,imm=0),I(CONST,1,imm=1),I(SUB,2,0,1),
                       I(LT_U,3,2,1),I(HALT,a=3)]
    yield "memory-unaligned", [I(CONST,0,imm=3),I(CONST,1,imm=0x01020304),
                              I(STORE64,a=0,b=1),I(LOAD64,dst=2,a=0),I(HALT,a=2)]
    yield "memory-last-valid", [I(CONST,0,imm=248),I(CONST,1,imm=123),
                               I(STORE64,a=0,b=1),I(LOAD64,dst=2,a=0),I(HALT,a=2)]
    yield "memory-trap", [I(CONST,0,imm=250),I(CONST,1,imm=123),
                         I(STORE64,a=0,b=1),I(HALT,a=1)]
    yield "loop-budget", [I(BR,imm=0)]
    yield "fallthrough", [I(CONST,0,imm=1)]
    yield "loop", [I(CONST,0,imm=0),I(CONST,1,imm=1),I(CONST,2,imm=5),
                   I(ADD,0,0,1),I(LT_U,3,0,2),I(BR_IF,a=3,imm=3),I(HALT,a=0)]
    yield "aliasing", [I(CONST,0,imm=1),I(CONST,1,imm=0x01020304),
                       I(STORE64,a=0,b=1),I(CONST,2,imm=2),
                       I(LOAD64,dst=3,a=2),I(HALT,a=3)]

    # Lab 22: positional ABI case, compared byte-for-byte with the interpreter
    # on BOTH native targets (x86-64 imports these shared cases).
    yield "lab22-weighted4", [
        I(CONST,dst=0,imm=3), I(CONST,dst=1,imm=5),
        I(CONST,dst=2,imm=7), I(CONST,dst=3,imm=11),
        I(CALL,imm=6), I(HALT,a=0),
        I(ADD,dst=1,a=1,b=1),
        I(ADD,dst=2,a=2,b=2), I(ADD,dst=2,a=2,b=2),
        I(ADD,dst=3,a=3,b=3), I(ADD,dst=3,a=3,b=3),
        I(ADD,dst=3,a=3,b=3),
        I(ADD,dst=0,a=0,b=1), I(ADD,dst=0,a=0,b=2),
        I(ADD,dst=0,a=0,b=3), I(RET),
    ]

    # Lab 22: nested calls with disjoint caller-managed save slots.
    # Full register state includes v5=8 (address of second save slot).
    yield "lab22-nested-saves", [
        I(CONST,dst=0,imm=9), I(CONST,dst=4,imm=0),
        I(STORE64,a=4,b=0), I(CALL,imm=6),
        I(LOAD64,dst=1,a=4), I(HALT,a=0),
        I(CONST,dst=0,imm=4), I(CONST,dst=5,imm=8),
        I(STORE64,a=5,b=0), I(CONST,dst=0,imm=2),
        I(CALL,imm=14), I(LOAD64,dst=2,a=5),
        I(ADD,dst=0,a=0,b=2), I(RET),
        I(CONST,dst=0,imm=7), I(RET),
    ]

    # Lab 22 negative: fixed-slot recursion overwrites caller state.
    # Oracle: halt, v0=0, v3=1, 42 steps, all memory zero.
    yield "lab22-recursion-fixed-slot", [
        I(CONST,dst=0,imm=3), I(CALL,imm=4),
        I(HALT,a=0), I(HALT),
        I(CONST,dst=1,imm=0), I(STORE64,a=1,b=0),
        I(CONST,dst=2,imm=0), I(EQ,dst=3,a=0,b=2),
        I(BR_IF,a=3,imm=14), I(CONST,dst=2,imm=1),
        I(SUB,dst=0,a=0,b=2), I(CALL,imm=4),
        I(LOAD64,dst=2,a=1), I(ADD,dst=0,a=0,b=2),
        I(RET),
    ]

    # ARM64-only Lab 23 fixtures are added in main(), not shared with x86-64.
    # CALL/RET edge cases share the same state and diagnostic protocol.
    yield "call-single", [I(CALL,imm=3),I(HALT,a=0),I(HALT),
                          I(CONST,0,imm=7),I(RET)]
    yield "call-nested", [I(CALL,imm=3),I(HALT,a=0),I(HALT),
                          I(CONST,0,imm=2),I(CALL,imm=7),
                          I(CONST,1,imm=5),I(RET),
                          I(CONST,2,imm=9),I(RET)]
    yield "ret-empty-after-calls", [I(RET)]
    yield "call-overflow-33", [I(CALL,imm=0)]
    yield "call-budget-before-33", [I(CALL,imm=0)]
    yield "halt-pending-call", [I(CALL,imm=2),I(HALT),I(HALT)]
    yield "call-return-fallthrough", [I(CALL,imm=2),I(HALT),I(RET)]

def main():
    negative_control()
    if platform.machine().lower() not in ("aarch64","arm64"):
        raise RuntimeError("native ARM64 required")
    elapsed_native=0.0
    elapsed_reference=0.0
    with tempfile.TemporaryDirectory() as tmp:
        src=Path(tmp)/"case.S"
        exe=Path(tmp)/"case.elf"
        lab23_cases = [
            ("lab23-arm64-lifo", [I(CONST,dst=0,imm=17),I(PUSH,a=0),
                                  I(CONST,dst=0,imm=29),I(PUSH,a=0),
                                  I(POP,dst=1),I(POP,dst=2),I(HALT,a=1)]),
            ("lab23-arm64-push33", [I(CONST,dst=0,imm=123)] +
                                  [I(PUSH,a=0) for _ in range(33)]),
            ("lab23-arm64-pop-empty", [I(POP,dst=0)]),
            ("lab23-arm64-recursion", [
                I(CONST,dst=0,imm=3),I(CALL,imm=4),I(HALT,a=0),I(HALT),
                I(PUSH,a=0),I(CONST,dst=2,imm=0),I(EQ,dst=3,a=0,b=2),
                I(BR_IF,a=3,imm=14),I(CONST,dst=2,imm=1),
                I(SUB,dst=0,a=0,b=2),I(CALL,imm=4),
                I(POP,dst=2),I(ADD,dst=0,a=0,b=2),I(RET),
                I(CONST,dst=0,imm=0),I(POP,dst=2),I(RET)]),
        ]
        from scripts.ir_x86_64_differential import generated, SEEDS
        generated_cases = [item for seed in SEEDS for item in generated(seed)]
        for name,program in list(cases()) + lab23_cases + list(cross_stack_cases()) + generated_cases + evaluate(structured()):
            code=encode(program)
            t=time.perf_counter()
            budget = (64 if name == "lab23-cross-budget-first" else RETURN_STACK_LIMIT if name=="call-budget-before-33" else 1000)
            expected=run(code, max_steps=budget, diagnostic=True)
            if name == "call-overflow-33":
                assert isinstance(expected, DiagnosticOutcome) and expected.kind == "error" and expected.steps == 33
            if name == "call-budget-before-33":
                assert isinstance(expected, DiagnosticOutcome) and expected.kind == "budget_exhausted" and expected.steps == 32
            elapsed_reference+=time.perf_counter()-t
            if name == 'lab23-arm64-recursion':
                assert expected.exit_code == 6 and expected.steps == 40 and expected.dsp == 0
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
            build(code,src,exe,max_steps=budget)
            t=time.perf_counter()
            result=subprocess.run([str(exe)],capture_output=True,check=False)
            elapsed_native+=time.perf_counter()-t
            extended = any(i.op in (PUSH, POP) for i in program)
            expected_bytes = expected_native_bytes(expected, data_stack=extended)
            expected_code = expected_native_exit(expected)
            actual = result.stderr if isinstance(expected, DiagnosticOutcome) else result.stdout
            other = result.stdout if isinstance(expected, DiagnosticOutcome) else result.stderr
            assert result.returncode == expected_code and not other and actual == expected_bytes, (
                name, getattr(expected, "kind", "halt"), expected.steps,
                result.returncode, actual.hex(), expected_bytes.hex())
            print("PASS", name, "steps=", expected.steps, "kind=", getattr(expected, "kind", "halt"), flush=True)
    print("spill count: ARM64=0 (eight virtual regs allocated x9-x16)")
    print(f"timing exploratory, includes process startup: native={elapsed_native:.6f}s interpreter={elapsed_reference:.6f}s")
    print("NOTE: timings not comparable as steady-state execution benchmarks")

if __name__=="__main__":
    main()
