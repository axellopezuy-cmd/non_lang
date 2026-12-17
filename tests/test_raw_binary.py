"""Test translation of raw binary files, with no source language input."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

class RawBinaryTests(unittest.TestCase):
    def test_file_to_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)/"program.x86.bin"
            target = Path(tmp)/"program.arm64.bin"
            source.write_bytes(bytes.fromhex("4883c00074044883c0054883c007"))
            proc = subprocess.run([sys.executable, "-m", "non_lang", "--input", str(source),
                                   "--output", str(target)], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(target.read_bytes().hex(), "000000b140000054001400b1001c00b1")
    def test_reject_unknown_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)/"bad.bin"
            target = Path(tmp)/"output.bin"
            source.write_bytes(b"\xcc")
            proc = subprocess.run([sys.executable, "-m", "non_lang", "--input", str(source),
                                   "--output", str(target)], capture_output=True, text=True)
            self.assertNotEqual(proc.returncode, 0)
            self.assertFalse(target.exists())

if __name__ == "__main__":
    unittest.main()
