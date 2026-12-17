# Raw machine-code input

Translate a flat x86-64 machine-code file (not an ELF executable):

```sh
python -m non_lang --input program.x86.bin --output program.arm64.bin
```

For direct hexadecimal input:

```sh
python -m non_lang --hex 4883c005
```

Output is raw little-endian AArch64 instruction bytes, **not** an
independently runnable Linux executable. The CI laboratory wraps those
bytes in an ARM64 test harness and runs that harness under QEMU.

Supported subset: ADD RAX, nonnegative signed imm8; NOP; MOV RAX,[RDI];
MOV [RDI],RAX; short JMP, JZ and JNZ. RAX maps to X0, RDI to X1.
No ELF loader, relocations, imports, syscalls, stack, full x86 flags
or ABI translation yet. Branches must land on instruction boundaries.
