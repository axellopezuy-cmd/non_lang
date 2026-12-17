# Laboratory 18 — non_lang IR v0.1 (reference semantics)

This introduces a **separate** portable instruction format. Labs 1–17 and
their x86-64-to-ARM64 translation path remain unchanged.

## Binary encoding
Each instruction occupies exactly 8 bytes:
`opcode:u8 | dst:u8 | a:u8 | b:u8 | imm:u32 (little-endian)`.
Programs are nonempty sequences of complete instructions. Register indices
must be 0–7 even for unused operand fields. Branch targets are absolute
zero-based **instruction indices**, checked before execution.

## Machine state
- Eight unsigned 64-bit registers r0–r7, initially zero.
- 256 bytes of zero-initialized linear memory; address 0 is valid.
- Arithmetic ADD/SUB wraps modulo 2^64.
- EQ and LT_U write exactly 0 or 1; there are **no flags**.
- BR_IF branches when the selected register is nonzero.
- LOAD64 and STORE64 access 8 bytes in **little-endian** order.
- Unaligned loads/stores are legal. Invalid bounds trap before modification.
- HALT reports the low 8 bits of its source register as exit code.
- Falling off the instruction stream traps. A configurable step budget traps
  infinite loops. No stack, threads, host syscalls, or undefined behavior.

## Opcodes
1 CONST dst,imm; 2 MOV dst,a; 3 ADD dst,a,b; 4 SUB dst,a,b;
5 EQ dst,a,b; 6 LT_U dst,a,b; 7 BR imm; 8 BR_IF a,imm;
9 HALT a; 10 LOAD64 dst,[a]; 11 STORE64 [a],b.

The reference interpreter is the semantic oracle for future backends.
Comparison with LLVM must be preregistered before running benchmarks:
candidate thresholds are >=10% relative improvement in correct programs
and <=20% execution-time regression; these are provisional hypotheses,
not empirical findings. Record register spills on both architectures,
especially x86-64, when native backends exist.

Run: `python -m unittest discover -s tests -v`.
