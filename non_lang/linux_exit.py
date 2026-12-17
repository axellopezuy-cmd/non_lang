"""Strict Linux x86-64 exit(2) syscall translation to native AArch64.

Recognizes exactly MOV RAX,60; MOV RDI,status; SYSCALL, encoded with
REX.W C7 /0 imm32. The source is a complete, genuine Linux x86-64
exit program; no general syscall or ABI emulation is implied.
"""
from .translator import UnsupportedInstruction

def translate_linux_exit(code: bytes) -> bytes:
    if len(code) != 16 or code[:3] != bytes.fromhex("48 c7 c0") or code[7:10] != bytes.fromhex("48 c7 c7") or code[14:] != bytes.fromhex("0f 05"):
        raise UnsupportedInstruction("requires MOV RAX,60; MOV RDI,status; SYSCALL")
    syscall_number = int.from_bytes(code[3:7], "little", signed=True)
    status = int.from_bytes(code[10:14], "little", signed=True)
    if syscall_number != 60:
        raise UnsupportedInstruction("only Linux x86-64 exit syscall 60 supported")
    if not 0 <= status <= 255:
        raise UnsupportedInstruction("exit status must be in 0..255")
    # Linux AArch64: x8=93 (exit), x0=status, svc #0.
    words = (0xD2800008 | (93 << 5),
             0xD2800000 | (status << 5),
             0xD4000001)
    return b"".join(w.to_bytes(4, "little") for w in words)
