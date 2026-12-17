"""Reducer invariants: legality, branch remapping, exact mismatch signature."""
import tempfile
import unittest
from pathlib import Path
from non_lang.ir import Instruction as I, encode, decode, CONST, BR, HALT
from scripts.ir_minimize import Observation, signature, remove_range, minimize, save_regression, load_regression

class ReducerTests(unittest.TestCase):
    def test_branch_remap_and_removed_target(self):
        p = [I(CONST, 0, imm=8), I(CONST, 1, imm=9), I(BR, imm=3), I(HALT)]
        q = remove_range(p, 1, 2)
        self.assertEqual(q[1].imm, 2)
        decode(encode(q))
        self.assertIsNone(remove_range(p, 3, 4))

    def test_preserve_signature_not_arbitrary_failure(self):
        p = encode([I(CONST, 0, imm=99), I(CONST, 1, imm=7), I(HALT)])
        seen = []
        def evaluate(code, budget):
            self.assertEqual(budget, 1000)
            ins = decode(code)
            seen.append(len(ins))
            ref = Observation(0, b"abc", b"")
            # Removing the first instruction changes mismatch category.
            native = Observation(0, b"axc" if ins[0].op == CONST and ins[0].dst == 0 else b"abc", b"")
            return ref, native
        reduced, baseline, attempts = minimize(p, evaluate)
        self.assertEqual(signature(*evaluate(reduced, 1000)), baseline)
        self.assertGreater(attempts, 0)
        self.assertEqual(decode(reduced)[0].dst, 0)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "regression.json"
            save_regression(path, seed=42, original=p, minimized=reduced,
                            baseline=baseline, max_steps=1000)
            record = load_regression(path)
            self.assertEqual(bytes.fromhex(record["original_hex"]), p)
            self.assertEqual(bytes.fromhex(record["minimized_hex"]), reduced)
            self.assertEqual(tuple(record["signature"]), baseline)

    def test_unexpected_candidate_exception_is_counted_and_rejected(self):
        program = encode([I(CONST, 0, imm=8), I(CONST, 1, imm=9), I(HALT)])
        calls = 0
        def evaluate(code, budget):
            nonlocal calls
            calls += 1
            if calls > 1:
                raise RuntimeError("synthetic backend crash")
            return Observation(0, b"a", b""), Observation(0, b"b", b"")
        report = {}
        reduced, baseline, attempts = minimize(program, evaluate, exception_report=report)
        self.assertEqual(reduced, program)
        self.assertGreater(report["rejected_by_exception"], 0)
        self.assertTrue(any("RuntimeError: synthetic backend crash" in cause
                            for cause in report["exception_causes"]))

    def test_requires_divergence(self):
        p = encode([I(HALT)])
        same = Observation(0, b"", b"")
        with self.assertRaisesRegex(ValueError, "does not diverge"):
            minimize(p, lambda code, budget: (same, same))

if __name__ == "__main__":
    unittest.main()
