import unittest
from non_lang.linux_program import translate_linux_program
from non_lang.translator import UnsupportedInstruction

def program(prefix="4831c04883c0054883f80575044883c0074889c7"):
    return bytes.fromhex(prefix+"48c7c03c0000000f05")

class MixedLinuxProgramTests(unittest.TestCase):
    def test_arithmetic_branch_and_exit(self):
        result=translate_linux_program(program())
        self.assertEqual(len(result), 10*4)
        self.assertEqual(result[-12:].hex(),"e00301aaa80b80d2010000d4")
    def test_reject_unsafe_programs(self):
        for code in (b"",bytes.fromhex("0f05"),bytes.fromhex("48c7c0010000000f05"),
                     bytes.fromhex("48c7c03c0000000f0590"),
                     bytes.fromhex("eb7f")+"".encode() if False else bytes.fromhex("eb7f48c7c03c0000000f05")):
            with self.subTest(code=code.hex()),self.assertRaises(UnsupportedInstruction):
                translate_linux_program(code)

if __name__=="__main__":
    unittest.main()
