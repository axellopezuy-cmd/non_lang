"""Seed -> generated IR -> isolated native fault -> minimization -> replay."""
import platform
import subprocess
import tempfile
import unittest
from pathlib import Path

from non_lang.ir import encode, run, Result
from non_lang.ir_x86_64 import assembly
from scripts.ir_x86_64_differential import generated, SEEDS, GENERATED_PER_SEED
from scripts.ir_minimize import Observation, minimize, signature, save_regression, load_regression
from tests.test_ir_minimize_native import reference

BUDGET = 1000

def generated_case(seed, index):
    return next(program for n, program in generated(seed) if n == f"seed-{seed}-case-{index}")

def injected_evaluator(workspace):
    src, exe = workspace / "injected.S", workspace / "injected.elf"
    def evaluate(code, budget):
        expected = reference(code, budget)
        asm = assembly(code, max_steps=budget)
        # Deliberate output-channel bug, restricted to this test's generated
        # assembly. Only HALT stdout writes are redirected to stderr.
        needle = '"mov edi, 1"'  # textual Python generator is not assembly
        marker = "mov edi, 1\nmov rsi, rbx"
        if marker not in asm:
            raise AssertionError("HALT output sequence not found")
        asm = asm.replace(marker, "mov edi, 2\nmov rsi, rbx")
        src.write_text(asm)
        subprocess.run(["gcc", "-nostdlib", "-static", "-no-pie", "-Wl,-e,_start",
                        "-o", str(exe), str(src)], check=True, capture_output=True)
        native = subprocess.run([str(exe)], capture_output=True, timeout=5)
        return expected, Observation(native.returncode, native.stdout, native.stderr)
    return evaluate

@unittest.skipUnless(platform.machine().lower() in ("x86_64", "amd64"), "native x86-64 only")
class GeneratedFaultTest(unittest.TestCase):
    def test_seed_generator_divergence_reduction_and_replay(self):
        # Select deterministically from the same 200 generated cases used by CI.
        selected = next((seed, index, encode(program))
                        for seed in SEEDS
                        for index, (_, program) in enumerate(generated(seed, GENERATED_PER_SEED))
                        if isinstance(run(encode(program), max_steps=BUDGET, diagnostic=True), Result)
                        and len(program) >= 3)
        seed, index, original = selected
        self.assertEqual(encode(generated_case(seed, index)), original)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            evaluate = injected_evaluator(root)
            baseline = signature(*evaluate(original, BUDGET))
            self.assertIsNotNone(baseline)
            reduced, pinned, attempts = minimize(original, evaluate, BUDGET)
            self.assertLess(len(reduced), len(original))
            self.assertGreater(attempts, 0)
            self.assertEqual(signature(*evaluate(reduced, BUDGET)), pinned)
            record_path = root / "generated-regression.json"
            save_regression(record_path, seed=seed, original=original, minimized=reduced,
                            baseline=pinned, max_steps=BUDGET)
            record = load_regression(record_path)
            # Recreate original from seed + generated case index, not merely hex.
            self.assertEqual(encode(generated_case(record["seed"], index)),
                             bytes.fromhex(record["original_hex"]))
            self.assertEqual(signature(*evaluate(bytes.fromhex(record["minimized_hex"]),
                                                 record["max_steps"])),
                             tuple(record["signature"]))

if __name__ == "__main__":
    unittest.main()
