import unittest
from non_lang.ir import (Instruction as I, encode, decode, run, IRValidationError,
                         IRTrap, CONST, MOV, ADD, SUB, EQ, LT_U, BR, BR_IF, HALT,
                         LOAD64, STORE64, MASK)

class IRTests(unittest.TestCase):
    def test_arithmetic_and_explicit_comparison(self):
        program = [I(CONST,0,imm=15),I(CONST,1,imm=3),I(SUB,2,0,1),
                   I(CONST,3,imm=2),I(SUB,4,2,3),I(CONST,5,imm=10),
                   I(EQ,6,4,5),I(BR_IF,a=6,imm=9),I(CONST,4,imm=99),
                   I(HALT,a=4)]
        code=encode(program)
        self.assertEqual(decode(code),program)
        result=run(code)
        self.assertEqual(result.exit_code,10)
        self.assertEqual(result.registers[6],1)
    def test_wrap_and_unsigned_comparison(self):
        p=[I(CONST,0,imm=0),I(CONST,1,imm=1),I(SUB,2,0,1),
           I(LT_U,3,2,1),I(HALT,a=3)]
        result=run(encode(p))
        self.assertEqual(result.registers[2],MASK)
        self.assertEqual(result.exit_code,0)
    def test_memory_unaligned_little_endian(self):
        p=[I(CONST,0,imm=3),I(CONST,1,imm=0x01020304),
           I(STORE64,a=0,b=1),I(LOAD64,dst=2,a=0),I(HALT,a=2)]
        result=run(encode(p))
        self.assertEqual(result.memory[3:11],bytes.fromhex("0403020100000000"))
        self.assertEqual(result.registers[2],0x01020304)
    def test_out_of_bounds_traps_without_partial_write(self):
        p=[I(CONST,0,imm=250),I(CONST,1,imm=123),I(STORE64,a=0,b=1),I(HALT,a=1)]
        with self.assertRaisesRegex(IRTrap,"out-of-bounds"):
            run(encode(p))
    def test_invalid_and_infinite_loop(self):
        for code in (b"",b"\\x01",encode([I(255)]),
                     encode([I(CONST,dst=8)]),encode([I(BR,imm=5)])):
            with self.subTest(code=code),self.assertRaises(IRValidationError):
                decode(code)
        with self.assertRaisesRegex(IRTrap,"budget"):
            run(encode([I(BR,imm=0)]),max_steps=10)
    def test_halt_and_fallthrough(self):
        with self.assertRaisesRegex(IRTrap,"fell off"):
            run(encode([I(CONST,0,imm=1)]))
        self.assertEqual(run(encode([I(HALT,a=0)])).exit_code,0)

if __name__=="__main__":
    unittest.main()
