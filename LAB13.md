# Laboratory 13: x86 XOR and CMP with native ARM64 execution

New supported x86-64 machine instructions:

- `48 31 C0` — `XOR RAX,RAX` → AArch64 `ANDS X0,X0,XZR`; result zero, ZF=1.
- `48 83 F8 nn` — `CMP RAX,imm8`, immediate 0..127 → AArch64 `SUBS XZR,X0,#imm`.
- Existing `JZ` and `JNZ` can now use ZF produced by `CMP` and `XOR`.

Six native ARM64 standalone executable cases are run on GitHub's ARM64 runner,
including both conditional paths. The x86 CMP carry flag (borrow) has
opposite polarity from ARM SUBS carry, so **only equality-based branches
are supported**. Parity and auxiliary carry flags are not translated.
