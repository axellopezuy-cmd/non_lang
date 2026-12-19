"""Lab 28B Plan B retrospective manifest-locked ARM64 native verification."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile
from non_lang import ir
from lab28b.verify_arm64 import ROOT, seeded_reference, seeded_assembly, MASK

MANIFEST = Path(__file__).with_name('plan_b_manifest_2026-12-19.json')
EXPECTED_MANIFEST_SHA256 = 'a29eb209e9d021a0a3c5265989ec1e2274faf13ed6e55115fb4e0b0a2166b666'
EXPECTED_B_SHA256 = 'e0929f9135ec2dd4d5929f37a797aabe6697792dfba4bc0abac764fe51b5d703'

def main():
    assert subprocess.check_output(['uname', '-m'], text=True).strip() == 'aarch64', 'Requires native ARM64'
    raw = MANIFEST.read_bytes()
    observed = hashlib.sha256(raw).hexdigest()
    assert observed == EXPECTED_MANIFEST_SHA256, f'Manifest SHA256 mismatch: {observed}'
    print(f'MANIFEST SHA256 VERIFIED {observed}', flush=True)
    manifest = json.loads(raw)
    code = (ROOT / 'lab28b_b_suma_modular.bin').read_bytes()
    assert hashlib.sha256(code).hexdigest() == EXPECTED_B_SHA256 == manifest['programa_B_sha256']
    cases = manifest['casos']
    assert len(cases) == 10 and len({c['id'] for c in cases}) == 10
    assert len(ir.decode(code)) == 9
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / 'program.s'
        exe = Path(tmp) / 'program'
        for case in cases:
            values = case['entrada_uint64']
            assert len(values) == 8 and all(type(v) is int and 0 <= v <= MASK for v in values)
            expected = sum(values) & MASK
            assert expected == case['salida_B'], case['id']
            initial = struct.pack('<8Q', *values)
            ref = seeded_reference(code, initial)
            assert ref.exit_code == 0 and ref.steps == 44
            assert ref.memory[:64] == initial and ref.memory[72:] == bytes(184)
            assert int.from_bytes(ref.memory[64:72], 'little') == expected
            src.write_text(seeded_assembly(code, initial))
            subprocess.run(['gcc', '-nostdlib', '-static', '-no-pie', '-Wl,-e,_start', '-o', str(exe), str(src)], check=True, capture_output=True)
            native = subprocess.run([str(exe)], capture_output=True)
            assert native.returncode == 0 and len(native.stdout) == 320, case['id']
            assert native.stdout[:64] == struct.pack('<8Q', *ref.registers), (case['id'], 'registers')
            assert native.stdout[64:] == ref.memory, (case['id'], 'memory')
            print(f'PASS {case["id"]}: ARM64 native, interpreter parity, 44 steps', flush=True)
    print(f'PASS Plan B: {len(cases)}/10 ARM64 native, manifest={observed}, bytecode={EXPECTED_B_SHA256}', flush=True)

if __name__ == '__main__':
    main()
