"""Build a standalone Linux AArch64 ELF from restricted x86 machine bytes.

The generated executable has its own _start and Linux exit syscall.
The initial x86 RAX is supplied explicitly (0..65535). This is a
controlled experiment, not a general x86 ELF loader or ABI translator.
"""
from pathlib import Path
import subprocess
import tempfile
from .translator import translate

def build_standalone(code: bytes, output: Path, initial_rax: int = 0) -> None:
    if not 0 <= initial_rax <= 65535:
        raise ValueError("initial_rax must fit 16 bits")
    target = translate(code)
    words = [int.from_bytes(target[i:i+4], "little") for i in range(0, len(target), 4)]
    # _start sets X0; translated code falls through to the Linux exit syscall.
    # X8 is reserved for the syscall number; supported translations do not modify it.
    assembly = ".text\n.global _start\n.type _start, %function\n_start:\n"
    assembly += f"movz x0, #{initial_rax}\n"
    assembly += "".join(f".inst 0x{word:08x}\n" for word in words)
    assembly += "mov x8, #93\nsvc #0\n"
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "program.S"
        source.write_text(assembly)
        subprocess.run(["aarch64-linux-gnu-gcc", "-nostdlib", "-static",
                        "-Wl,-e,_start", "-o", str(output.resolve()), str(source)],
                       check=True)
