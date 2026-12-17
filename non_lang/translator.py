"""Restricted x86-64 -> AArch64 machine-byte translator.

Supported: sequences of 48 83 C0 ib (ADD RAX, signed imm8 with ib 0..127)
and 90 (NOP). RAX maps to X0. ADDS preserves SF/ZF/CF/OF in NZCV.
PF and AF are NOT preserved. No branches, memory or ABI translation yet.
"""

class UnsupportedInstruction(ValueError):
    """Input is outside the deliberately restricted supported subset."""


def translate(code: bytes) -> bytes:
    """Translate a complete stream of supported x86-64 instructions.

    Decode strictly: never silently skip unknown or truncated bytes.
    Each emitted ARM64 instruction is 4 bytes, little-endian.
    """
    if not code:
        raise UnsupportedInstruction("empty instruction stream")
    output = bytearray()
    offset = 0
    while offset < len(code):
        if code[offset] == 0x90:
            output.extend((0xD503201F).to_bytes(4, "little"))  # NOP
            offset += 1
        elif code[offset:offset + 3] == bytes.fromhex("48 83 c0"):
            if offset + 4 > len(code):
                raise UnsupportedInstruction(f"truncated ADD at byte {offset}")
            immediate = int.from_bytes(code[offset + 3:offset + 4], "little", signed=True)
            if immediate < 0:
                raise UnsupportedInstruction(f"negative immediate at byte {offset}")
            word = 0xB1000000 | (immediate << 10)  # ADDS X0, X0, #imm
            output.extend(word.to_bytes(4, "little"))
            offset += 4
        else:
            raise UnsupportedInstruction(f"unsupported instruction at byte {offset}")
    return bytes(output)
