# Laboratory 19 — ARM64 backend and differential oracle

- Eight IR registers map directly to ARM64 x9–x16: **zero spills** in this backend.
- Compile IR to native AArch64 assembly; execute as a static Linux ELF, without QEMU.
- Each HALT emits 64 bytes of register state plus 256 bytes of memory to stdout.
- Compare **all 320 bytes** to the interpreter, case by case. Any mismatch fails CI.
- A memory, instruction-budget, or fallthrough trap exits with status 200.
- Unaligned loads/stores are implemented bytewise, explicitly little-endian.
- Instruction budget counts every IR instruction, including branches.
- Initial memory and all registers are zero.
- Nine adversarial programs cover arithmetic, unsigned overflow, comparisons,
  memory, unaligned accesses, aliasing, bounds, loops, and traps.
- Timings are collected as exploratory process-inclusive measurements, **not**
  steady-state benchmarks or LLVM comparisons.
- Register spills on ARM64: zero by construction; x86-64 backend not yet built.
- Prior x86-64-to-ARM64 translator remains unchanged.

The reference result's exit_code is the low 8 bits of the HALT source register.
The native executable exits 0 on success because stdout carries the full state.
