import unittest
from non_lang import translate, UnsupportedInstruction

class TranslatorTests(unittest.TestCase):
    def test_add_rax_five_uses_adds(self):
        self.assertEqual(translate(bytes.fromhex("48 83 c0 05")).hex(), "001400b1")
    def test_add_rax_zero(self):
        self.assertEqual(translate(bytes.fromhex("48 83 c0 00")).hex(), "000000b1")
    def test_add_rax_127(self):
        self.assertEqual(translate(bytes.fromhex("48 83 c0 7f")).hex(), "00fc01b1")
    def test_nop(self):
        self.assertEqual(translate(bytes.fromhex("90")).hex(), "1f2003d5")
    def test_multiple_adds(self):
        self.assertEqual(translate(bytes.fromhex("4883c0054883c007")).hex(), "001400b1001c00b1")
    def test_mixed_stream(self):
        self.assertEqual(translate(bytes.fromhex("904883c00190")).hex(), "1f2003d5000400b11f2003d5")
    def test_load(self):
        self.assertEqual(translate(bytes.fromhex("488b07")).hex(), "200040f9")
    def test_store(self):
        self.assertEqual(translate(bytes.fromhex("488907")).hex(), "200000f9")
    def test_memory_roundtrip_sequence(self):
        self.assertEqual(translate(bytes.fromhex("488b074883c005488907")).hex(),
                         "200040f9001400b1200000f9")
    def test_negative_imm_rejected(self):
        with self.assertRaises(UnsupportedInstruction):
            translate(bytes.fromhex("48 83 c0 ff"))
    def test_unknown_instruction_rejected(self):
        with self.assertRaises(UnsupportedInstruction):
            translate(bytes.fromhex("cc"))
    def test_truncated_instruction_rejected(self):
        with self.assertRaises(UnsupportedInstruction):
            translate(bytes.fromhex("48 83 c0"))
    def test_truncated_memory_rejected(self):
        for code in ("48 8b", "48 89"):
            with self.subTest(code=code), self.assertRaises(UnsupportedInstruction):
                translate(bytes.fromhex(code))
    def test_unknown_tail_rejected(self):
        with self.assertRaises(UnsupportedInstruction):
            translate(bytes.fromhex("48 83 c0 05 cc"))
    def test_empty_rejected(self):
        with self.assertRaises(UnsupportedInstruction):
            translate(b"")

if __name__ == "__main__":
    unittest.main()
