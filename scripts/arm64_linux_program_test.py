"""Compile x86-64 ELF with arithmetic, branching and real Linux exit."""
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
    jnz wrong
    add $7, %rax
    jmp done
wrong:
    add $99, %rax
done:
    mov %rax, %rdi
    mov $60, %rax
    syscall
"""

def main():
    if platform.machine().lower() not in ("aarch64", "arm64"):
        raise RuntimeError("native ARM64 required")
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        src,obj,elf,arm = (p/name for name in ("mixed.S","mixed.o","mixed.elf","mixed.arm64.elf"))
        src.write_text(SOURCE)
        subprocess.run(["x86_64-linux-gnu-as","--64",str(src),"-o",str(obj)],check=True)
        subprocess.run(["x86_64-linux-gnu-ld","-nostdlib","-e","_start","-Ttext=0x401000",str(obj),"-o",str(elf)],check=True)
        subprocess.run([sys.executable,"-m","non_lang","--elf",str(elf),"--standalone","--linux-program","--output",str(arm)],check=True)
        result=subprocess.run([str(arm)],check=False)
        assert result.returncode == 12, f"expected 12, got {result.returncode}"
        print("PASS: mixed x86 ELF arithmetic/branches/syscall translated, native ARM64 exit 12")

if __name__ == "__main__":
    main()
