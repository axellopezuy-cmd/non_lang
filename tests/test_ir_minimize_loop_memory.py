"""Native fault injection: memory corruption during a backward-branch loop.

Only the generated assembly in this test is mutated. The production backend
and reference interpreter remain unchanged.
"""
import platform
import subprocess
import tempfile
import unittest
from pathlib import Path

from non_lang.ir import Instruction as I, encode, decode, run, CONST, STORE64, SUB, BR_IF, HALT
from non_lang.ir_x86_64 import assembly
from scripts.ir_minimize import Observation, minimize, signature, save_regression, load_regression
from tests.test_ir_minimize_native import reference

BUDGET = 1000
SEED = 42

def specimen():
    return encode([
        I(CONST, dst=7, imm=123),  # irrelevant instruction to eliminate
        I(CONST, dst=0, imm=3),    # loop count
        I(CONST, dst=1, imm=1),    # decrement
        I(CONST, dst=2, imm=0),    # memory address
        I(CONST, dst=3, imm=9),    # correct stored value
        I(STORE64, a=2, b=3),
        I(SUB, dst=0, a=0, b=1),
        I(BR_IF, a=0, imm=5),
        I(HALT),
    ])

def loop_evaluator(root):
    source, exe = root / "loop.S", root / "loop.elf"
    def evaluate(code, budget):
        expected = reference(code, budget)
        instructions = decode(code)
        edges = []
        run(code, max_steps=budget, diagnostic=True,
            on_backward_branch=lambda pc, target: edges.append((pc, target)))
        # Inject only if the candidate really executes a loop repeatedly.
        if len(edges) < 2:
            return expected, expected
        asm = assembly(code, max_steps=budget)
        marker = "mov QWORD PTR [rbx + rdi + 64], r11"
        if marker not in asm:
            return expected, expected
        # r8 is the loop counter (3, 2, 1). Corrupt only on iteration 3.
        # Earlier stores remain correct, so the loop must execute repeatedly.
        fault = r"""cmp r8, 1
jne Lfault_normal
mov QWORD PTR [rbx + rdi + 64], r9
jmp Lfault_done
Lfault_normal:
""" + marker + "\nLfault_done:"
        asm = asm.replace(marker, fault, 1)
        source.write_text(asm)
        subprocess.run(["gcc", "-nostdlib", "-static", "-no-pie", "-Wl,-e,_start",
                        "-o", str(exe), str(source)], check=True, capture_output=True)
        result = subprocess.run([str(exe)], capture_output=True, timeout=5)
        return expected, Observation(result.returncode, result.stdout, result.stderr)
    return evaluate

@unittest.skipUnless(platform.machine().lower() in ("x86_64", "amd64"), "native x86-64 only")
class LoopMemoryFaultTest(unittest.TestCase):
    def test_loop_memory_divergence_minimizes_and_replays_without_exceptions(self):
        original = specimen()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            evaluate = loop_evaluator(root)
            baseline = signature(*evaluate(original, BUDGET))
            self.assertIsNotNone(baseline)
            self.assertEqual(baseline[0:2], (0, 0), "must be state corruption, not a trap")
            self.assertIsNotNone(baseline[2], "must differ in normal state stdout")
            report = {}
            reduced, pinned, attempts = minimize(original, evaluate, BUDGET,
                                                 exception_report=report)
            self.assertLess(len(decode(reduced)), len(decode(original)))
            self.assertEqual(signature(*evaluate(reduced, BUDGET)), baseline)
            original_back_edges = []
            original_outcome = run(original, max_steps=BUDGET, diagnostic=True,
                on_backward_branch=lambda pc, target: original_back_edges.append((pc, target)))
            reduced_outcome = run(reduced, max_steps=BUDGET, diagnostic=True)
            self.assertFalse(hasattr(original_outcome, "kind"), "original must halt")
            self.assertFalse(hasattr(reduced_outcome, "kind"), "reduced must halt")
            original_iterations = len(original_back_edges) + 1
            original_constants = [(i.dst, i.imm) for i in decode(original) if i.op == CONST]
            reduced_constants = [(i.dst, i.imm) for i in decode(reduced) if i.op == CONST]
            reduced_back_edges = []
            run(reduced, max_steps=BUDGET, diagnostic=True,
                on_backward_branch=lambda pc, target: reduced_back_edges.append((pc, target)))
            reduced_iterations = len(reduced_back_edges) + 1
            print(f"original_loop_iterations={original_iterations}; "\n                  f"original_constants={original_constants}; "\n                  f"reduced_constants={reduced_constants}; "\n                  f"reduced_loop_iterations={reduced_iterations}; "
                  f"backward_branches={len(reduced_back_edges)}; "
                  f"rejected_by_exception={report['rejected_by_exception']}")
            self.assertGreaterEqual(reduced_iterations, 3,
                                    "reduced case must execute at least three loop iterations")
            self.assertLess(reduced_iterations, 10, "loop bound was not minimized")
            self.assertEqual(report["rejected_by_exception"], 0, report)
            self.assertGreater(attempts, 0)
            path = root / "loop-memory-regression.json"
            save_regression(path, seed=SEED, original=original, minimized=reduced,
                            baseline=pinned, max_steps=BUDGET)
            saved = load_regression(path)
            self.assertEqual(signature(*evaluate(bytes.fromhex(saved["minimized_hex"]),
                                                 saved["max_steps"])),
                             tuple(saved["signature"]))

if __name__ == "__main__":
    unittest.main()
