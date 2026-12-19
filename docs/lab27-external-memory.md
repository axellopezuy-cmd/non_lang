# Lab 27 — externally preloaded memory and step budget

The interpreter receives exactly 64 bytes of initial memory (eight little-endian
unsigned 64-bit integers). The bubble-sort program is built with
`make_program(values, initialize=False)`: the eight embedded memory writes
are absent, but the three control setup instructions remain.

The sorting core costs **603 + 2 × swaps** IR steps. With the three remaining
control setup instructions, the externally initialized variant costs
**606 + 2 × swaps**. At most 28 swaps occur for eight values, so the
worst-case valid execution is **662 steps**. The fixed regression cases are:

| Input | Swaps | Interpreter steps |
|---|---:|---:|
| Ascending | 0 | 606 |
| Mixed | 17 | 640 |
| Descending | 28 | 662 |

**Decision:** use a Lab 27-specific budget of **993** (150% of 662) for
the externally initialized bubble-sort native integration tests. Do not
change the Lab 26 budget of 1437 or its regression tests. The budget is
an execution limit, not the expected step count.

Both native backends' opt-in `stdin_memory=True` mode reads exactly 64
bytes from standard input before executing any IR instruction, tolerating
short reads. It then probes for one additional byte and rejects both
short and long inputs with exit code 202, zero completed IR steps, and
the existing 336-byte diagnostic wire format. The default backend modes are unchanged for older laboratories.

## Lab 27 acceptance and evidence scope

The same 296-byte IR bytecode (SHA-256
`f5691eb05229ebec6a8816c3410942fc39bc15dc1ca942edba0f01c5b0a21ec3`)
was verified across 88 valid inputs: 40 from each of seeds 20261217 and
20261218, plus eight fixed cases (all equal, ascending, descending,
duplicates, extremes, eight large distinct descending, maximum u64 at the
first position, maximum u64 at the last position). Each backend builds
**one executable** and runs all 88 inputs against the interpreter's full
state. The large descending case explicitly logs **28 swaps and 662 IR
steps**. The bytecode hash remains unchanged between the x86-64 corpus
runs of 80, 86 and 88 cases, and the ARM64 corpus run. Executable hashes
are per build, not a cross-build reproducibility guarantee.

The invalid input lengths 0, 1, 63, 65, 66 and 128 bytes are rejected
with exit status 202, zero IR steps and the diagnostic record. This is
an **exactly 64 bytes** protocol, not variable-length input.

Fragmented pipe input is sent in writes of 13, 24 and 27 bytes, with
50 ms pauses. The syscall trace is **functional correctness and partial
read evidence**, not a benchmark. The kernel may coalesce writes; the
acceptance criterion is at least two positive stdin reads, totaling
64 bytes, plus an interpreter-equivalent final state. In the final
observed CI on commit `891de0ec737c49ec3db0fa8040732060fc761549`:

| Execution | Evidence from log | What is established |
|---|---|---|
| x86-64 native, tests | `read_sizes=[37,27]` | Two partial reads, 64 bytes total, full state match |
| ARM64 native, arm64-native | `read_sizes=[37,27]` | Two partial reads, 64 bytes total, full state match |
| ARM64 under QEMU, arm64-runtime | Functional test passes; host strace is not a direct trace of guest read syscalls | Functional equivalence only; **not** independent proof of guest partial reads |

The earlier ARM64 native run recorded `read_sizes=[13,24,27]` (three
positive reads); the final commit's native run recorded `[37,27]`
(two). Therefore the final commit proves **two** native positive reads
on each architecture, while an earlier ARM64 run separately proves
three. Neither trace establishes performance or timing guarantees.

Verified CI runs for that commit: [tests](https://github.com/axellopezuy-cmd/non_lang/actions/runs/50424560941),
[arm64-native](https://github.com/axellopezuy-cmd/non_lang/actions/runs/50424560925),
[arm64-runtime](https://github.com/axellopezuy-cmd/non_lang/actions/runs/50424560889),
[ir-x86-64-differential](https://github.com/axellopezuy-cmd/non_lang/actions/runs/50424560974),
[ir-arm64-differential](https://github.com/axellopezuy-cmd/non_lang/actions/runs/50424560971).

**Proven:** one invariant bytecode sorts multiple fixed-size external
inputs in both native backends, with validated error behavior and
observed partial reads. **Not proven:** file input, arbitrary-sized
input, interactive applications, or native performance under strace.
