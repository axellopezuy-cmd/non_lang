"""Lab 25: deterministic eight-u64 bubble-sort IR corpus and independent oracle.

Run: python -m scripts.ir_lab25_bubble_sort
Native x86-64 runs locally; ARM64 requires an AArch64 host or qemu-aarch64.
"""
import argparse
import json
import platform
import random
import shutil
import subprocess
import tempfile
from pathlib import Path

from non_lang.ir import (Instruction as I, encode, run, CONST, MOV, ADD, SUB,
                         LT_U, BR, BR_IF, HALT, LOAD64, STORE64, MASK)
from non_lang import ir_x86_64, ir_arm64

SEEDS = (20261217, 20261218)
CASES_PER_SEED = 40
MAX_STEPS = 5000
MIN_SWAPPING_CASES = 25  # per seed, fixed before running
MIN_TOTAL_SWAPS = 100    # per seed, fixed before running
# Layout: eight little-endian u64 values at memory offsets 0..63.
# v0=address, v1=left, v2=right, v3=next address, v4=predicate,
# v5=scratch, v6=swap count, v7=constant one.

def make_program(values):
    assert len(values) == 8 and all(0 <= x <= MASK for x in values)
    code = []
    def emit(op, dst=0, a=0, b=0, imm=0):
        code.append(I(op, dst, a, b, imm))
        return len(code)-1
    emit(CONST, 6, imm=0)
    emit(CONST, 7, imm=1)
    for index, value in enumerate(values):
        emit(CONST, 0, imm=index*8)
        if value == MASK:
            emit(CONST, 1, imm=0)
            emit(SUB, 1, 1, 7)
        elif value < (1 << 32):
            emit(CONST, 1, imm=value)
        else:
            # Construct unsigned 64-bit constant without widening CONST.
            emit(CONST, 1, imm=(value >> 32))
            for _ in range(32):
                emit(ADD, 1, 1, 1)
            emit(CONST, 5, imm=value & 0xffffffff)
            emit(ADD, 1, 1, 5)
        emit(STORE64, a=0, b=1)
    # Unrolled bubble-sort: 28 adjacent comparisons; no new IR opcodes.
    for end in range(7, 0, -1):
        for j in range(end):
            emit(CONST, 0, imm=j*8)
            emit(LOAD64, 1, a=0)
            emit(CONST, 3, imm=(j+1)*8)
            emit(LOAD64, 2, a=3)
            emit(LT_U, 4, 2, 1)
            branch_swap = emit(BR_IF, a=4)
            branch_skip = emit(BR)
            swap_pc = len(code)
            emit(STORE64, a=0, b=2)
            emit(STORE64, a=3, b=1)
            emit(ADD, 6, 6, 7)
            skip_pc = len(code)
            code[branch_swap] = I(BR_IF, a=4, imm=swap_pc)
            code[branch_skip] = I(BR, imm=skip_pc)
    emit(HALT, a=6)
    return encode(code)

def inputs(seed):
    rng = random.Random(seed)
    required = [
        [7]*8,
        list(range(8)),
        list(range(7, -1, -1)),
        [4, 1, 4, 2, 2, 0, 4, 1],
        [MASK, 0, 1, MASK, 9, 2, 3, 4],
    ]
    for case in required:
        yield case
    for _ in range(CASES_PER_SEED-len(required)):
        yield [rng.choice([0, 1, MASK, rng.getrandbits(64)]) for _ in range(8)]

def native_state(data, backend, mode):
    with tempfile.TemporaryDirectory() as td:
        src = Path(td)/"program.s"
        exe = Path(td)/"program"
        backend.build(data, src, exe, max_steps=MAX_STEPS)
        cmd = [str(exe)] if mode == "native" else ["qemu-aarch64", str(exe)]
        result = subprocess.run(cmd, capture_output=True, timeout=20)
        if result.returncode != 0:
            raise AssertionError(f"{backend.__name__}: exit {result.returncode}, stderr={result.stderr[:200]!r}")
        if len(result.stdout) != 320:
            raise AssertionError(f"{backend.__name__}: expected 320 bytes, got {len(result.stdout)}")
        regs = tuple(int.from_bytes(result.stdout[i:i+8], "little") for i in range(0,64,8))
        return regs, result.stdout[64:320]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--arm64", choices=["native","qemu","skip"], default="skip")
    parser.add_argument("--x86", choices=["native","skip"], default="native")
    args = parser.parse_args()
    if args.x86 == "native" and platform.machine().lower() not in ("x86_64", "amd64"):
        parser.error("x86 native requested on non-x86-64 host")
    if args.arm64 == "native" and platform.machine().lower() not in ("aarch64", "arm64"):
        parser.error("ARM64 native requested on non-ARM64 host")
    if args.arm64 == "qemu" and not shutil.which("qemu-aarch64"):
        parser.error("qemu-aarch64 unavailable")
    # Isolated verification of modular subtraction on all requested engines.
    isolated = encode([I(CONST,0,imm=0), I(CONST,1,imm=1),
                       I(SUB,2,0,1), I(HALT,a=2)])
    isolated_ref = run(isolated)
    assert isolated_ref.registers[2] == MASK
    for backend, mode in ((ir_x86_64,args.x86),(ir_arm64,args.arm64)):
        if mode != "skip":
            state = native_state(isolated, backend, mode)
            assert state == (isolated_ref.registers, isolated_ref.memory)
    reports = []
    for seed in SEEDS:
        swapping = swaps = maximum_steps = 0
        measured_swaps = []
        measured_steps = []
        for index, original in enumerate(inputs(seed)):
            expected = sorted(original)  # independent original Python list
            bytecode = make_program(original)
            result = run(bytecode, max_steps=MAX_STEPS)
            actual = [int.from_bytes(result.memory[k:k+8],"little")
                      for k in range(0,64,8)]
            assert actual == expected, (seed,index,original,actual,expected)
            assert result.registers[6] == sum(original[i]>original[j]
                                               for i in range(8) for j in range(i+1,8)), (
                                                   seed,index,"swap count mismatch")
            count = result.registers[6]
            measured_swaps.append(count)
            measured_steps.append(result.steps)
            print(json.dumps(dict(event='case', seed=seed, index=index, swaps=count, steps=result.steps), sort_keys=True), flush=True)
            swapping += count > 0
            swaps += count
            maximum_steps = max(maximum_steps, result.steps)
            for backend, mode in ((ir_x86_64,args.x86),(ir_arm64,args.arm64)):
                if mode != "skip":
                    assert native_state(bytecode, backend, mode) == (
                        result.registers,result.memory), (seed,index,backend.__name__)
        assert swapping >= MIN_SWAPPING_CASES, (seed,swapping)
        assert swaps >= MIN_TOTAL_SWAPS, (seed,swaps)
        reports.append(dict(seed=seed,programs=CASES_PER_SEED,
                            swapping_programs=swapping,total_swaps=swaps,
                            maximum_steps=maximum_steps,swap_vector=measured_swaps,
                            step_vector=measured_steps,x86=args.x86,arm64=args.arm64))
    print(json.dumps({"isolated_max_u64":"passed","max_steps_budget":MAX_STEPS,
                      "reports":reports},indent=2))

if __name__ == "__main__":
    main()
