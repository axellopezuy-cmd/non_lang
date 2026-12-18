# Lab 22 — Calling convention (normative specification)

Status: specification first; implementation and acceptance fixtures pending.

## Baseline

The IR has eight 64-bit virtual registers (`v0`–`v7`), 256 bytes of linear memory, and `LOAD64`/`STORE64`. The ARM64 and x86-64 backends already map the eight virtual registers to their existing physical registers; Lab 22 must not silently change those mappings.

`CALL` pushes **only** the next IR instruction index onto the separate logical return-address stack and branches to its target. `RET` pops **only** that address. Neither instruction saves or restores virtual registers or data memory. The existing maximum of 32 pending return addresses, instruction-step accounting, budget precedence, empty-return trap, and overflow behavior remain unchanged.

## ABI v1: explicit caller-saved convention

- Argument 1 through argument 4 are placed in `v0` through `v3` before `CALL`.
- A function returns one 64-bit value in `v0` immediately before `RET`.
- All eight virtual registers are **caller-saved**: a callee may overwrite any of them. The caller must explicitly preserve every value it needs after the call, including any value overwritten while preparing arguments.
- `STORE64` and `LOAD64` to the existing IR memory are the initial explicit save/restore mechanism. Address allocation and avoidance of overlapping slots are the program's responsibility. There is no implicit frame allocation, stack pointer, or dynamic data stack in Lab 22.
- The convention describes well-formed cooperating programs; the interpreter and backends do not enforce argument count or preservation.

## Supported scope and known limit

Lab 22 covers simple calls and nonrecursive nested calls with manually disjoint save slots. Recursion without live values that need saving can also work. **General recursion with live caller values is not supported by this convention's fixed-address storage scheme**: two activations writing the same slot overwrite each other. A future phase may introduce activation-local data storage and explicit spill measurements. The 32-entry return-address stack is not a data stack.

## Acceptance tests, specified before implementation

1. Single call: arguments in `v0`–`v3`, return in `v0`; assert exact registers, memory, exit code, termination kind and IR step count.
2. Nested nonrecursive calls: explicit `STORE64`/`LOAD64` save and restore to **distinct** addresses; assert surviving caller values and full state.
3. Recursion without values live across the recursive call: assert correct termination and state within return-stack and instruction budgets.
4. **Expected limitation, not a generic expected failure:** recursion with a live value stored to one fixed address by two activations. Assert the **specific** overwritten result, memory contents, termination kind and step count. All three engines must agree exactly. Never mark arbitrary errors or arbitrary wrong values as passing.
5. Retain all Lab 21 boundary tests, including the 33rd-CALL trap, budget check, empty RET and HALT with pending returns.

### Reference-oracle procedure

For each fixture, first execute the exact encoded program with the **reference interpreter**, capture its complete outcome and step count, and use that outcome as the differential oracle for ARM64 and x86-64. For the negative fixture, additionally state the intended mathematical result and demonstrate why the fixed-slot program differs; interpreter agreement alone cannot establish that the result is mathematically correct or that the fixture actually exercises the intended overwrite. Pin a deterministic reference snapshot only after running the fixture, rather than inventing an expected number in this specification.

When a dynamic data stack is added later, retain the scenario as a regression but update its program/expected semantics to assert the correct preserved result; do not silently change the expected result of an unchanged fixed-slot program.

## Completion gate

Do not merge until both native differential suites and existing CI checks pass on the exact Lab 22 head commit. No native backend or interpreter change is authorized by this specification alone.
