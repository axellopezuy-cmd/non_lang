"""Execute external x86-64 ELF using RDI arithmetic and register transfers."""
import platform
from pathlib import Path
import subprocess
import sys
import tempfile

SOURCE = """.global _start
.text
_start:
    xor %rdi, %rdi
    add $15, %rdi
    sub $3, %rdi
    mov %rdi, %rax
    sub $2, %rax
    cmp $10, %rax
    jnz wrong
    mov %rax, %rdi
    jmp done
wrong:
    mov $99, %rdi
done:
    mov $60, %rax
    syscall
"""

def main():
    if platform.machine().lower() not in ("aarch64", "arm64"):
        raise RuntimeError("native ARM64 required")
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        src,obj,elf,arm=(p/name for name in ("registers.S","registers.o","registers.elf","registers.arm64.elf"))
        src.write_text(SOURCE)
        subprocess.run(["x86_64-linux-gnu-as","--64",str(src),"-o",str(obj)],check=True)
        subprocess.run(["x86_64-linux-gnu-ld","-nostdlib","-e","_start","-Ttext=0x401000",str(obj),"-o",str(elf)],check=True)
        subprocess.run([sys.executable,"-m","non_lang","--elf",str(elf),"--standalone","--linux-program","--output",str(arm)],check=True)
        result=subprocess.run([str(arm)],check=False)
        assert result.returncode == 10, f"expected exit 10, got {result.returncode}"
        print("PASS: external ELF with RDI/RAX transfers, SUB, ADD, CMP, branches and Linux exit -> native ARM64 exit 10")

if __name__=="__main__":
    main()
