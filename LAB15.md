# Laboratory 15 — genuine Linux exit syscall

Compile an actual x86-64 ELF whose entry point executes the Linux x86
`exit` syscall (RAX=60, RDI=exit status, SYSCALL). Translate it using:

```sh
python -m non_lang --elf original_x86.elf --standalone --linux-exit --output result_arm64.elf
```

The strict decoder recognizes **exactly** `MOV RAX,60; MOV RDI,status;
SYSCALL` using REX.W C7 encodings. It emits the corresponding Linux
AArch64 exit syscall (X8=93, X0=status, SVC #0). Unlike the previous
standalone proof, the source program contains a genuine termination
syscall; the translator does not append an exit stub in this mode.

Four status codes (0,42,127,255) run on native ARM64 without QEMU.
This is an intentionally narrow special-case translator, **not** general
syscall mapping, arbitrary Linux binary compatibility, or a general
instruction/register translation solution.
