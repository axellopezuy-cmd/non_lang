"""Translate supported raw x86 bytes or extract instructions from restricted ELF64."""
import argparse
from pathlib import Path
from .translator import translate, UnsupportedInstruction
from .elf import extract_entry_code, UnsupportedELF

def main():
    parser = argparse.ArgumentParser(description="Translate restricted x86-64 machine code to raw AArch64")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, help="raw x86-64 machine-code file")
    source.add_argument("--elf", type=Path, help="restricted static ELF64 x86-64 executable")
    source.add_argument("--hex", dest="hex_bytes", help="hexadecimal x86-64 machine bytes")
    parser.add_argument("--output", type=Path, help="write raw AArch64 instruction bytes")
    args = parser.parse_args()
    try:
        if args.elf:
            code = extract_entry_code(args.elf.read_bytes())
        elif args.input:
            code = args.input.read_bytes()
        else:
            code = bytes.fromhex(args.hex_bytes)
        result = translate(code)
        if args.output:
            args.output.write_bytes(result)
            print(f"Translated {len(code)} x86 bytes into {len(result)} ARM64 bytes")
        else:
            print(result.hex())
    except (OSError, ValueError, UnsupportedInstruction, UnsupportedELF) as exc:
        parser.error(str(exc))

if __name__ == "__main__":
    main()
