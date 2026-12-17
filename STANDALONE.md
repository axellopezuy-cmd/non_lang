# Laboratory 11: standalone ARM64 ELF

```sh
python -m non_lang --hex 4883c005 --standalone --initial-rax 37 --output program.arm64.elf
qemu-aarch64 ./program.arm64.elf
echo $? # 42
```

Requires `aarch64-linux-gnu-gcc` to assemble and link the output.
The resulting Linux AArch64 ELF has its own `_start` entry and performs
the Linux `exit` syscall. It does **not** need a C test harness.

This is a controlled proof of concept: initial RAX is explicitly set,
only the supported instruction subset is accepted, and exit status
retains only the low eight bits of X0. It does not implement the x86
Linux ABI, dynamic linking, general syscalls, stack setup, or memory
translation. QEMU is used only to execute the ARM64 ELF in x86 CI;
the ELF is native AArch64 code and can run on compatible ARM64 Linux.
