# Lab 23 — Separate bounded data stack (normative specification)

Status: specification only. No interpreter/backend implementation or passing Lab 23 tests claimed.

## Research question

Can a separate data stack with an explicit moving stack pointer preserve values live across two or more nested/recursive calls, including the Lab 22 fixed-slot recursion scenario (mathematical result 6), with identical observable outcomes in the reference interpreter, ARM64 and x86-64?

## Compatibility and state

- Preserve eight 64-bit virtual registers, the existing 256-byte linear memory, and the exact semantics of `LOAD64`/`STORE64`.
- Preserve the independent logical return-address stack of 32 entries and the Lab 21 CALL/RET rules.
- Add an independent **256-byte data-stack region**, initialized to zero, holding **32 slots of 8 bytes**. It is not addressable with LOAD64/STORE64.
- Add an explicit logical data-stack pointer `dsp` (byte offset, initially 0; legal values 0, 8, ..., 256). It is part of the observable machine state, not a ninth virtual register. Stack grows toward increasing offsets.
- Extend the diagnostic/differential state protocol to include `dsp` and **all 256 data-stack bytes**, in addition to the existing registers, ordinary memory, termination, exit/trap classification and completed-step count. Keep the existing return-stack diagnostics consistent.
- Use the same 64-bit representation and byte order as the existing IR memory for stack values. An ordinary successful POP does **not** clear its former slot; stale bytes remain observable. No implicit frame creation, alignment beyond 8-byte slots, or automatic register allocation.

## New opcodes

Add two distinct opcodes to the existing 8-byte IR encoding, with canonical operand validation; do not reinterpret existing opcodes.

- `PUSH vN`: if `dsp == 256`, trap `data_stack_overflow` **before any register, data-stack byte or pointer mutation**. Otherwise store the current 64-bit value of `vN` into bytes `stack[dsp:dsp+8]`, then set `dsp += 8`.
- `POP vN`: if `dsp == 0`, trap `data_stack_underflow` **before any register, data-stack byte or pointer mutation**. Otherwise set `dsp -= 8` and load the 64-bit value at `stack[dsp:dsp+8]` into `vN`.
- Each attempted PUSH/POP, including a trapping attempt, counts as **one completed IR instruction**, following the Lab 21 trap accounting convention. The instruction budget is checked **before** attempting an instruction; an exhausted budget prevents both mutation and a stack trap.
- A trapping PUSH/POP leaves **all registers, ordinary memory, all 256 data-stack bytes, dsp, and the logical return stack** unchanged relative to the state immediately before the instruction. The step counter and termination diagnostic necessarily change; “no state change” excludes those two reporting fields.
- `HALT` with a nonempty data stack terminates normally without implicit unwinding; report the final pointer and bytes. No implicit POP on RET.

## Competing data-stack and return-stack exhaustion

There is **no global priority based on fullness**: traps are determined by the *next executed IR instruction*, after the instruction-budget check. CALL checks only return-stack capacity; PUSH checks only data-stack capacity. Neither operation implicitly pushes to the other stack.

- If both stacks are full and the next instruction is CALL, the 33rd CALL produces the existing return-stack overflow trap; no data-stack mutation.
- If both stacks are full and the next instruction is PUSH, it produces `data_stack_overflow`; no return-stack mutation.
- If the next instruction is RET or POP, apply that instruction's own existing preconditions.
- If the budget is exhausted before any of these, the budget outcome wins without executing the instruction.
- Therefore a recursive program's first overflow is determined by the actual instruction sequence and per-frame PUSH count, not by an arbitrary precedence rule. Both backends must implement the same ordering.

## Acceptance fixtures — define before implementation

1. **Basic LIFO**: push distinct 64-bit patterns, overwrite source registers, pop into other registers; assert ordering, bit preservation, dsp=0 and full 256-byte stack snapshot (including uncleared slots).
2. **Exact boundary**: 32 successful PUSH operations produce dsp=256; the 33rd PUSH traps. Compare pre-trap and post-trap dsp=256, **all 256 stack bytes**, all registers, ordinary memory and return-stack state; assert one additional completed step and exact trap kind. Repeat with a nonzero pattern in the final slot so a partial write is detectable.
3. **Empty POP**: POP at dsp=0 traps; compare the entire pre/post state, including dsp and all 256 stack bytes, not just the trap name.
4. **Two-level live-value spill**: a caller PUSHes a value, makes two nested calls that overwrite its register, then POPs and recovers the original value. Include a second live value saved by the intermediate caller to detect frame aliasing and incorrect LIFO order. Assert exact full state.
5. **Correct recursive preservation**: rework the Lab 22 negative fixed-slot program to PUSH each activation's live value before the recursive CALL and POP it on return. For input 3, independently assert the intended result **6** and exact full state; retain the unchanged Lab 22 fixed-slot case yielding 0 as a regression. Do not merely replace its expected value.
6. **Competing overflow**: construct reachable fixtures with both stacks full; one executes CALL next and must report return overflow, the other executes PUSH next and must report data overflow. Also construct a recursion where data capacity is exhausted first, and one where return capacity is exhausted first. Assert exact pre/post stacks and pointers.
7. **Budget precedence**: stop with zero remaining budget immediately before a failing PUSH, POP or CALL; assert the budget outcome and no attempted-instruction mutation.
8. **Compatibility**: retain Lab 21/22 edge cases and differential fixtures unchanged. Test HALT with outstanding data entries and RET without implicit data-stack cleanup.

## Precommitted generated-suite coverage gate (before structured generator)

The native differential gate uses **two separate deterministic suites of 200 programs each**. Preserve the existing unconstrained random suite, including its naturally occurring traps; do not combine its coverage counters with the structured suite or compare individual programs across generator revisions merely because their seeds are equal.

For the **structured** suite, coverage is counted from **instructions actually executed by the reference interpreter**, once per program per metric (not from opcode presence). Freeze these thresholds before implementing the generator:

| Executed property | Required programs out of 200 |
| --- | ---: |
| At least one successful PUSH | >=170 |
| At least one successful POP | >=160 |
| Both successful PUSH and successful POP | >=150 |
| At least one **taken** backward branch | >=60 |
| A **taken** backward branch while `dsp > 0` | >=40 |
| Successful CALL **and** RET while saved data remains live (`dsp > 0` at both) | >=40 |
| **Both** a taken backward branch with `dsp > 0` and a successful CALL/RET with live data in the same program | >=20 |
| Deliberately invalid terminal programs | 10–20 inclusive |

The PUSH/POP percentages are **basic sanity floors**, not evidence of meaningful coverage on their own: a structured generator can satisfy them almost automatically simply by emitting balanced PUSH/POP pairs in every template. They therefore cannot substitute for the executed control-flow thresholds. The meaningful acceptance conditions are **executed control flow while data is live**, especially the combined condition. A backward branch counts only when its target is actually taken and `dsp > 0` at that transition; merely containing a loop or PUSH does not count. CALL/RET counts only if both execute successfully with `dsp > 0` at their respective transitions. Report all metrics, including overlap, from the reference execution.

Deliberately invalid cases must cover **at least four distinct failure classes**, including **POP on an empty data stack, 33rd PUSH on a full data stack, 33rd CALL on a full return stack, and RET without a pending call**. Do not fill the invalid quota with copies of one trap. Each class must have at least one executed case, with the expected trap and unmodified pre-trap state checked. The remaining invalid cases should vary failure point, state and control flow. Preserve additional directed budget-before-trap and simultaneous-full-stack fixtures independently.

**Canonical structural-shape definition (fixed before measurement):** Parse the complete encoded IR into its ordered instruction list. The shape key includes (1) exact instruction count and opcode at each position; (2) for each BR, BR_IF and CALL, its exact target instruction index and whether that edge is forward, backward or self-directed; (3) the actual stack/control-flow behavior observed by the reference interpreter, represented by the ordered sequence of successful PUSH, successful POP, successful CALL, successful RET, taken backward branch and terminal trap events, with the data-stack depth in 8-byte slots and return-stack depth at each event; (4) the number of backward-branch traversals, maximum data-stack depth, maximum return-stack depth and terminal outcome. For budget-limited programs, record the observed event sequence up to the same fixed execution budget. The shape key **excludes register indices and CONST immediate values**; it also excludes non-control-flow instruction operand indices. Different iteration counts or different reached stack depths therefore yield different shapes, but changing only registers or constants without changing executed control flow or stack behavior does not. Avoid post-hoc bucketing or hash collisions: compare canonical serialized tuples directly (a hash may index them but not define equality).

**Concrete-program identity:** Compare the **complete encoded IR byte string** produced by `encode(program)`, including every opcode, operand byte, immediate and instruction in order. Count distinct byte strings, not source names, seeds, Python objects or truncated hashes.

Track and report **structural diversity** separately from coverage: normalize each generated program by replacing register indices and constant immediates with placeholders, retaining opcode order, branch direction/target relationships, CALL/RET nesting and stack-operation placement. Count distinct normalized shapes among the 200 programs, alongside distinct concrete bytecode programs; require at least **20 distinct normalized shapes** and **180 distinct concrete programs**, with no single normalized shape accounting for more than **40/200**. These diversity thresholds are frozen before generator implementation and are not a replacement for executed coverage. Vary nesting depth, register choices, constants and paths, and report their observed ranges. Keep structured randomness in values, registers, depths and paths; guarantee reachable balanced stack operations and useful CALL/RET and loop combinations rather than relying on chance. Run both 200-program suites against the reference, ARM64 and x86-64, comparing full observable state and terminal outcome. The gate fails if any threshold or distinct-invalid-class requirement is missed, even if all native/reference comparisons pass. Do not relax thresholds after measuring. Require all five CI workflows green on the **same exact head SHA** before proposing integration.

## Oracle, implementation and completion gate

- First add reference interpreter semantics and deterministic fixtures. Capture exact reference state and completed-step counts **from execution**, never guess them.
- Extend both native backends and their diagnostic protocol; compare all registers, 256 bytes of ordinary memory, dsp, 256 bytes of data-stack memory, termination/trap and step count byte-for-byte against the reference.
- Inspect generated native instructions to distinguish **explicit IR PUSH/POP stack traffic** from **compiler/backend-generated register spills**. Do not claim measured register spills merely because the IR executes PUSH/POP.
- Require all existing CI and both native differential suites to pass on the exact head commit before merge. No merge is authorized by this specification alone.
