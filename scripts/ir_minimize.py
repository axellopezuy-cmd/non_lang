"""Deterministic IR mismatch reducer. Never accept a different divergence."""
from dataclasses import dataclass
import json
import subprocess
from collections import Counter
from pathlib import Path
from non_lang.ir import Instruction, encode, decode, BR, BR_IF, CONST, REGISTERS, MEMORY_SIZE

@dataclass(frozen=True)
class Observation:
    exit_code: int
    stdout: bytes
    stderr: bytes

def signature(reference: Observation, native: Observation):
    """Pin the original outcome pair and first differing byte of each channel."""
    if reference == native:
        return None
    def difference(a, b):
        if a == b:
            return None
        return next((i for i in range(min(len(a), len(b))) if a[i] != b[i]),
                    min(len(a), len(b)))
    return (reference.exit_code, native.exit_code,
            difference(reference.stdout, native.stdout),
            difference(reference.stderr, native.stderr),
            len(reference.stdout), len(native.stdout),
            len(reference.stderr), len(native.stderr))

def remove_range(program, start, stop):
    """Reject deletions that remove any remaining branch target."""
    kept = [i for n, i in enumerate(program) if not start <= n < stop]
    if not kept:
        return None
    mapping = {old: new for new, old in enumerate(n for n in range(len(program))
                                                    if not start <= n < stop)}
    result = []
    for ins in kept:
        if ins.op in (BR, BR_IF):
            if ins.imm not in mapping:
                return None
            ins = Instruction(ins.op, ins.dst, ins.a, ins.b, mapping[ins.imm])
        result.append(ins)
    return result

def minimize(original: bytes, evaluate, max_steps=1000, exception_report=None):
    """evaluate(bytes, max_steps) -> (reference Observation, native Observation).
    Evaluation must enforce the IR instruction budget and a process timeout.
    """
    program = decode(original)
    baseline = signature(*evaluate(original, max_steps))
    if baseline is None:
        raise ValueError("original does not diverge")
    attempts = 0
    failures = Counter()
    def accept(candidate):
        nonlocal attempts
        if candidate is None:
            return False
        try:
            data = encode(candidate)
            decode(data)  # Validate before running.
            attempts += 1
            return signature(*evaluate(data, max_steps)) == baseline
        except Exception as exc:
            # Never accept a crashing candidate; retain cause and count for review.
            key = f"{type(exc).__module__}.{type(exc).__qualname__}: {exc}"
            failures[key] += 1
            return False
    # ddmin: remove progressively smaller contiguous chunks.
    granularity = 2
    while len(program) > 1:
        chunk = max(1, (len(program) + granularity - 1) // granularity)
        reduced = False
        for start in range(0, len(program), chunk):
            candidate = remove_range(program, start, min(len(program), start + chunk))
            if accept(candidate):
                program, reduced = candidate, True
                granularity = max(2, granularity - 1)
                break
        if not reduced:
            if chunk == 1:
                break
            granularity = min(len(program), granularity * 2)
    # Simplify only CONST immediates; never change branch targets.
    for index, ins in enumerate(program):
        if ins.op != CONST:
            continue
        for value in (3, 2, 4, 5, 6, 7, 8, 9, 1, 0, 248, 249, 255, 256, 0xffffffff):
            if value == ins.imm:
                break
            candidate = list(program)
            candidate[index] = Instruction(ins.op, ins.dst, ins.a, ins.b, value)
            if accept(candidate):
                program = candidate
                break
    if exception_report is not None:
        exception_report.update({"rejected_by_exception": sum(failures.values()),
                                 "exception_causes": dict(sorted(failures.items()))})
    return encode(program), baseline, attempts

def save_regression(path, *, seed, original, minimized, baseline, max_steps):
    """Persist both exact bytecodes, seed, and immutable mismatch signature."""
    payload = {"format": 1, "seed": seed, "max_steps": max_steps,
               "original_hex": original.hex(), "minimized_hex": minimized.hex(),
               "signature": list(baseline)}
    Path(path).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return payload

def load_regression(path):
    payload = json.loads(Path(path).read_text())
    if payload["format"] != 1:
        raise ValueError("unknown regression format")
    for key in ("original_hex", "minimized_hex"):
        decode(bytes.fromhex(payload[key]))
    return payload
