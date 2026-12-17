"""Execute a translated x86-64 instruction stream under ARM64 QEMU."""
from pathlib import Path
import subprocess
import tempfile
from non_lang import translate

def main():
    source = bytes.fromhex("90 48 83 c0 05 48 83 c0 07 90")
    output = translate(source)
    words = [int.from_bytes(output[i:i+4], "little") for i in range(0, len(output), 4)]
    assert len(words) == 4
    asm = ".text\n.global translated\n.type translated, %function\ntranslated:\n"
    asm += "".join(f".inst 0x{word:08x}\n" for word in words)
    asm += "ret\n"
    c = """
#include <stdint.h>
#include <stdio.h>
extern uint64_t translated(uint64_t);
int main(void) {
    uint64_t values[] = {0, 1, 15, UINT64_MAX, UINT64_MAX - 11, (UINT64_C(1)<<63)-1};
    for (unsigned i=0; i<sizeof(values)/sizeof(values[0]); i++) {
        if (translated(values[i]) != values[i] + UINT64_C(12)) {
            fprintf(stderr, "Mismatch at case %u\\n", i);
            return 1;
        }
    }
    puts("PASS: 4-instruction translated stream under ARM64 QEMU");
    return 0;
}
"""
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p / "test.S").write_text(asm)
        (p / "test.c").write_text(c)
        subprocess.run(["aarch64-linux-gnu-gcc", "-static", "-O2", "-o", str(p/"test"), str(p/"test.c"), str(p/"test.S")], check=True)
        subprocess.run(["qemu-aarch64", str(p/"test")], check=True)

if __name__ == "__main__":
    main()
