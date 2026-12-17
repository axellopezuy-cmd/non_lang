"""Build standalone ARM64 ELF from raw x86 bytes, execute without C harness."""
from pathlib import Path
import subprocess
import sys
import tempfile

def main():
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        src, dst = p/"program.x86.bin", p/"program.arm64.elf"
        # ADD RAX,5; exit(42) when initial RAX=37
        src.write_bytes(bytes.fromhex("48 83 c0 05"))
        subprocess.run([sys.executable, "-m", "non_lang", "--input", str(src),
                        "--standalone", "--initial-rax", "37", "--output", str(dst)], check=True)
        data = dst.read_bytes()
        assert data[:4] == b"\x7fELF" and data[4] == 2
        assert int.from_bytes(data[18:20], "little") == 183  # EM_AARCH64
        result = subprocess.run(["qemu-aarch64", str(dst)], check=False)
        assert result.returncode == 42, f"expected exit 42, got {result.returncode}"
        # Conditional branch, zero skips ADD 5 then adds 7 -> exit(7).
        src.write_bytes(bytes.fromhex("48 83 c0 00 74 04 48 83 c0 05 48 83 c0 07"))
        subprocess.run([sys.executable, "-m", "non_lang", "--input", str(src),
                        "--standalone", "--initial-rax", "0", "--output", str(dst)], check=True)
        result = subprocess.run(["qemu-aarch64", str(dst)], check=False)
        assert result.returncode == 7, f"expected exit 7, got {result.returncode}"
        print("PASS: standalone ARM64 ELF with _start and Linux exit syscall")

if __name__ == "__main__":
    main()
