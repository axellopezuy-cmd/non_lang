"""Lab 26: real nested-loop bubble sort, indexed memory, and differential traps."""
import argparse
import json
import platform
import shutil
import subprocess
import tempfile
from pathlib import Path

from non_lang.ir import (Instruction as I, encode, run, CONST, MOV, ADD, SUB,
                         LT_U, BR, BR_IF, HALT, LOAD64, STORE64, MASK)
from non_lang import ir_x86_64, ir_arm64
from scripts.ir_lab25_bubble_sort import inputs as old_inputs
from scripts.ir_differential_protocol import expected_native_bytes, expected_native_exit
from non_lang.ir import DiagnosticOutcome

SEEDS = (20261217, 20261218)
N = 40
# 8 values, 28 adjacent comparisons, max 28 swaps. See static_bound().
# No early exit: every case executes all 28 comparisons.
def corpus(seed):
    cases = list(old_inputs(seed))
    assert len(cases) == N
    cases[5] = [7,7,5,5,3,3,1,1]
    return cases

def make_program(values, *, initialize=True):
    assert len(values) == 8 and all(0 <= x <= MASK for x in values)
    code = []
    labels = {}
    patches = []
    def emit(op, dst=0, a=0, b=0, imm=0):
        code.append(I(op, dst, a, b, imm))
        return len(code)-1
    def mark(name): labels[name] = len(code)
    def jump(op, label, a=0):
        patches.append((emit(op, a=a), label))
    # r0 address/j, r1 left, r2 right, r3 next address,
    # r4 predicate, r5 end address, r6 swap count, r7 one.
    emit(CONST,6,imm=0)
    emit(CONST,7,imm=1)
    if initialize:
        for index,value in enumerate(values):
            emit(CONST,0,imm=index*8)
            if value == MASK:
                emit(CONST,1,imm=0)
                emit(SUB,1,1,7)
            elif value < 1<<32:
                emit(CONST,1,imm=value)
            else:
                emit(CONST,1,imm=value>>32)
                for _ in range(32): emit(ADD,1,1,1)
                emit(CONST,2,imm=value & 0xffffffff)
                emit(ADD,1,1,2)
            emit(STORE64,a=0,b=1)
    emit(CONST,5,imm=56)
    mark("outer")
    emit(CONST,0,imm=0)
    mark("inner")
    emit(LT_U,4,0,5)
    jump(BR_IF,"body",a=4)
    jump(BR,"inner_done")
    mark("body")
    emit(LOAD64,1,a=0)
    emit(MOV,3,a=0)
    for _ in range(8): emit(ADD,3,3,7)
    emit(LOAD64,2,a=3)
    emit(LT_U,4,2,1)
    jump(BR_IF,"swap",a=4)
    jump(BR,"advance")
    mark("swap")
    emit(STORE64,a=0,b=2)
    emit(STORE64,a=3,b=1)
    emit(ADD,6,6,7)
    mark("advance")
    emit(MOV,0,a=3)
    jump(BR,"inner")
    mark("inner_done")
    for _ in range(8): emit(SUB,5,5,7)
    emit(LT_U,4,7,5)
    jump(BR_IF,"outer",a=4)
    emit(HALT,a=6)
    for pc,label in patches:
        old=code[pc]
        code[pc]=I(old.op,old.dst,old.a,old.b,labels[label])
    # Stable branch classification for on_backward_branch callback.
    return encode(code), {name:labels[name] for name in ("outer","inner")}

def initialization_steps(values):
    # Two control-register constants, one end-address constant, and 8 stores.
    # A high value takes 37 instructions; MASK uses a 3-instruction special case.
    def value_cost(value):
        return 4 if value == MASK else (3 if value < (1 << 32) else 37)
    return 3 + sum(value_cost(value) for value in values)

def predicted_steps(values):
    inversions = sum(values[i] > values[j]
                     for i in range(8) for j in range(i + 1, 8))
    # 7 outer passes; 28 comparisons; 18 baseline instructions per
    # comparison; 2 additional instructions per actual swap; final HALT.
    sort_steps = 7 * (1 + 3 + 10) + 28 * 18 + 2 * inversions + 1
    return initialization_steps(values) + sort_steps

def static_bound():
    # Eight high non-MASK values, all 28 adjacent swaps, including HALT.
    return 3 + 8 * 37 + 7 * (1 + 3 + 10) + 28 * 20 + 1

T = static_bound()
B = (3*T + 1)//2

def adversarial_step_cases(backends):
    base = [(1 << 64) - k for k in range(2, 10)]
    cases = (
        ("descending", base, 28),
        ("ascending", list(reversed(base)), 0),
        ("mixed", [base[i] for i in (3, 0, 5, 2, 7, 1, 6, 4)], None),
    )
    for name, values, expected_swaps in cases:
        code, _ = make_program(values)
        result = run(code, max_steps=B)
        inversions = sum(values[i] > values[j]
                         for i in range(8) for j in range(i + 1, 8))
        if expected_swaps is not None:
            assert inversions == expected_swaps, (name, inversions)
        init_steps = initialization_steps(values)
        sort_steps = predicted_steps(values) - init_steps
        assert result.steps == predicted_steps(values), (
            name, result.steps, predicted_steps(values))
        assert result.registers[6] == inversions
        assert [int.from_bytes(result.memory[i:i+8], "little")
                for i in range(0, 64, 8)] == sorted(values)
        for backend, mode in backends:
            if mode != "skip":
                compare(code, result, backend, mode)
        print(json.dumps(dict(event="adversarial_bound", case=name,
            initialization_steps=init_steps, sorting_steps=sort_steps,
            swaps=inversions, theoretical_steps=predicted_steps(values),
            measured_steps=result.steps, budget=B)), flush=True)
    assert T == 958 and B == 1437

def native_outcome(data, backend, mode, budget=B):
    with tempfile.TemporaryDirectory() as td:
        src=Path(td)/"program.s"
        exe=Path(td)/"program"
        backend.build(data,src,exe,max_steps=budget)
        cmd=[str(exe)] if mode=="native" else ["qemu-aarch64",str(exe)]
        return subprocess.run(cmd,capture_output=True,timeout=30)

def verify_diagnostic(actual, expected, backend_name):
    assert len(actual) == len(expected), (
        backend_name, "diagnostic length mismatch", len(actual), len(expected))
    assert actual == expected, (
        backend_name, "diagnostic byte mismatch",
        next(i for i, (a, b) in enumerate(zip(actual, expected)) if a != b))


def compare(data, reference, backend, mode):
    native=native_outcome(data,backend,mode)
    assert native.returncode == expected_native_exit(reference), (
        backend.__name__,native.returncode,expected_native_exit(reference),native.stderr[:200])
    if isinstance(reference, DiagnosticOutcome):
        # Native traps preserve the established NLIRDG01 full-state wire format
        # on stderr, never stdout. Normal success output remains unchanged.
        assert native.stdout == b"", (backend.__name__, "trap emitted stdout")
        verify_diagnostic(native.stderr, expected_native_bytes(reference), backend.__name__)
    else:
        assert native.stdout == expected_native_bytes(reference), (
            backend.__name__,len(native.stdout),len(expected_native_bytes(reference)))

def checks(args):
    backends=[(ir_x86_64,args.x86),(ir_arm64,args.arm64)]
    isolated=encode([I(CONST,0,imm=0),I(CONST,1,imm=1),I(SUB,2,0,1),I(HALT,a=2)])
    ref=run(isolated,max_steps=B)
    assert ref.registers[2]==MASK
    for backend,mode in backends:
        if mode!="skip": compare(isolated,ref,backend,mode)
    print(json.dumps(dict(event="isolated_max_u64",result="pass")),flush=True)
    # Boundary: both LOAD and STORE, 248 valid and 249 invalid.
    for addr in (248,249):
        for op in (LOAD64,STORE64):
            code=encode([I(CONST,0,imm=addr),I(CONST,1,imm=123),
                         I(CONST,3,imm=0),I(STORE64,a=3,b=1),
                         I(op,dst=2,a=0,b=1),I(HALT,a=1)])
            ref=run(code,max_steps=B,diagnostic=True)
            assert (ref.kind=="error") if addr==249 else not hasattr(ref,"kind")
            for backend,mode in backends:
                if mode!="skip":
                    compare(code,ref,backend,mode)
                    if addr == 249:
                        native = native_outcome(code,backend,mode)
                        expected = expected_native_bytes(ref)
                        assert len(expected) == 336 and expected[:8] == b"NLIRDG01"
                        # Inject faults into nonzero bytes of real diagnostic state.
                        # NLIRDG01 (8 bytes), registers (64), memory (256), steps (8).
                        fields = (("registers", 8, 72), ("memory", 72, 328),
                                  ("steps", 328, 336))
                        for field, first, end in fields:
                            offset = next((i for i in range(first, end)
                                           if expected[i] != 0), None)
                            assert offset is not None, (
                                "negative test needs a nonzero original byte", field)
                            original = expected[offset]
                            corrupted_value = original ^ 1
                            assert original != 0 and corrupted_value != original
                            corrupted = bytearray(expected)
                            corrupted[offset] = corrupted_value
                            try:
                                verify_diagnostic(native.stderr, bytes(corrupted), backend.__name__)
                            except AssertionError as error:
                                assert "diagnostic byte mismatch" in str(error), str(error)
                                print(json.dumps(dict(event="negative_diagnostic",
                                    backend=backend.__name__, address=249, opcode=op,
                                    field=field, byte_offset=offset,
                                    original=original, corrupted=corrupted_value,
                                    result="rejected",
                                    message="diagnostic byte mismatch")),flush=True)
                            else:
                                raise AssertionError(
                                    f"negative diagnostic unexpectedly accepted: {field}")
            print(json.dumps(dict(event="memory_boundary",address=addr,opcode=op,
                                  result="error" if addr==249 else "success")),flush=True)
    # Deliberately nonterminating BR: same B as the valid corpus.
    loop=encode([I(BR,imm=0)])
    ref=run(loop,max_steps=B,diagnostic=True)
    assert ref.kind=="budget_exhausted" and ref.steps==B
    for backend,mode in backends:
        if mode!="skip": compare(loop,ref,backend,mode)
    print(json.dumps(dict(event="infinite_loop",kind=ref.kind,steps=ref.steps,budget=B)),flush=True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--x86",choices=["native","skip"],default="native")
    parser.add_argument("--arm64",choices=["native","qemu","skip"],default="skip")
    args=parser.parse_args()
    if args.x86=="native" and platform.machine().lower() not in ("x86_64","amd64"):
        parser.error("native x86 requested on non-x86 host")
    if args.arm64=="native" and platform.machine().lower() not in ("aarch64","arm64"):
        parser.error("native ARM requested on non-ARM host")
    if args.arm64=="qemu" and not shutil.which("qemu-aarch64"):
        parser.error("qemu-aarch64 unavailable")
    print(json.dumps(dict(event="budget",theoretical=T,budget=B,margin="50%")),flush=True)
    checks(args)
    adversarial_step_cases([(ir_x86_64,args.x86),(ir_arm64,args.arm64)])
    for seed in SEEDS:
        rows=[]
        for index,original in enumerate(corpus(seed)):
            bytecode,labels=make_program(original)
            backward=[]
            def on_backward(src,dst):
                backward.append("inner" if dst==labels["inner"] else
                                "outer" if dst==labels["outer"] else "unexpected")
            result=run(bytecode,max_steps=B,on_backward_branch=on_backward)
            actual=[int.from_bytes(result.memory[i:i+8],"little") for i in range(0,64,8)]
            assert actual==sorted(original), (seed,index,original,actual)
            inversions=sum(original[i]>original[j] for i in range(8) for j in range(i+1,8))
            assert result.registers[6]==inversions,(seed,index,inversions,result.registers[6])
            internal=backward.count("inner")
            external=backward.count("outer")
            assert len(backward)==internal+external
            assert len(backward)>=20 and internal>=15 and external>=5, (seed,index,backward)
            assert result.steps == predicted_steps(original), (seed,index,result.steps,predicted_steps(original))
            assert result.steps<=T,(seed,index,result.steps,T)
            for backend,mode in ((ir_x86_64,args.x86),(ir_arm64,args.arm64)):
                if mode!="skip": compare(bytecode,result,backend,mode)
            row=dict(seed=seed,index=index,swaps=inversions,steps=result.steps,
                     backward=len(backward),inner=internal,outer=external)
            rows.append(row)
            print(json.dumps(dict(event="case",**row),sort_keys=True),flush=True)
        summary=dict(event="seed_summary",seed=seed,programs=len(rows),
                     swapping_programs=sum(x["swaps"]>0 for x in rows),
                     total_swaps=sum(x["swaps"] for x in rows),
                     maximum_steps=max(x["steps"] for x in rows),
                     swap_vector=[x["swaps"] for x in rows],
                     step_vector=[x["steps"] for x in rows],
                     backward_vector=[x["backward"] for x in rows],
                     inner_vector=[x["inner"] for x in rows],
                     outer_vector=[x["outer"] for x in rows])
        print(json.dumps(summary,sort_keys=True),flush=True)

if __name__=="__main__":
    main()
