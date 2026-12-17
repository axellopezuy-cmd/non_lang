import unittest
from non_lang import translate, UnsupportedInstruction

class TranslatorTests(unittest.TestCase):
    def test_add_rax_five_uses_adds(self):
        self.assertEqual(translate(bytes.fromhex("48 83 c0 05")).hex(), "001400b1")

    def test_add_rax_zero(self):
        self.assertEqual(translate(bytes.fromhex("48 83 c0 00")).hex(), "000000b1")

    def test_add_rax_127(self):
        self.assertEqual(translate(bytes.fromhex("48 83 c0 7f")).hex(), "00fc01b1")

    def test_negative_imm_rejected(self):
        with self.assertRaises(UnsupportedInstruction):
            translate(bytes.fromhex("48 83 c0 ff"))

    def test_unknown_instruction_rejected(self):
        with self.assertRaises(UnsupportedInstruction):
            translate(bytes.fromhex("90"))

    def test_extra_bytes_rejected(self):
        with self.assertRaises(UnsupportedInstruction):
            translate(bytes.fromhex("48 83 c0 05 90"))

if __name__ == "__main__":
    unittest.main()
