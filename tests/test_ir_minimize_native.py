"""End-to-end reducer test with a deliberate bug in generated assembly only.

The production backend is never changed. The injected bug replaces x86-64 SUB
with ADD for a targeted instruction; the reference interpreter stays correct.
"""
import platform
import subprocess
import tempfile
import unittest
from pathlib import Path

from non_lang.ir import Instruction as I, encode, run, CONST, SUB, HALT
from non_lang.ir_x86_64 import assembly
from scripts.ir_minimize import Observation, minimize, save_regression, load_regression, signature

SEED = 42
BUDGET = 1000

def reference(code, budget):
    outcome = run(code, max_steps=budget, diagnostic=True)
    if hasattr(outcome, "kind"):
        prefix = b"NLIRDG01"
        payload = (prefix + b"".join(x.to_bytes(8, "little") for x in outcome.registers)
                   + outcome.memory + outcome.steps.to_bytes(8, "little"))
        return Observation(201 if outcome.kind == "budget_exhausted" else 200, b"", payload)
    return Observation(0, b"".join(x.to_bytes(8, "little") for x in outcome.registers)
                       + outcome.memory, b"")

def evaluator(workspace):
    source = workspace / "candidate.S"
    exe = workspace / "candidate.elf"
    def evaluate(code, budget):
        expected = reference(code, budget)
        asm = assembly(code, max_steps=budget)
        # Fault injection is scoped to the first SUB emission, not the backend source.
        marker = "sub rax, "
        if marker in asm:
            asm = asm.replace(marker, "add rax, ", 1)
        source.write_text(asm)
        subprocess.run(["gcc", "-nostdlib", "-static", "-no-pie", "-Wl,-e,_start",
                        "-o", str(exe), str(source)], check=True, capture_output=True)
        result = subprocess.run([str(exe)], capture_output=True, timeout=5)
        return expected, Observation(result.returncode, result.stdout, result.stderr)
    return evaluate

@unittest.skipUnless(platform.machine().lower() in ("x86_64", "amd64"),
                     "requires native x86-64")
class NativeFaultInjectionTest(unittest.TestCase):
    def test_reproduce_reduce_and_replay(self):
        # Deterministic seed is retained even though this directed specimen is
        # intentionally constructed to exercise SUB overflow.
        program = encode([I(CONST, 5, imm=123), I(CONST, 0, imm=0),
                          I(CONST, 1, imm=1), I(SUB, 2, 0, 1),
                          I(CONST, 6, imm=17), I(HALT, a=2)])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            evaluate = evaluator(root)
            baseline = signature(*evaluate(program, BUDGET))
            self.assertIsNotNone(baseline, "injected bug must produce a mismatch")
            minimized, pinned, attempts = minimize(program, evaluate, BUDGET)
            self.assertEqual(pinned, baseline)
            self.assertLess(len(minimized), len(program), "reducer must remove instructions")
            self.assertGreater(attempts, 0)
            self.assertEqual(signature(*evaluate(minimized, BUDGET)), baseline)
            record_path = root / "regression.json"
            save_regression(record_path, seed=SEED, original=program,
                            minimized=minimized, baseline=pinned, max_steps=BUDGET)
            saved = load_regression(record_path)
            self.assertEqual(signature(*evaluate(bytes.fromhex(saved["minimized_hex"]),
                                                 saved["max_steps"])), tuple(saved["signature"]))

if __name__ == "__main__":
    unittest.main()
