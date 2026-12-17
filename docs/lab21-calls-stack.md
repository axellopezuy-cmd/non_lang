# Lab 21 — Calls and stack (design contract, not yet implemented)

Starting point: merged IR v0.1, eight 64-bit virtual registers, 256-byte linear memory, deterministic instruction budget, x86-64 and AArch64 native differential runners. Existing backends map all eight registers directly and report zero spills.

## First vertical slice

Implement one non-recursive call and return in the reference interpreter and both backends, then add nested calls and bounded recursion. Keep the existing instruction encoding (8 bytes) and observable state protocol unchanged where possible. Add opcodes rather than silently reinterpreting existing instructions.

Proposed IR semantics (to validate in tests before backend changes):
- CALL target: push the address of the following IR instruction on a **separate logical return-address stack**; jump to a verified instruction index.
- RET: pop the return address and resume; empty stack is a deterministic trap.
- Return-stack depth is bounded by a named constant; overflow traps **before** modifying stack state.
- HALT terminates execution regardless of depth; tests must specify whether outstanding frames are permitted.
- Every executed CALL and RET counts as one IR instruction. The instruction budget continues across calls.
- The return-address stack is distinct from the 256-byte data memory; this avoids changing existing LOAD64/STORE64 semantics.
- Existing eight virtual registers are shared across calls for the first slice. A later explicit calling convention will define arguments, return values, caller/callee-saved registers and frame-local storage. Do not claim spills are measured before that convention exists.

## Required differential tests

1. Single CALL to a subroutine that updates a register, RET to HALT; exact reference/native register and memory state.
2. Nested CALL/RET and return-address ordering.
3. RET on empty stack; overflow at the precise depth boundary.
4. Recursion exhausting the instruction budget, with matching diagnostic outcome and completed-step count.
5. Branches into/out of callable code, CALL target validation, and malformed bytecode.
6. Repeat each case on both x86-64 and AArch64 native CI; retain regression fixtures.

## ABI and spills: next slice

Define a frame layout, stack alignment, arguments/return convention, and caller/callee preservation separately for each target. Force live values across a CALL so that a test can observe actual save/restore traffic. Measure spills from emitted instructions, not an assumed counter. Benchmark native execution excluding process startup only after the semantic differential suite passes.

## Safety gate

Do not change main or merge this lab until both native differential suites and all existing CI checks pass on the exact head commit. Preserve the archived 248-iteration investigation independently in issue #2.
