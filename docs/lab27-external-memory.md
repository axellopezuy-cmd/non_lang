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

The x86-64 backend's opt-in `stdin_memory=True` mode reads exactly 64
bytes from standard input before executing any IR instruction, tolerating
short reads. It then probes for one additional byte and rejects both
short and long inputs with exit code 202, zero completed IR steps, and
the existing 336-byte diagnostic wire format. The default backend mode
is unchanged for older laboratories. ARM64 stdin integration remains
separate and is not implied by these x86-64 tests.
