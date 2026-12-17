"""Restricted mixed arithmetic, control-flow and Linux exit syscall translation.

Only x86-64 exit(60) is supported. RAX -> X0, RDI -> X1.
The syscall requires a preceding MOV RAX,60; no other syscall numbers.
"""
from .translator import UnsupportedInstruction

def translate_linux_program(code: bytes) -> bytes:
    if not code:
        raise UnsupportedInstruction("empty program")
    decoded = []
    offset = 0
    while offset < len(code):
        tail = code[offset:]
        if tail.startswith(bytes.fromhex("48 31 c0")):
            kind, size, arg = "xor", 3, None
        elif tail.startswith(bytes.fromhex("48 31 ff")):
            kind, size, arg = "xor_rdi", 3, None
        elif tail.startswith(bytes.fromhex("48 89 f8")):
            kind, size, arg = "copy_rdi_rax", 3, None
        elif tail.startswith(bytes.fromhex("48 89 c7")):
            kind, size, arg = "copy_rax_rdi", 3, None
        elif len(tail) >= 3 and tail[:3] in (
            bytes.fromhex("48 83 c0"), bytes.fromhex("48 83 e8"),
            bytes.fromhex("48 83 f8"), bytes.fromhex("48 83 c7"),
            bytes.fromhex("48 83 ef")):
            if len(tail) < 4:
                raise UnsupportedInstruction("truncated arithmetic")
            arg = int.from_bytes(tail[3:4], "little", signed=True)
            if arg < 0:
                raise UnsupportedInstruction("negative immediate unsupported")
            kind = {0xc0:"add", 0xe8:"sub", 0xf8:"cmp", 0xc7:"add_rdi", 0xef:"sub_rdi"}[tail[2]]
            size = 4
        elif tail.startswith(bytes.fromhex("48 c7 c0")) or tail.startswith(bytes.fromhex("48 c7 c7")):
            if len(tail) < 7:
                raise UnsupportedInstruction("truncated MOV")
            arg = int.from_bytes(tail[3:7], "little", signed=True)
            if not 0 <= arg <= 65535:
                raise UnsupportedInstruction("MOV immediate must fit 16 bits")
            kind, size = ("mov_rax" if tail[2] == 0xc0 else "mov_rdi"), 7
        elif tail.startswith(bytes.fromhex("0f 05")):
            kind, size, arg = "syscall", 2, None
        elif tail[0] == 0x90:
            kind, size, arg = "nop", 1, None
        elif tail[0] in (0xeb, 0x74, 0x75):
            if len(tail) < 2:
                raise UnsupportedInstruction("truncated branch")
            kind = {0xeb:"jmp", 0x74:"jz", 0x75:"jnz"}[tail[0]]
            size = 2
            arg = offset + size + int.from_bytes(tail[1:2], "little", signed=True)
        else:
            raise UnsupportedInstruction(f"unsupported instruction at byte {offset}")
        decoded.append((offset, kind, arg))
        offset += size
    if decoded[-1][1] != "syscall":
        raise UnsupportedInstruction("program must end with SYSCALL")
    # Conservative static validation: require exactly one MOV RAX,60,
    # immediately before the final SYSCALL. No earlier syscall permitted.
    if len(decoded) < 2 or decoded[-2][1:] != ("mov_rax", 60):
        raise UnsupportedInstruction("SYSCALL must follow MOV RAX,60")
    if any(kind == "syscall" for _, kind, _ in decoded[:-1]):
        raise UnsupportedInstruction("only one terminal syscall supported")
    if any(kind == "mov_rax" and arg == 60 for _,kind,arg in decoded[:-2]):
        raise UnsupportedInstruction("syscall number setup must be terminal")
    boundaries = {entry[0]: i for i,entry in enumerate(decoded)}
    # Do not allow branches to skip syscall-number setup or exit the stream.
    boundaries[len(code)] = len(decoded)
    words = []
    for i,(src,kind,arg) in enumerate(decoded):
        if kind == "xor":
            word = 0xea1f0000
        elif kind == "xor_rdi":
            word = 0xea1f0021  # ANDS X1,X1,XZR
        elif kind == "copy_rdi_rax":
            word = 0xaa0103e0  # MOV X0,X1
        elif kind == "copy_rax_rdi":
            word = 0xaa0003e1  # MOV X1,X0
        elif kind == "add":
            word = 0xb1000000 | (arg << 10)
        elif kind == "sub":
            word = 0xf1000000 | (arg << 10)  # SUBS X0,X0,#imm
        elif kind == "add_rdi":
            word = 0xb1000021 | (arg << 10)  # ADDS X1,X1,#imm
        elif kind == "sub_rdi":
            word = 0xf1000021 | (arg << 10)  # SUBS X1,X1,#imm
        elif kind == "cmp":
            word = 0xf100001f | (arg << 10)
        elif kind == "mov_rax":
            word = 0xd2800000 | (arg << 5)
        elif kind == "mov_rdi":
            word = 0xd2800001 | (arg << 5)
        elif kind == "nop":
            word = 0xd503201f
        elif kind == "syscall":
            # x86 exit status in RDI/X1; ARM exit status in X0, nr 93 in X8.
            # Move status first, then select the AArch64 syscall.
            words.extend((0xaa0103e0, 0xd2800ba8, 0xd4000001))
            continue
        else:
            if arg not in boundaries or boundaries[arg] >= len(decoded)-1:
                raise UnsupportedInstruction(f"invalid branch target {arg}")
            delta = boundaries[arg] - i
            if kind == "jmp":
                word = 0x14000000 | (delta & 0x3ffffff)
            else:
                word = 0x54000000 | ((delta & 0x7ffff) << 5) | (0 if kind == "jz" else 1)
        words.append(word)
    return b"".join(w.to_bytes(4,"little") for w in words)
