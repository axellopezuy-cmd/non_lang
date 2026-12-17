"""Build and run translated standalone ARM64 ELF on a native ARM64 Linux host."""
import platform
from pathlib import Path
import subprocess
import sys
import tempfile

def main():
    machine = platform.machine().lower()
    if machine not in ("aarch64", "arm64"):
        raise RuntimeError(f"native ARM64 required, found {machine}")
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        source = p / "program.x86.bin"
        target = p / "program.arm64.elf"
        cases = [
            ("48 83 c0 05", 37, 42),
            ("48 83 c0 00 74 04 48 83 c0 05 48 83 c0 07", 0, 7),
            ("48 83 c0 00 74 04 48 83 c0 05 48 83 c0 07", 1, 13),
            # XOR RAX,RAX; ADD RAX,5; CMP RAX,5; JZ skips ADD 9; ADD 7.
            ("48 31 c0 48 83 c0 05 48 83 f8 05 74 04 48 83 c0 09 48 83 c0 07", 123, 12),
            # CMP mismatch: JNZ skips ADD 9; ADD 7.
            ("48 83 f8 05 75 04 48 83 c0 09 48 83 c0 07", 3, 10),
            # CMP match: JNZ not taken; ADD 9; ADD 7.
            ("48 83 f8 05 75 04 48 83 c0 09 48 83 c0 07", 5, 21),
        ]
        for hex_code, initial, expected in cases:
            source.write_bytes(bytes.fromhex(hex_code))
            subprocess.run([sys.executable, "-m", "non_lang", "--input", str(source),
                            "--standalone", "--initial-rax", str(initial),
                            "--output", str(target)], check=True)
            header = target.read_bytes()[:20]
            assert header[:4] == b"\x7fELF" and int.from_bytes(header[18:20], "little") == 183
            result = subprocess.run([str(target)], check=False)
            assert result.returncode == expected, (
                f"native ARM64 exit status {result.returncode}, expected {expected}")
        print(f"PASS: {len(cases)} standalone ARM64 executables ran natively without QEMU")

if __name__ == "__main__":
    main()
