# Laboratory 17 — expanded registers and arithmetic

The `--linux-program` mode now handles x86-64 XOR RDI,RDI;
MOV RDI,RAX; MOV RAX,RDI; ADD/SUB RDI,imm8; SUB RAX,imm8,
alongside existing ADD/CMP/branches and the terminal exit syscall.
RAX maps to X0, RDI to X1. SUB uses ARM SUBS to preserve N/Z
for supported conditional branches.

A real x86-64 ELF assembled by GNU tools computes 15 - 3 - 2 = 10,
branches on CMP and calls Linux exit(10). The CI native ARM64 runner
executes its translated ELF without QEMU.

Still limited to two mapped general registers, a restricted set of
encodings, one terminal Linux exit syscall, and no general stack,
dynamic linking, memory model or system ABI emulation.
