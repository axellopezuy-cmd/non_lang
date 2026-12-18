# Lab 24 — Generator diversity, real spills, and execution timing (normative specification)

Status: acceptance criteria frozen before implementation or measurement. This specification does **not** claim passing Lab 24 tests.

## Scope and order

1. **Structural generator variation** is the first deliverable and the gate for further Lab 24 work.
2. **Real register spills** across nested calls and recursion, with exact reference/ARM64/x86-64 differential state comparison.
3. **Execution timing excluding process startup**, measured separately from compilation, launching, and initialization.

Do not claim the latter two stages complete until their own fixtures and measurements are committed and verified.

## Why this gate exists

Lab 23 passed with **188/200 distinct encoded IR byte strings**, only eight above its frozen **180/200** minimum, despite 60 structural shapes and 148 executed backward-branch cases. Lab 23's final commit fixed the negative control, not generator diversity. Lab 24 must demonstrate that the generator does not pass only because one favorable seed was selected.

## Precommitted seed protocol (no cherry-picking)

The two structured-suite seeds are fixed **now**, before changing the generator or observing Lab 24 results:

- **Seed A: 20261217** (Lab 23 baseline).
- **Seed B: 20261218** (independent predeclared second seed).

Generate **exactly 200 structured programs for each seed**. Evaluate and report **each seed separately**; no averaging, pooling, selecting a better seed, substituting a seed, or reducing the suite size. A failure on either seed fails Lab 24. Additional exploratory seeds may be reported but cannot replace either fixed seed or change the acceptance decision. Record seed, generator revision SHA, exact command, and all counts in CI logs. If a seed fails, fix the generator and rerun **both original seeds**, not new seeds.

## Frozen per-seed acceptance criteria

Use the same reference-executed event definitions, full encoded-byte identity, canonical structural-shape identity, 1000-step budget, and invalid-class checks specified in `docs/lab23-data-stack.md` and implemented in `scripts/ir_lab23_structured_gate.py`. Every row must pass **independently for each seed**:

| Metric, out of 200 | Minimum |
| --- | ---: |
| Successful PUSH | 170 |
| Successful POP | 160 |
| Both successful PUSH and POP | 150 |
| Executed taken backward branch | 60 |
| Taken backward branch with live data stack | 40 |
| Successful CALL and RET with live data stack | 40 |
| Combined live backward branch and live CALL/RET | 20 |
| Distinct canonical structural shapes | 20 |
| **Distinct complete encoded IR byte strings** | **180** |

Also require: largest single structural-shape frequency **at most 40/200**; **10–20** intentionally invalid cases spanning all four specified trap classes; and the complete differential comparisons against the reference, ARM64 and x86-64. Do not lower or revise any threshold after inspecting outcomes.

## Genuine variation

Introduce independent, seed-driven structural choices that change executed control flow and stack behavior (for example loop-body variants, call depth, live stack depth, instruction ordering and reached paths), not merely constants, register renaming, or program labels. Preserve reachable stack operations and valid CALL/RET behavior. Report observed shape diversity and concrete bytecode diversity per seed; include at least one test proving that structural choices can change canonical shape rather than only bytes.

## Negative control and CI gate

For **each** fixed seed, deliberately degrade the corpus so the gate rejects it specifically for insufficient executed backward-branch coverage, and assert that rejection reason. A negative-control failure to reject is a failed workflow. Run the full unit and differential checks on the **same exact head SHA** and require all five existing CI workflows green before proposing integration. Record both seeds' metric tables in logs and the PR.

## Subsequent stages

After the two-seed gate passes, implement and test real spills across nested calls and recursion (including full stack-byte and pointer comparisons). Then benchmark execution excluding process startup, recording methodology, warmup, repetitions, variance, and separate launch/compile overhead. Neither stage may weaken the frozen generator gate.
