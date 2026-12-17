"""Restricted x86-64 -> AArch64 machine-byte translator.

RAX -> X0; RDI -> X1 (pointer). Supported: ADD RAX,imm8 (0..127),
NOP, MOV RAX,[RDI], MOV [RDI],RAX. Memory accesses require a valid
8-byte accessible pointer in X1. No general ABI or memory mapping.
ADDS maps SF/ZF/CF/OF to NZCV; PF and AF are not preserved.
"""
class UnsupportedInstruction(ValueError):
    """Input is outside the deliberately restricted supported subset."""

def translate(code: bytes) -> bytes:
    """Translate a complete, strictly decoded stream of supported instructions."""
    if not code:
        raise UnsupportedInstruction("empty instruction stream")
    output = bytearray()
    offset = 0
    while offset < len(code):
        if code[offset] == 0x90:
            word, size = 0xD503201F, 1  # NOP
        elif code[offset:offset + 3] == bytes.fromhex("48 8b 07"):
            word, size = 0xF9400020, 3  # LDR X0, [X1]
        elif code[offset:offset + 3] == bytes.fromhex("48 89 07"):
            word, size = 0xF9000020, 3  # STR X0, [X1]
        elif code[offset:offset + 3] == bytes.fromhex("48 83 c0"):
            if offset + 4 > len(code):
                raise UnsupportedInstruction(f"truncated ADD at byte {offset}")
            immediate = int.from_bytes(code[offset + 3:offset + 4], "little", signed=True)
            if immediate < 0:
                raise UnsupportedInstruction(f"negative immediate at byte {offset}")
            word, size = 0xB1000000 | (immediate << 10), 4
        else:
            raise UnsupportedInstruction(f"unsupported instruction at byte {offset}")
        output.extend(word.to_bytes(4, "little"))
        offset += size
    return bytes(output)
