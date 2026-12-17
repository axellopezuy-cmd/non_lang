"""Cross-compile and execute emitted AArch64 machine code under qemu-aarch64.

This tests the *actual* encoded ADDS instruction, not merely a Python model.
Requires aarch64-linux-gnu-gcc and qemu-aarch64.
"""
from pathlib import Path
import random
import subprocess
import tempfile

from non_lang import translate
from non_lang.x86_reference import add_rax_imm8

def main():
    rng = random.Random(20261217)
    values = [0, 1, 0xf, 0xff, (1 << 63) - 1, 1 << 63,
              (1 << 64) - 128, (1 << 64) - 2, (1 << 64) - 1]
    values += [rng.getrandbits(64) for _ in range(100)]
    # Each immediate gets its own assembly function, so the immediate is
    # encoded directly in native AArch64 machine code, not interpreted.
    immediates = [0, 1, 5, 15, 16, 127]
    assembly = [".text"]
    cases = []
    for imm in immediates:
        word = int.from_bytes(translate(bytes.fromhex("4883c0") + bytes([imm])), "little")
        assembly.extend([
            f".global add_{imm}", f".type add_{imm}, %function",
            f"add_{imm}:", "mov x2, x1", f".inst 0x{word:08x}",
            "mrs x1, nzcv", "str x1, [x2]", "ret",
        ])
        for x in values:
            expected = add_rax_imm8(x, imm)
            nzcv = (int(expected["SF"]) << 31) | (int(expected["ZF"]) << 30) | (int(expected["CF"]) << 29) | (int(expected["OF"]) << 28)
            cases.append((imm, x, expected["rax"], nzcv))

    declarations = "\n".join(f"extern uint64_t add_{i}(uint64_t, uint64_t*);" for i in immediates)
    entries = "\n".join(
        f"{{{imm}, UINT64_C({x}), UINT64_C({result}), UINT64_C({flags})}},"
        for imm, x, result, flags in cases
    )
    switches = "\n".join(f"case {i}: got = add_{i}(t.x, &flags); break;" for i in immediates)
    c_source = f"""
#include <stdint.h>
#include <stdio.h>
{declarations}
struct test {{ int imm; uint64_t x, result, nzcv; }};
static const struct test cases[] = {{ {entries} }};
int main(void) {{
    for (unsigned i = 0; i < sizeof(cases)/sizeof(cases[0]); ++i) {{
        struct test t = cases[i];
        uint64_t flags = 0, got = 0;
        switch (t.imm) {{ {switches} default: return 2; }}
        if (got != t.result || (flags & UINT64_C(0xf0000000)) != t.nzcv) {{
            fprintf(stderr, "Mismatch at case %u (imm=%d)\\n", i, t.imm);
            return 1;
        }}
    }}
    printf("PASS: %zu native ARM64 execution cases\\n", sizeof(cases)/sizeof(cases[0]));
    return 0;
}}
"""
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p / "test.S").write_text("\n".join(assembly) + "\n")
        (p / "test.c").write_text(c_source)
        subprocess.run(["aarch64-linux-gnu-gcc", "-static", "-O2", "-o", str(p / "test"),
                        str(p / "test.c"), str(p / "test.S")], check=True)
        subprocess.run(["qemu-aarch64", str(p / "test")], check=True)

if __name__ == "__main__":
    main()
