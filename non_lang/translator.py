"""Minimal x86-64 -> AArch64 machine-byte translation experiment.

Only 48 83 C0 ib (ADD RAX, signed imm8), with nonnegative imm8.
This does not preserve x86 condition flags. Not a general-purpose translator.
"""

class UnsupportedInstruction(ValueError):
    """The input is outside the intentionally restricted supported subset."""


def translate(code: bytes) -> bytes:
    """Translate one supported x86-64 instruction to AArch64 little-endian bytes."""
    if len(code) != 4 or code[:3] != bytes.fromhex("48 83 c0"):
        raise UnsupportedInstruction("only '48 83 C0 ib' (ADD RAX, imm8) is supported")
    immediate = int.from_bytes(code[3:], "little", signed=True)
    if immediate < 0:
        raise UnsupportedInstruction("negative immediate requires a different encoding")
    # AArch64 ADD (immediate), 64-bit: sf=1, op=0, S=0, fixed=10001,
    # sh=0, imm12, Rn=0 (X0), Rd=0 (X0).
    instruction = 0x91000000 | (immediate << 10)
    return instruction.to_bytes(4, "little")
