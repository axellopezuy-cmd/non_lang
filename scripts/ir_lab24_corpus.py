"""Lab 24 deterministic corpus export and acceptance gate."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from non_lang.ir import encode, run, IRTrap, BR, BR_IF, CALL
from scripts.ir_lab23_structured import structured
from scripts.ir_lab23_structured_gate import evaluate, negative_control

SEEDS = (20261217, 20261218)
INVALID = ("pop_empty", "push33", "call33", "ret_empty")


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode("ascii")


def export(seed, directory):
    cases = list(structured(seed=seed))
    evaluate(cases)
    negative_control(seed=seed)
    records = []
    for index, (name, program) in enumerate(cases):
        assert name == f"structured-{seed}-{index}"
        bytecode = encode(program)
        reason = INVALID[index % 40] if index % 40 < 4 else None
        skeleton = [[i.op, i.imm if i.op in ("BR", "BR_IF", "CALL") else None] for i in program]
        # Opcode constants can be integers: use the actual opcode constants below.
        from non_lang.ir import BR, BR_IF, CALL
        skeleton = [[i.op, i.imm if i.op in (BR, BR_IF, CALL) else None] for i in program]
        actual_reason = None
        if reason is not None:
            expected = {
                "pop_empty": "data stack underflow",
                "push33": "data stack overflow",
                "call33": "return stack overflow",
                "ret_empty": "return without call",
            }[reason]
            try:
                run(bytecode, max_steps=1000)
            except IRTrap as exc:
                actual_reason = str(exc)
            assert actual_reason == expected, (
                f"{name}: expected {expected!r}, got {actual_reason!r}")
        records.append({"index": index, "actual_error": actual_reason, "bytecode_hex": bytecode.hex(),
                        "sha256": hashlib.sha256(bytecode).hexdigest(),
                        "structure": skeleton, "invalid_reason": reason})
    assert len(records) == 200
    assert len({r["bytecode_hex"] for r in records}) >= 180
    assert len({canonical(r["structure"]) for r in records}) >= 100
    directory.mkdir(parents=True, exist_ok=True)
    payload = b"".join(canonical(r) for r in records)
    (directory / f"seed-{seed}.jsonl").write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    (directory / f"seed-{seed}.sha256").write_text(digest + "\n", encoding="ascii")
    print(f"seed={seed} count=200 corpus_sha256={digest}", flush=True)
    return records


def compare(directory):
    corpora = {}
    for seed in SEEDS:
        path = directory / f"seed-{seed}.jsonl"
        payload = path.read_bytes()
        expected = (directory / f"seed-{seed}.sha256").read_text().strip()
        assert hashlib.sha256(payload).hexdigest() == expected
        rows = [json.loads(line) for line in payload.splitlines()]
        assert len(rows) == 200 and all(r["index"] == i for i, r in enumerate(rows))
        assert all(hashlib.sha256(bytes.fromhex(r["bytecode_hex"])).hexdigest() == r["sha256"] for r in rows)
        corpora[seed] = rows
    a, b = (corpora[s] for s in SEEDS)
    equal = [i for i in range(200) if a[i]["bytecode_hex"] == b[i]["bytecode_hex"]]
    trivial = [i for i in equal if a[i]["invalid_reason"] is not None]
    structures = [i for i in range(200) if a[i]["structure"] == b[i]["structure"]]
    print(f"exact_same_index={len(equal)}/200 indices={equal}")
    print(f"trivial_invalid_exact={len(trivial)}/200 indices={trivial}")
    print(f"structural_same_index={len(structures)}/200 indices={structures}")
    for seed in SEEDS:
        rows = corpora[seed]
        invalid = [{"index": r["index"], "reason": r["invalid_reason"]}
                   for r in rows if r["invalid_reason"] is not None]
        print(f"seed={seed} unique_bytecodes={len(set(r['bytecode_hex'] for r in rows))} "
              f"unique_structures={len(set(canonical(r['structure']) for r in rows))} "
              f"invalid={json.dumps(invalid, separators=(',', ':'))}")
        assert len(set(r["bytecode_hex"] for r in rows)) >= 180
        assert len(set(canonical(r["structure"]) for r in rows)) >= 100
    assert len(equal) <= 4, f"cross-seed exact same-index collisions {len(equal)} > 4"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("export", "compare"))
    parser.add_argument("--out", type=Path, default=Path("lab24-artifacts"))
    args = parser.parse_args()
    if args.mode == "export":
        for seed in SEEDS:
            export(seed, args.out)
        compare(args.out)
    else:
        compare(args.out)


if __name__ == "__main__":
    main()
