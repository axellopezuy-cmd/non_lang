"""ELF extraction tests with constructed binary ELF headers (no source compiler)."""
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from non_lang.elf import extract_entry_code, UnsupportedELF

def build_elf(code=b"\x48\x83\xc0\x05", machine=62, entry=0x401000,
              segment_vaddr=0x401000, ptype=1, flags=5, filesz=None):
    data = bytearray(0x100 + len(code))
    data[:16] = b"\x7fELF\x02\x01\x01" + bytes(9)
    struct.pack_into("<HHIQQQIHHHHHH", data, 16,
                     2, machine, 1, entry, 64, 0, 0, 64, 56, 1, 0, 0, 0)
    size = len(code) if filesz is None else filesz
    struct.pack_into("<IIQQQQQQ", data, 64, ptype, flags, 0x100,
                     segment_vaddr, segment_vaddr, size, size, 0x1000)
    data[0x100:] = code
    return bytes(data)

class ELFTests(unittest.TestCase):
    def test_extract(self):
        self.assertEqual(extract_entry_code(build_elf()), bytes.fromhex("4883c005"))
    def test_cli_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp)/"program.elf", Path(tmp)/"program.arm.bin"
            src.write_bytes(build_elf())
            p = subprocess.run([sys.executable, "-m", "non_lang", "--elf", str(src),
                                "--output", str(dst)], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(dst.read_bytes().hex(), "001400b1")
    def test_reject_malformed(self):
        cases = [
            b"", b"not an elf", build_elf()[:70],
            build_elf(machine=183), build_elf(entry=0x401001),
            build_elf(ptype=3), build_elf(flags=4),
            build_elf(filesz=5000)
        ]
        for value in cases:
            with self.subTest(size=len(value)), self.assertRaises(UnsupportedELF):
                extract_entry_code(value)

if __name__ == "__main__":
    unittest.main()
