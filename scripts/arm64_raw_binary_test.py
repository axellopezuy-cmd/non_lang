"""End-to-end: read raw x86 bytes from disk, translate, execute under QEMU."""
from pathlib import Path
import subprocess
import sys
import tempfile

def main():
    # This file contains only machine bytes, not source code.
    x86 = bytes.fromhex("48 83 c0 00 74 04 48 83 c0 05 48 83 c0 07")
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        input_file, output_file = p/"input.x86.bin", p/"output.arm64.bin"
        input_file.write_bytes(x86)
        subprocess.run([sys.executable, "-m", "non_lang", "--input", str(input_file),
                        "--output", str(output_file)], check=True)
        arm = output_file.read_bytes()
        assert len(arm) == 16
        asm = ".text\n.global translated_raw\n.type translated_raw, %function\ntranslated_raw:\n"
        asm += "".join(f".inst 0x{int.from_bytes(arm[i:i+4], 'little'):08x}\n" for i in range(0,len(arm),4))
        asm += "ret\n"
        c = """
#include <stdint.h>
#include <stdio.h>
extern uint64_t translated_raw(uint64_t);
int main(void) {
    uint64_t inputs[] = {0, 1, 15, UINT64_MAX};
    for (unsigned i=0; i<4; i++) {
        uint64_t expected = inputs[i] == 0 ? 7 : inputs[i] + UINT64_C(12);
        if (translated_raw(inputs[i]) != expected) {
            fprintf(stderr, "Mismatch at case %u\\n", i);
            return 1;
        }
    }
    puts("PASS: raw x86 binary -> ARM64 bytes -> executed under QEMU");
    return 0;
}
"""
        (p/"harness.S").write_text(asm)
        (p/"harness.c").write_text(c)
        subprocess.run(["aarch64-linux-gnu-gcc","-static","-O2","-o",str(p/"harness"),
                        str(p/"harness.c"),str(p/"harness.S")],check=True)
        subprocess.run(["qemu-aarch64",str(p/"harness")],check=True)

if __name__ == "__main__":
    main()
