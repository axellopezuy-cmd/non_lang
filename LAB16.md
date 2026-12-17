# Laboratory 16 — mixed instructions and real Linux exit

Native ARM64 CI compiles an external x86-64 ELF using GNU assembler and linker.
The program performs XOR, ADD, CMP, conditional/unconditional branches,
copies RAX into RDI, then sets RAX=60 and issues Linux SYSCALL.
The `--linux-program --standalone` mode translates this entire supported
instruction stream and generates an ARM64 ELF whose **own translated SVC**
terminates with exit status 12; no appended exit stub is used.

This remains a **restricted experimental subset**: only one terminal
Linux exit syscall is allowed, the syscall number must be loaded
immediately before SYSCALL, and the ABI is not generally emulated.
