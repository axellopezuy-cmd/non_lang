"""Restricted x86-64 -> AArch64 machine-byte translator.

Supported: 48 83 C0 ib (ADD RAX, signed imm8), only imm8 in 0..127.
RAX is represented by X0. AArch64 ADDS updates N,Z,C,V, which match
x86-64 ADD's SF,ZF,CF,OF for this operation. x86 PF and AF are NOT
preserved; translated code must not inspect them.
"""

class UnsupportedInstruction(ValueError):
    """Input is outside the deliberately restricted supported subset."""


def translate(code: bytes) -> bytes:
    """Translate exactly one supported x86-64 instruction to AArch64 bytes."""
    if len(code) != 4 or code[:3] != bytes.fromhex("48 83 c0"):
        raise UnsupportedInstruction("only '48 83 C0 ib' (ADD RAX, imm8) is supported")
    immediate = int.from_bytes(code[3:], "little", signed=True)
    if immediate < 0:
        raise UnsupportedInstruction("negative immediate is not supported")
    # ADDS X0, X0, #imm (64-bit, no shift). ADDS sets ARM NZCV.
    # For ADD with a nonnegative immediate, N/Z/C/V correspond to x86 SF/ZF/CF/OF.
    instruction = 0xB1000000 | (immediate << 10)
    return instruction.to_bytes(4, "little")
