# non_lang

Experimental binary-to-binary translator: x86-64 machine-code bytes to AArch64 machine-code bytes.

## Scope (first milestone)

A deliberately restricted proof of concept: translate the exact x86-64 instruction `48 83 C0 ib` (`ADD RAX, imm8`) into AArch64 `ADD X0, X0, #imm` when the immediate is nonnegative. The mapping RAX → X0 is a test convention, **not** a complete ABI or CPU-state mapping.

**Important:** x86 ADD updates condition flags; AArch64 ADD without S does not. Therefore this is **not yet semantically equivalent** for programs that observe flags. The translator rejects unsupported instructions and negative immediates. It does not run binaries, parse ELF, translate memory accesses or support arbitrary control flow.

## Run

```sh
python3 -m unittest discover -s tests -v
python3 -m non_lang 4883c005
# 00140091
```

The output is the little-endian encoding of `add x0, x0, #5`. The first milestone verifies **encoding**, not full-program portability.

## Next milestones

Implement explicit x86 CPU state (registers, flags, memory), a semantic test oracle, more instructions, basic-block translation and then an executable loader. Only execute translated code in an isolated test environment.
