"""Lab 27: one immutable bytecode/executable across the full seeded corpus."""
import hashlib
import json
import platform
import subprocess
import tempfile
import unittest
from pathlib import Path

from non_lang.ir import run
from non_lang import ir_x86_64
from scripts.ir_differential_protocol import expected_native_bytes
from scripts.ir_lab26_nested_bubble_sort import corpus, make_program, SEEDS, N


@unittest.skipUnless(platform.machine().lower() in ("x86_64", "amd64"),
                     "requires native x86-64")
class Lab27X86SameExecutableCorpus(unittest.TestCase):
    def test_two_seeds_40_each_same_bytecode_and_executable(self):
        cases = [(seed, index, values) for seed in SEEDS
                 for index, values in enumerate(corpus(seed))]
        self.assertEqual(len(cases), 2 * N)
        mask = (1 << 64) - 1
        large_descending = [mask - i for i in range(8)]
        fixed = (
            ("all_equal", [7] * 8),
            ("ascending", list(range(8))),
            ("descending", list(range(7, -1, -1))),
            ("duplicates", [7, 7, 5, 5, 3, 3, 1, 1]),
            ("extremes", [mask, 0, 1, mask, 9, 2, 3, 4]),
            ("large_distinct_descending", large_descending),
            ("max_u64_first", [mask, 1, 2, 3, 4, 5, 6, 7]),
            ("max_u64_last", [1, 2, 3, 4, 5, 6, 7, mask]),
        )
        self.assertEqual(len(fixed), 8)
        cases += [("fixed:" + name, index, values)
                  for index, (name, values) in enumerate(fixed)]
        self.assertEqual(len(cases), 88)
        print(json.dumps(dict(event="lab27_fixed_cases",
                              names=[name for name, _ in fixed],
                              large_descending=large_descending,
                              includes_max_u64=True,
                              count=len(fixed))), flush=True)
        reference_bytecode, _ = make_program(cases[0][2], initialize=False)
        digest = hashlib.sha256(reference_bytecode).hexdigest()
        print(json.dumps(dict(event="lab27_bytecode_identity", architecture="x86_64",
                              sha256=digest, bytecode_bytes=len(reference_bytecode),
                              seeds=list(SEEDS), seeded_cases=2 * N,
                              fixed_cases=len(fixed), cases=len(cases),
                              embedded_initialization=False)), flush=True)
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "sort.s"
            executable = Path(directory) / "sort"
            ir_x86_64.build(reference_bytecode, source, executable,
                            max_steps=993, stdin_memory=True)
            executable_hash = hashlib.sha256(executable.read_bytes()).hexdigest()
            print(json.dumps(dict(event="lab27_executable_identity",
                                  sha256=executable_hash, cases=len(cases))), flush=True)
            for seed, index, values in cases:
                with self.subTest(seed=seed, index=index):
                    bytecode, _ = make_program(values, initialize=False)
                    self.assertEqual(bytecode, reference_bytecode)
                    self.assertEqual(hashlib.sha256(bytecode).hexdigest(), digest)
                    payload = b"".join(x.to_bytes(8, "little") for x in values)
                    self.assertEqual(len(payload), 64)
                    expected = run(reference_bytecode, initial_memory=payload,
                                   max_steps=993)
                    native = subprocess.run([str(executable)], input=payload,
                                            capture_output=True, timeout=15)
                    self.assertEqual(native.returncode, 0, (seed, index, native.stderr))
                    self.assertEqual(native.stderr, b"")
                    self.assertEqual(native.stdout, expected_native_bytes(expected),
                                     (seed, index))
                    self.assertLessEqual(expected.steps, 662)
                    if seed == "fixed:large_distinct_descending":
                        self.assertEqual(expected.registers[6], 28)
                        self.assertEqual(expected.steps, 662)
                        print(json.dumps(dict(event="lab27_large_descending_worst_case",
                                              swaps=28, interpreter_steps=expected.steps,
                                              expected_steps=662, result="pass")), flush=True)
                    print(json.dumps(dict(event="lab27_corpus_case", seed=seed,
                                          index=index, steps=expected.steps,
                                          swaps=expected.registers[6],
                                          bytecode_sha256=digest,
                                          executable_sha256=executable_hash,
                                          result="pass")), flush=True)
            self.assertEqual(hashlib.sha256(executable.read_bytes()).hexdigest(),
                             executable_hash)
        print(json.dumps(dict(event="lab27_corpus_summary", cases=len(cases),
                              seeded_cases=2 * N, fixed_cases=len(fixed),
                              seeds=list(SEEDS), sha256=digest,
                              executable_sha256=executable_hash,
                              result="pass")), flush=True)


if __name__ == "__main__":
    unittest.main()
