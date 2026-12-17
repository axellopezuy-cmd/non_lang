# Restricted ELF64 extraction (laboratory 10)

```sh
python -m non_lang --elf program.elf --output translated.arm64.bin
```

The ELF reader validates little-endian ELF64, x86-64 ET_EXEC,
program-header bounds and loadable-segment bounds. It accepts only
one executable PT_LOAD segment, with entry point at the beginning,
no executable BSS, and no PT_INTERP or PT_DYNAMIC. It extracts
the bytes for the existing restricted instruction translator.

**This is not an ELF loader.** It does not map virtual memory, handle
relocations, dependencies, the stack, syscalls, or the Linux ABI.
The output remains raw ARM64 instructions, not a runnable ELF.
The tests construct ELF files from machine bytes directly.
