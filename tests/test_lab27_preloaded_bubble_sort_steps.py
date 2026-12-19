"""Lab 27: measured interpreter steps with 64-byte external initial memory."""
import json
import unittest

from non_lang.ir import run
from scripts.ir_lab26_nested_bubble_sort import (
    B, initialization_steps, make_program, predicted_steps,
)


class Lab27PreloadedBubbleSortSteps(unittest.TestCase):
    def test_fixed_inputs_without_embedded_initialization(self):
        base = [(1 << 64) - k for k in range(2, 10)]
        cases = (
            ("descending", base),
            ("ascending", list(reversed(base))),
            ("mixed", [base[i] for i in (3, 0, 5, 2, 7, 1, 6, 4)]),
        )
        for name, values in cases:
            with self.subTest(case=name):
                program, _ = make_program(values, initialize=False)
                initial_memory = b"".join(value.to_bytes(8, "little") for value in values)
                self.assertEqual(len(initial_memory), 64)
                result = run(program, max_steps=B, initial_memory=initial_memory)
                actual = [int.from_bytes(result.memory[i:i + 8], "little")
                          for i in range(0, 64, 8)]
                inversions = sum(values[i] > values[j]
                                 for i in range(8) for j in range(i + 1, 8))
                expected_steps = predicted_steps(values) - (initialization_steps(values) - 3)
                self.assertEqual(actual, sorted(values))
                self.assertEqual(result.registers[6], inversions)
                self.assertEqual(result.steps, expected_steps)
                print(json.dumps({
                    "event": "lab27_preloaded_bubble_sort",
                    "case": name,
                    "initial_memory_bytes": len(initial_memory),
                    "embedded_initialization": False,
                    "measured_interpreter_steps": result.steps,
                    "expected_steps": expected_steps,
                    "swaps": inversions,
                }, sort_keys=True), flush=True)


if __name__ == "__main__":
    unittest.main()
