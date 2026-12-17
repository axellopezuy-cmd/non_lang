"""Translate restricted x86 machine bytes to raw ARM64 or standalone ELF."""
import argparse
import subprocess
from pathlib import Path
from .translator import translate, UnsupportedInstruction
from .elf import extract_entry_code, UnsupportedELF
from .standalone import build_standalone

def main():
    parser = argparse.ArgumentParser(description="Translate restricted x86-64 machine code")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, help="raw x86-64 machine-code file")
    source.add_argument("--elf", type=Path, help="restricted static ELF64 x86-64 executable")
    source.add_argument("--hex", dest="hex_bytes", help="hexadecimal x86-64 machine bytes")
    parser.add_argument("--output", type=Path, help="output file")
    parser.add_argument("--standalone", action="store_true", help="generate Linux AArch64 ELF executable")
    parser.add_argument("--linux-program", action="store_true", help="translate mixed arithmetic/branches and terminal Linux exit syscall")
    parser.add_argument("--linux-exit", action="store_true", help="translate strict x86 Linux exit syscall program")
    parser.add_argument("--initial-rax", type=int, default=0, help="initial X0/RAX value (0..65535)")
    args = parser.parse_args()
    try:
        if args.elf:
            code = extract_entry_code(args.elf.read_bytes())
        elif args.input:
            code = args.input.read_bytes()
        else:
            code = bytes.fromhex(args.hex_bytes)
        if args.linux_exit and args.linux_program:
            parser.error("choose only one Linux translation mode")
        if (args.linux_exit or args.linux_program) and not args.standalone:
            parser.error("--linux-exit requires --standalone")
        if args.standalone:
            if not args.output:
                parser.error("--standalone requires --output")
            build_standalone(code, args.output, args.initial_rax, args.linux_exit, args.linux_program)
            print(f"Generated standalone ARM64 ELF: {args.output}")
        else:
            if args.initial_rax:
                parser.error("--initial-rax requires --standalone")
            result = translate(code)
            if args.output:
                args.output.write_bytes(result)
                print(f"Translated {len(code)} x86 bytes into {len(result)} ARM64 bytes")
            else:
                print(result.hex())
    except (OSError, ValueError, UnsupportedInstruction, UnsupportedELF, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))

if __name__ == "__main__":
    main()
