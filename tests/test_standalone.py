import unittest
from unittest.mock import patch
from pathlib import Path
from non_lang.standalone import build_standalone

class StandaloneTests(unittest.TestCase):
    def test_reject_invalid_initial_rax(self):
        for value in (-1, 65536):
            with self.subTest(value=value), self.assertRaises(ValueError):
                build_standalone(bytes.fromhex("4883c005"), Path("unused"), value)
    def test_reject_unknown_x86_before_compiler(self):
        with self.assertRaises(ValueError):
            build_standalone(b"\xcc", Path("unused"))
    def test_assembly_has_entry_and_exit(self):
        # Mock the compiler lookup too: this test checks generated assembly,
        # not toolchain availability on the CI host.
        with patch("non_lang.standalone.shutil.which", return_value="/mock/aarch64-linux-gnu-gcc"):
            with patch("non_lang.standalone.subprocess.run") as run:
                with patch("non_lang.standalone.Path.write_text") as write:
                    build_standalone(bytes.fromhex("4883c005"), Path("output"), 37)
                    assembly = write.call_args.args[0]
                    self.assertIn("_start:", assembly)
                    self.assertIn("movz x0, #37", assembly)
                    self.assertIn(".inst 0xb1001400", assembly)
                    self.assertIn("mov x8, #93", assembly)
                    self.assertIn("svc #0", assembly)
                    run.assert_called_once()

if __name__ == "__main__":
    unittest.main()
