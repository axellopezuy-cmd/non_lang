"""Independent Lab 28B validation on a real AArch64 Linux runner."""
from pathlib import Path
import hashlib
import random
import struct
import subprocess
import tempfile
from non_lang import ir, ir_arm64

ROOT = Path(__file__).resolve().parent / 'candidates'
MASK = (1 << 64) - 1
PROGRAMS = (
    ('lab28b_a_conteo_pares.bin', 'd3408ecf928045f93778b3940c9b24763e04ae8a5158ad88bcd12f6d3b708583', 1573),
    ('lab28b_b_suma_modular.bin', 'e0929f9135ec2dd4d5929f37a797aabe6697792dfba4bc0abac764fe51b5d703', 44),
)
randomizer = random.Random(2802)
cases = [[0]*8, [1]*8, [MASK]*8, [2]*8, [1 << 63]*8, list(range(8)),
         [0, MASK, 1 << 63, (1 << 63)-1, 2, 3, MASK-1, 1]]
cases += [[randomizer.getrandbits(64) for _ in range(8)] for _ in range(43)]


def seeded_reference(code, initial):
    # Isolated injection adapter: no changes to repository interpreter source.
    namespace = ir.run.__globals__
    old = namespace.get('bytearray')
    import builtins
    calls = [0]
    def allocated(n):
        calls[0] += 1
        result = builtins.bytearray(n)
        if calls[0] == 1:
            result[:64] = initial
        return result
    namespace['bytearray'] = allocated
    try:
        return ir.run(code, max_steps=10000)
    finally:
        if old is None:
            del namespace['bytearray']
        else:
            namespace['bytearray'] = old


def seeded_assembly(code, initial):
    asm = ir_arm64.assembly(code, max_steps=10000)
    needle = '.bss\n.balign 16\nstate:\n.skip 328'
    assert needle in asm, 'ARM64 state layout changed; refuse unverified injection'
    # 64 register bytes, 256 linear-memory bytes, 8 diagnostics bytes.
    return asm.replace(needle, '.data\n.balign 16\nstate:\n.skip 64\n.byte ' + ','.join(map(str, initial)) + '\n.skip 200\n.skip 8')


def main():
    machine = subprocess.check_output(['uname', '-m'], text=True).strip()
    assert machine == 'aarch64', f'Not native ARM64: {machine}'
    for program_index, (filename, expected_sha, steps) in enumerate(PROGRAMS):
        code = (ROOT / filename).read_bytes()
        assert hashlib.sha256(code).hexdigest() == expected_sha
        assert len(ir.decode(code)) == (15 if program_index == 0 else 9)
        with tempfile.TemporaryDirectory() as temp:
            src = Path(temp) / 'program.s'
            exe = Path(temp) / 'program'
            for case_index, values in enumerate(cases):
                initial = struct.pack('<8Q', *values)
                expected = sum(v % 2 == 0 for v in values) if program_index == 0 else sum(values) & MASK
                ref = seeded_reference(code, initial)
                assert ref.exit_code == 0 and ref.steps == steps
                assert ref.memory[:64] == initial and ref.memory[72:] == bytes(184)
                assert int.from_bytes(ref.memory[64:72], 'little') == expected
                src.write_text(seeded_assembly(code, initial))
                subprocess.run(['gcc', '-nostdlib', '-static', '-no-pie', '-Wl,-e,_start', '-o', str(exe), str(src)], check=True, capture_output=True)
                native = subprocess.run([str(exe)], capture_output=True)
                assert native.returncode == 0, (filename, case_index, native.stderr.hex())
                assert len(native.stdout) == 320, (filename, case_index, len(native.stdout))
                assert native.stdout[:64] == struct.pack('<8Q', *ref.registers), (filename, case_index, 'register mismatch')
                assert native.stdout[64:] == ref.memory, (filename, case_index, 'memory mismatch')
        print(f'PASS {filename}: {len(cases)}/50 ARM64 native cases, steps={steps}, sha256={expected_sha}', flush=True)
    print('PASS Lab 28B: 100 native ARM64 comparisons', flush=True)


if __name__ == '__main__':
    main()
