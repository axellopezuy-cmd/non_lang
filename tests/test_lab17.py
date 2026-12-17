import unittest
from non_lang.linux_program import translate_linux_program
from non_lang.translator import UnsupportedInstruction

EXIT = bytes.fromhex("48c7c03c0000000f05")

class Lab17Tests(unittest.TestCase):
    def test_new_register_and_arithmetic_encodings(self):
        code = bytes.fromhex("4831ff4883c70f4883ef034889f8" "4883e8024889c7") + EXIT
        result = translate_linux_program(code)
        self.assertEqual(result[:24].hex(),
            "21001fea213c00b1210c00f1e00301aa000800f1e10300aa")
        self.assertEqual(result[-12:].hex(), "e00301aaa80b80d2010000d4")
    def test_reject_negative_and_truncated(self):
        for prefix in ("4883e8ff", "4883ef", "4883c7ff"):
            with self.subTest(prefix=prefix), self.assertRaises(UnsupportedInstruction):
                translate_linux_program(bytes.fromhex(prefix) + EXIT)

if __name__ == "__main__":
    unittest.main()
