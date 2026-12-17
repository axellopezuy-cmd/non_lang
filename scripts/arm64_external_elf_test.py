"""Compile x86-64 ELF externally, translate its real .text, run on native ARM64."""
import platform
from pathlib import Path
import subprocess
import sys
import tempfile

SOURCE = """.global _start
.text
_start:
    xor %rax, %rax
    add $5, %rax
    cmp $5, %rax
    jnz bad
    add $7, %rax
    jmp done
bad:
    add $9, %rax
done:
    nop
"""

def main():
    if platform.machine().lower() not in ("aarch64", "arm64"):
        raise RuntimeError("native ARM64 host required")
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        src = base / "external_x86.S"
        obj = base / "external_x86.o"
        elf = base / "external_x86.elf"
        arm = base / "translated.arm64.elf"
        src.write_text(SOURCE)
        subprocess.run(["x86_64-linux-gnu-as", "--64", str(src), "-o", str(obj)], check=True)
        subprocess.run(["x86_64-linux-gnu-ld", "-nostdlib", "-e", "_start",
                        "-Ttext=0x401000", str(obj), "-o", str(elf)], check=True)
        assert elf.read_bytes()[:4] == b"\x7fELF"
        subprocess.run([sys.executable, "-m", "non_lang", "--elf", str(elf),
                        "--standalone", "--output", str(arm)], check=True)
        assert int.from_bytes(arm.read_bytes()[18:20], "little") == 183
        result = subprocess.run([str(arm)], check=False)
        assert result.returncode == 12, f"expected native exit(12), got {result.returncode}"
        print("PASS: external x86-64 GNU assembler/linker ELF translated to native ARM64, exit=12")

if __name__ == "__main__":
    main()
