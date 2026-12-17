"""Restricted x86-64 -> AArch64 machine-byte translator.

RAX -> X0, RDI -> X1. Supports ADD RAX,imm8 (0..127),
CMP RAX,imm8 (0..127), XOR RAX,RAX, NOP, MOV RAX,[RDI],
MOV [RDI],RAX, JMP rel8, JZ rel8 and JNZ rel8.
CMP/XOR preserve ZF for JZ/JNZ. CMP x86 CF is inverted relative to
ARM SUBS C, so unsigned condition branches are NOT supported.
PF/AF, arbitrary x86, system ABI and general memory mapping unsupported.
"""
class UnsupportedInstruction(ValueError):
    """Input is outside the deliberately restricted supported subset."""

def translate(code: bytes) -> bytes:
    """Decode strictly, resolve relative branches, emit AArch64 little-endian."""
    if not code:
        raise UnsupportedInstruction("empty instruction stream")
    decoded = []
    offset = 0
    while offset < len(code):
        if code[offset] == 0x90:
            kind, size, operand = "nop", 1, None
        elif code[offset:offset+3] == bytes.fromhex("48 8b 07"):
            kind, size, operand = "load", 3, None
        elif code[offset:offset+3] == bytes.fromhex("48 89 07"):
            kind, size, operand = "store", 3, None
        elif code[offset:offset+3] == bytes.fromhex("48 31 c0"):
            kind, size, operand = "xor_zero", 3, None
        elif code[offset:offset+3] in (bytes.fromhex("48 83 c0"), bytes.fromhex("48 83 f8")):
            if offset + 4 > len(code):
                raise UnsupportedInstruction(f"truncated arithmetic at byte {offset}")
            operand = int.from_bytes(code[offset+3:offset+4], "little", signed=True)
            if operand < 0:
                raise UnsupportedInstruction(f"negative immediate at byte {offset}")
            kind, size = ("add" if code[offset+2] == 0xC0 else "cmp"), 4
        elif code[offset] in (0xEB, 0x74, 0x75):
            if offset + 2 > len(code):
                raise UnsupportedInstruction(f"truncated branch at byte {offset}")
            kind = {0xEB:"jmp", 0x74:"jz", 0x75:"jnz"}[code[offset]]
            size = 2
            displacement = int.from_bytes(code[offset+1:offset+2], "little", signed=True)
            operand = offset + size + displacement
        else:
            raise UnsupportedInstruction(f"unsupported instruction at byte {offset}")
        decoded.append((offset, kind, operand))
        offset += size

    boundaries = {entry[0]: index for index, entry in enumerate(decoded)}
    boundaries[len(code)] = len(decoded)
    output = bytearray()
    for index, (source_offset, kind, operand) in enumerate(decoded):
        if kind == "nop":
            word = 0xD503201F
        elif kind == "load":
            word = 0xF9400020
        elif kind == "store":
            word = 0xF9000020
        elif kind == "xor_zero":
            # ANDS X0, X0, XZR -> X0=0, Z=1, N/C/V=0.
            word = 0xEA1F0000
        elif kind == "add":
            word = 0xB1000000 | (operand << 10)
        elif kind == "cmp":
            # SUBS XZR, X0, #imm (alias CMP X0, #imm).
            word = 0xF100001F | (operand << 10)
        else:
            if operand not in boundaries:
                raise UnsupportedInstruction(f"branch at byte {source_offset} targets invalid offset {operand}")
            delta = boundaries[operand] - index
            if kind == "jmp":
                if not -(1 << 25) <= delta < (1 << 25):
                    raise UnsupportedInstruction("branch out of range")
                word = 0x14000000 | (delta & 0x3FFFFFF)
            else:
                if not -(1 << 18) <= delta < (1 << 18):
                    raise UnsupportedInstruction("conditional branch out of range")
                word = 0x54000000 | ((delta & 0x7FFFF) << 5) | (0 if kind == "jz" else 1)
        output.extend(word.to_bytes(4, "little"))
    return bytes(output)
