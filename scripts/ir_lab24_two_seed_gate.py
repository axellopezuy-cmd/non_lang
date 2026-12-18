"""Lab 24 predeclared two-seed structural gate; no averaging or seed substitution."""
from scripts.ir_lab23_structured import structured
from scripts.ir_lab23_structured_gate import evaluate, negative_control

SEEDS = (20261217, 20261218)
PROGRAMS_PER_SEED = 200


def main():
    for seed in SEEDS:
        print(f"LAB24 seed={seed} count={PROGRAMS_PER_SEED}", flush=True)
        negative_control(seed=seed)
        evaluate(structured(seed=seed, count=PROGRAMS_PER_SEED))
        print(f"PASS LAB24 seed={seed} independent gate", flush=True)


if __name__ == "__main__":
    main()
