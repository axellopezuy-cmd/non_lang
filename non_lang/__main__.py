"""Translate a raw x86-64 machine-code file or hexadecimal bytes."""
import argparse
from pathlib import Path
from .translator import translate, UnsupportedInstruction

def main():
    parser = argparse.ArgumentParser(description="Translate supported raw x86-64 bytes to AArch64")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, help="raw x86-64 .bin input (not ELF)")
    source.add_argument("--hex", dest="hex_bytes", help="hexadecimal x86-64 machine bytes")
    parser.add_argument("--output", type=Path, help="write raw AArch64 .bin output")
    args = parser.parse_args()
    try:
        code = args.input.read_bytes() if args.input else bytes.fromhex(args.hex_bytes)
        result = translate(code)
        if args.output:
            args.output.write_bytes(result)
            print(f"Translated {len(code)} x86 bytes into {len(result)} ARM64 bytes")
        else:
            print(result.hex())
    except (OSError, ValueError, UnsupportedInstruction) as exc:
        parser.error(str(exc))

if __name__ == "__main__":
    main()
