import unittest
from non_lang.linux_exit import translate_linux_exit
from non_lang.translator import UnsupportedInstruction

def program(status=42, syscall=60):
    return bytes.fromhex("48 c7 c0") + syscall.to_bytes(4, "little", signed=True) + bytes.fromhex("48 c7 c7") + status.to_bytes(4, "little", signed=True) + bytes.fromhex("0f05")

class LinuxExitTests(unittest.TestCase):
    def test_exit_translation(self):
        self.assertEqual(translate_linux_exit(program(42)).hex(), "a80b80d2400580d2010000d4")
    def test_reject_unsupported_syscalls_and_values(self):
        for code in (program(42, 1), program(256), program(-1), program(42)[:-1], program(42) + b"\x90", b""):
            with self.subTest(code=code.hex()), self.assertRaises(UnsupportedInstruction):
                translate_linux_exit(code)

if __name__ == "__main__":
    unittest.main()
