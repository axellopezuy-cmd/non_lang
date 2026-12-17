# non_lang

Experimental x86-64 machine bytes → AArch64 machine bytes translator, without a source language or a source-level compiler.

## Milestone 2: first condition flags

Supported input: exactly `48 83 C0 ib` (`ADD RAX, imm8`) with signed imm8 from 0 through 127. Test convention: RAX maps to X0.

Example:

```sh
python3 -m non_lang 4883c005
# 001400b1
python3 -m unittest discover -s tests -v
```

The output encodes `ADDS X0, X0, #5` (little-endian). Unlike `ADD`, `ADDS` updates ARM64 NZCV. For this restricted addition, ARM N/Z/C/V correspond to x86 SF/ZF/CF/OF respectively.

**Not yet semantically complete:** x86 PF (parity) and AF (auxiliary carry) are not computed; the translated instruction is only equivalent for consumers that do not observe these flags. The translator rejects other instructions, negative immediates and extra bytes. It does not parse ELF files, execute translated code, emulate memory, or support branches.

## Next

Build an explicit x86 state model including PF and AF, compare against an x86 reference executor, and validate AArch64 execution in an isolated emulator before translating multi-instruction blocks.
