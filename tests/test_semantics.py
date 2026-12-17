"""Compare supported x86 ADD with AArch64 ADDS for 64-bit edge cases."""
import random
import unittest

from non_lang import translate
from non_lang.x86_reference import MASK64, add_rax_imm8, aarch64_adds_model

class SemanticsTests(unittest.TestCase):
    def test_all_supported_immediates_at_boundaries(self):
        values = [0, 1, 0xF, 0x10, 0x7F, 0xFF, 0xFFFF,
                  (1 << 63) - 2, (1 << 63) - 1, 1 << 63,
                  MASK64 - 127, MASK64 - 1, MASK64]
        for imm in range(128):
            for rax in values:
                with self.subTest(imm=imm, rax=rax):
                    x86 = add_rax_imm8(rax, imm)
                    arm = aarch64_adds_model(rax, imm)
                    self.assertEqual(x86["rax"], arm["x0"])
                    for x86_flag, arm_flag in (("SF", "N"), ("ZF", "Z"),
                                               ("CF", "C"), ("OF", "V")):
                        self.assertEqual(x86[x86_flag], arm[arm_flag])
                    self.assertEqual(int.from_bytes(translate(bytes.fromhex("4883c0") + bytes([imm])), "little"),
                                     0xB1000000 | (imm << 10))

    def test_randomized_semantics(self):
        rng = random.Random(20261217)
        for _ in range(10000):
            rax, imm = rng.getrandbits(64), rng.randrange(128)
            x86 = add_rax_imm8(rax, imm)
            arm = aarch64_adds_model(rax, imm)
            self.assertEqual((x86["rax"], x86["SF"], x86["ZF"], x86["CF"], x86["OF"]),
                             (arm["x0"], arm["N"], arm["Z"], arm["C"], arm["V"]))

    def test_parity_and_auxiliary_carry(self):
        x86 = add_rax_imm8(0x0F, 1)
        self.assertEqual(x86["rax"], 0x10)
        self.assertTrue(x86["AF"])
        self.assertFalse(x86["PF"])  # 0x10 contains one set bit

    def test_signed_immediate_reference(self):
        x86 = add_rax_imm8(0, -1)
        self.assertEqual(x86["rax"], MASK64)
        self.assertFalse(x86["CF"])

if __name__ == "__main__":
    unittest.main()
