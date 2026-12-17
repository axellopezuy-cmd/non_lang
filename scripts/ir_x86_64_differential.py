"""Native x86-64 differential suite, including deterministic generated programs."""
import platform
import random
import subprocess
import tempfile
from pathlib import Path
from non_lang.ir import (Instruction as I, encode, run, IRTrap, CONST, MOV, ADD, SUB,
                         EQ, LT_U, BR, BR_IF, HALT, LOAD64, STORE64)
from non_lang.ir_x86_64 import build, SPILL_COUNT
from scripts.ir_arm64_differential import cases

SEEDS = (0, 1, 42, 20261217, 0xDEADBEEF)
GENERATED_PER_SEED = 40

def generated(seed, count=GENERATED_PER_SEED):
    rng = random.Random(seed)
    ops = (CONST, MOV, ADD, SUB, EQ, LT_U, LOAD64, STORE64)
    for index in range(count):
        program = []
        for _ in range(rng.randint(1, 24)):
            op = rng.choice(ops)
            program.append(I(op, dst=rng.randrange(8), a=rng.randrange(8),
                             b=rng.randrange(8), imm=rng.getrandbits(32) if op == CONST else 0))
        program.append(I(HALT, a=rng.randrange(8)))
        yield f"seed-{seed}-case-{index}", program

def main():
    if platform.machine().lower() not in ("x86_64", "amd64"):
        raise RuntimeError("native x86-64 required")
    total = 0
    with tempfile.TemporaryDirectory() as tmp:
        source, exe = Path(tmp)/"case.S", Path(tmp)/"case.elf"
        suites = list(cases()) + [item for seed in SEEDS for item in generated(seed)]
        for name, program in suites:
            code = encode(program)
            try:
                expected = run(code, max_steps=1000)
            except IRTrap:
                expected = None
            build(code, source, exe, max_steps=1000)
            result = subprocess.run([str(exe)], capture_output=True, check=False)
            if expected is None:
                assert result.returncode == 200 and not result.stdout, (name, result.returncode, result.stdout.hex())
            else:
                expected_bytes = b"".join(r.to_bytes(8, "little") for r in expected.registers) + expected.memory
                assert result.returncode == 0 and result.stdout == expected_bytes, (
                    name, result.returncode, result.stdout.hex(), expected_bytes.hex())
            total += 1
            print("PASS", name)
    print(f"PASS total={total}, fixed={len(list(cases()))}, generated={len(SEEDS)*GENERATED_PER_SEED}")
    print(f"seed list: {SEEDS}; x86-64 virtual register spills={SPILL_COUNT}")
    print("NOTE: recursion is not an IR v0.1 operation; trap-state and steady-state benchmarks pending.")

if __name__ == "__main__":
    main()
