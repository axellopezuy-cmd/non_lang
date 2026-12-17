"""CLI for the first instruction-encoding experiment."""
import argparse
from .translator import translate, UnsupportedInstruction

def main():
    parser = argparse.ArgumentParser(description="Translate a supported x86-64 instruction to AArch64 bytes")
    parser.add_argument("hex_bytes", help="x86-64 instruction bytes in hexadecimal")
    args = parser.parse_args()
    try:
        code = bytes.fromhex(args.hex_bytes)
        print(translate(code).hex())
    except (ValueError, UnsupportedInstruction) as exc:
        parser.error(str(exc))

if __name__ == "__main__":
    main()
