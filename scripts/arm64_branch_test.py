"""Execute a translated conditional branch on AArch64 QEMU."""
from pathlib import Path
import subprocess
import tempfile
from non_lang import translate

def main():
    # ADD RAX,0 establishes ZF; JZ skips ADD 5 when initial RAX=0;
    # ADD RAX,7 always executes. Expected: zero -> 7, nonzero -> x+12.
    source = bytes.fromhex("48 83 c0 00 74 04 48 83 c0 05 48 83 c0 07")
    target = translate(source)
    words = [int.from_bytes(target[i:i+4], "little") for i in range(0,len(target),4)]
    assert len(words) == 4
    asm = ".text\n.global translated_branch\n.type translated_branch, %function\ntranslated_branch:\n"
    asm += "".join(f".inst 0x{word:08x}\n" for word in words)
    asm += "ret\n"
    c = """
#include <stdint.h>
#include <stdio.h>
extern uint64_t translated_branch(uint64_t);
int main(void) {
    uint64_t inputs[] = {0, 1, 15, UINT64_MAX, UINT64_MAX-11, (UINT64_C(1)<<63)-1};
    for (unsigned i=0; i<sizeof(inputs)/sizeof(inputs[0]); ++i) {
        uint64_t expected = inputs[i] == 0 ? 7 : inputs[i] + UINT64_C(12);
        if (translated_branch(inputs[i]) != expected) {
            fprintf(stderr, "Branch mismatch at %u\\n", i);
            return 1;
        }
    }
    puts("PASS: conditional x86 branch translated and executed on ARM64");
    return 0;
}
"""
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        (p/"branch.S").write_text(asm)
        (p/"branch.c").write_text(c)
        subprocess.run(["aarch64-linux-gnu-gcc","-static","-O2","-o",str(p/"branch"),str(p/"branch.c"),str(p/"branch.S")],check=True)
        subprocess.run(["qemu-aarch64",str(p/"branch")],check=True)

if __name__ == "__main__":
    main()
