import unittest
from non_lang import translate, UnsupportedInstruction

class TranslatorTests(unittest.TestCase):
    def test_add(self):
        self.assertEqual(translate(bytes.fromhex("4883c005")).hex(), "001400b1")
        self.assertEqual(translate(bytes.fromhex("4883c000")).hex(), "000000b1")
        self.assertEqual(translate(bytes.fromhex("4883c07f")).hex(), "00fc01b1")
    def test_cmp_and_xor_zero(self):
        self.assertEqual(translate(bytes.fromhex("4831c0")).hex(), "00001fea")
        self.assertEqual(translate(bytes.fromhex("4883f805")).hex(), "1f1400f1")
        self.assertEqual(translate(bytes.fromhex("4883f800")).hex(), "1f0000f1")
        self.assertEqual(translate(bytes.fromhex("4831c04883f8007404")).hex(),
                         "00001fea1f0000f140000054")
    def test_nop_and_sequences(self):
        self.assertEqual(translate(bytes.fromhex("90")).hex(), "1f2003d5")
        self.assertEqual(translate(bytes.fromhex("4883c0054883c007")).hex(), "001400b1001c00b1")
        self.assertEqual(translate(bytes.fromhex("904883c00190")).hex(), "1f2003d5000400b11f2003d5")
    def test_memory(self):
        self.assertEqual(translate(bytes.fromhex("488b07")).hex(), "200040f9")
        self.assertEqual(translate(bytes.fromhex("488907")).hex(), "200000f9")
        self.assertEqual(translate(bytes.fromhex("488b074883c005488907")).hex(), "200040f9001400b1200000f9")
    def test_forward_jmp(self):
        self.assertEqual(translate(bytes.fromhex("eb0490909090")).hex(),
                         "050000141f2003d51f2003d51f2003d51f2003d5")
    def test_backward_jmp(self):
        self.assertEqual(translate(bytes.fromhex("90ebfd")).hex(), "1f2003d5ffffff17")
    def test_jz_and_jnz(self):
        self.assertEqual(translate(bytes.fromhex("740490909090")).hex(),
                         "a00000541f2003d51f2003d51f2003d51f2003d5")
        self.assertEqual(translate(bytes.fromhex("750490909090")).hex(),
                         "a10000541f2003d51f2003d51f2003d51f2003d5")
    def test_branch_to_end(self):
        self.assertEqual(translate(bytes.fromhex("eb00")).hex(), "01000014")
    def test_invalid_branch_boundary(self):
        with self.assertRaises(UnsupportedInstruction):
            translate(bytes.fromhex("eb014883c005"))
    def test_invalid_branch_outside(self):
        with self.assertRaises(UnsupportedInstruction):
            translate(bytes.fromhex("eb7f"))
    def test_rejections(self):
        for code in ("4883c0ff", "4883f8ff", "4883f8", "4831", "cc", "4883c0", "488b", "4889", "4883c005cc", "", "eb", "74", "75"):
            with self.subTest(code=code), self.assertRaises(UnsupportedInstruction):
                translate(bytes.fromhex(code))

if __name__ == "__main__":
    unittest.main()
