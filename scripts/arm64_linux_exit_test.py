"""Compile a real x86 Linux exit syscall ELF and run its translation natively."""
import platform
from pathlib import Path
import subprocess
import sys
import tempfile

def main():
    if platform.machine().lower() not in ("aarch64", "arm64"):
        raise RuntimeError("native ARM64 host required")
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        src, obj, elf, arm = (p / name for name in ("exit_x86.S", "exit_x86.o", "exit_x86.elf", "exit_arm64.elf"))
        for status in (0, 42, 127, 255):
            src.write_text(f""".global _start
.text
_start:
    mov $60, %rax
    mov ${status}, %rdi
    syscall
""")
            subprocess.run(["x86_64-linux-gnu-as", "--64", str(src), "-o", str(obj)], check=True)
            subprocess.run(["x86_64-linux-gnu-ld", "-nostdlib", "-e", "_start",
                            "-Ttext=0x401000", str(obj), "-o", str(elf)], check=True)
            subprocess.run([sys.executable, "-m", "non_lang", "--elf", str(elf),
                            "--standalone", "--linux-exit", "--output", str(arm)], check=True)
            result = subprocess.run([str(arm)], check=False)
            assert result.returncode == status, (status, result.returncode)
        print("PASS: four genuine x86 Linux exit syscall programs translated and executed on ARM64")

if __name__ == "__main__":
    main()
