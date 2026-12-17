"""Run translated load/add/store machine instructions under ARM64 QEMU."""
from pathlib import Path
import subprocess
import tempfile
from non_lang import translate

def main():
    # MOV RAX,[RDI]; ADD RAX,5; MOV [RDI],RAX
    encoded = translate(bytes.fromhex("48 8b 07 48 83 c0 05 48 89 07"))
    words = [int.from_bytes(encoded[i:i+4], "little") for i in range(0,len(encoded),4)]
    assert len(words) == 3
    assembly = ".text\n.global translated_memory\n.type translated_memory, %function\ntranslated_memory:\n"
    assembly += "".join(f".inst 0x{word:08x}\n" for word in words)
    assembly += "ret\n"
    c = """
#include <stdint.h>
#include <stdio.h>
extern uint64_t translated_memory(uint64_t, uint64_t*);
int main(void) {
    uint64_t cases[] = {0, 1, 15, UINT64_MAX, UINT64_MAX-4, (UINT64_C(1)<<63)-1};
    for (unsigned i=0; i<sizeof(cases)/sizeof(cases[0]); i++) {
        uint64_t memory = cases[i];
        uint64_t result = translated_memory(0, &memory);
        uint64_t expected = cases[i] + UINT64_C(5);
        if (memory != expected || result != expected) {
            fprintf(stderr, "Memory mismatch at case %u\\n", i);
            return 1;
        }
    }
    puts("PASS: translated x86 load/add/store under ARM64 QEMU");
    return 0;
}
"""
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p/"memory.S").write_text(assembly)
        (p/"memory.c").write_text(c)
        subprocess.run(["aarch64-linux-gnu-gcc","-static","-O2","-o",str(p/"memory"),str(p/"memory.c"),str(p/"memory.S")],check=True)
        subprocess.run(["qemu-aarch64",str(p/"memory")],check=True)

if __name__ == "__main__":
    main()
