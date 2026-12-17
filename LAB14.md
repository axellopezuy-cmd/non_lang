# Laboratory 14 — external x86-64 ELF input

The native ARM64 CI runner uses GNU x86-64 assembler and linker to
produce a genuine ELF64 ET_EXEC file from a separate assembly source.
The translator receives **only the compiled ELF bytes**, via
`python -m non_lang --elf external_x86.elf --standalone --output translated.arm64.elf`.
The generated ARM64 ELF executes directly on ARM64 hardware without QEMU.

The source uses ordinary x86-64 mnemonics, not hand-authored machine bytes.
Its supported instructions compute RAX=12 and reach the end of the
executable code section; the generated ARM64 standalone wrapper exits
with code 12. This **does not** yet execute the original x86 ELF as a
complete Linux process: the original source has no x86 Linux exit syscall,
and the translator still handles only a restricted code section, not
general ELF process semantics or dynamic linking.
