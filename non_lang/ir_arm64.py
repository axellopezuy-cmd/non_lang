"""AArch64 native backend for IR v0.1; writes full state to stdout.

Output: 8 little-endian u64 registers followed by 256 memory bytes.
Exit 0 on HALT; 200 on error; 201 on budget exhaustion.
Errors emit 336 bytes to stderr: 8 u64 registers, 256 memory bytes, u64 steps.
Requires a native AArch64 Linux GNU assembler/linker.
"""
from pathlib import Path
import subprocess
from .ir import decode, CONST, MOV, ADD, SUB, EQ, LT_U, BR, BR_IF, HALT, LOAD64, STORE64, CALL, RET, PUSH, POP, DATA_STACK_SIZE, RETURN_STACK_LIMIT

def assembly(code: bytes, max_steps: int = 10000, *, stdin_memory: bool = False) -> str:
    instructions = decode(code)
    if not 0 < max_steps < (1 << 32):
        raise ValueError("max_steps out of range")
    lines = [".text", ".global _start", "_start:",
             "adrp x19, state", "add x19, x19, :lo12:state",
             "mov x20, #0", "mov x21, #0",
             "adrp x25, return_stack", "add x25, x25, :lo12:return_stack",
             "mov x24, #0",
             "adrp x26, data_stack", "add x26, x26, :lo12:data_stack",
             "mov x27, #0"]
    if stdin_memory:
        # Read until 64 bytes are accumulated; probe for surplus input.
        # x28 is the byte counter, x17 the scratch pointer.
        lines += [
            "mov x28, #0", "stdin_read:",
            "mov x0, #0", "add x1, x19, #64",
            "add x1, x1, x28", "mov x2, #64",
            "sub x2, x2, x28", "mov x8, #63", "svc #0",
            "cmp x0, #0", "b.le invalid_input",
            "add x28, x28, x0", "cmp x28, #64", "b.lo stdin_read",
            "mov x0, #0", "add x1, x19, #336",
            "mov x2, #1", "mov x8, #63", "svc #0",
            "cbnz x0, invalid_input",
            "mov x20, #0", "mov x21, #0",
        ]
    # x9-x16: eight virtual registers; no register spills in this backend.
    lines += [f"mov x{9+i}, #0" for i in range(8)]
    extended = any(i.op in (PUSH, POP) for i in instructions)
    for pc, ins in enumerate(instructions):
        d,a,b = (f"x{9+v}" for v in (ins.dst, ins.a, ins.b))
        lines += [f"L{pc}:",
                  f"movz x17, #{max_steps & 65535}",
                  f"movk x17, #{max_steps >> 16}, lsl #16",
                  "cmp x20, x17", "b.hs budget_exhausted", "add x20, x20, #1"]
        if ins.op == CONST:
            lines += [f"movz {d}, #{ins.imm & 65535}",
                      f"movk {d}, #{ins.imm >> 16}, lsl #16"]
        elif ins.op == MOV:
            lines.append(f"mov {d}, {a}")
        elif ins.op == ADD:
            lines.append(f"add {d}, {a}, {b}")
        elif ins.op == SUB:
            lines.append(f"sub {d}, {a}, {b}")
        elif ins.op in (EQ, LT_U):
            lines += [f"cmp {a}, {b}", f"cset {d}, {'eq' if ins.op == EQ else 'lo'}"]
        elif ins.op == BR:
            lines.append(f"b L{ins.imm}")
        elif ins.op == BR_IF:
            lines.append(f"cbnz {a}, L{ins.imm}")
        elif ins.op in (LOAD64, STORE64):
            lines += [f"cmp {a}, #248", "b.hi trap",
                      "add x17, x19, #64", f"add x17, x17, {a}"]
            # Use byte-wise operations to make unaligned little-endian portable.
            if ins.op == STORE64:
                for j in range(8):
                    lines += [f"lsr x21, {b}, #{j*8}" if j else f"mov x21, {b}",
                              f"strb w21, [x17, #{j}]"]
            else:
                lines.append(f"mov {d}, #0")
                for j in range(8):
                    lines += [f"ldrb w21, [x17, #{j}]"]
                    if j: lines.append(f"orr {d}, {d}, x21, lsl #{j*8}")
                    else: lines.append(f"orr {d}, {d}, x21")
        elif ins.op == PUSH:
            lines += [f"cmp x27, #{DATA_STACK_SIZE}", "b.hs trap",
                      f"str {a}, [x26, x27]", "add x27, x27, #8"]
        elif ins.op == POP:
            lines += ["cbz x27, trap", "sub x27, x27, #8",
                      f"ldr {d}, [x26, x27]"]
        elif ins.op == CALL:
            lines += [f"cmp x24, #{RETURN_STACK_LIMIT}", "b.hs trap",
                      f"mov x17, #{pc + 1}",
                      "str x17, [x25, x24, lsl #3]",
                      "add x24, x24, #1", f"b L{ins.imm}"]
        elif ins.op == RET:
            lines += ["cbz x24, trap", "sub x24, x24, #1",
                      "ldr x23, [x25, x24, lsl #3]"]
            for target in range(len(instructions)):
                lines += [f"cmp x23, #{target}", f"b.eq L{target}"]
            lines.append("b trap")
        elif ins.op == HALT:
            lines += [f"str x{9+i}, [x19, #{i*8}]" for i in range(8)]
            if extended:
                lines += ["mov x0, #1", "mov x1, x26", "mov x2, #256", "mov x8, #64", "svc #0",
                          "cmp x0, #256", "b.ne trap", "str x27, [x19, #320]",
                          "mov x0, #1", "add x1, x19, #320", "mov x2, #8", "mov x8, #64", "svc #0"]
            lines += ["mov x0, #1", "mov x1, x19", "mov x2, #320",
                      "mov x8, #64", "svc #0",
                      "cmp x0, #320", "b.ne trap",
                      "mov x0, #0", "mov x8, #93", "svc #0"]
    if stdin_memory:
        lines += [
            "invalid_input:", "add x17, x19, #64",
            "mov x28, #8", "invalid_zero_memory:",
            "str xzr, [x17], #8", "subs x28, x28, #1",
            "b.ne invalid_zero_memory",
            "mov x20, #0", "mov x21, #0", "mov x24, #0", "mov x27, #0",
        ]
        lines += [f"mov x{9+i}, #0" for i in range(8)]
        lines += ["mov x22, #202", "b diagnostic"]
    lines += ["b trap", "budget_exhausted:", "mov x22, #201", "b diagnostic",
              "trap:", "mov x22, #200", "diagnostic:"]
    lines += [f"str x{9+i}, [x19, #{i*8}]" for i in range(8)]
    lines += ["str x20, [x19, #320]",
              "mov x0, #2", "adrp x1, diagnostic_magic",
              "add x1, x1, :lo12:diagnostic_magic", "mov x2, #8",
              "mov x8, #64", "svc #0",
              "mov x0, #2", "mov x1, x19", "mov x2, #328",
              "mov x8, #64", "svc #0",
              *( ["mov x0, #2", "mov x1, x26", "mov x2, #256", "mov x8, #64", "svc #0",
                  "str x27, [x19, #320]", "mov x0, #2", "add x1, x19, #320", "mov x2, #8", "mov x8, #64", "svc #0"] if extended else [] ),
              "mov x0, x22", "mov x8, #93", "svc #0",
              ".section .rodata", "diagnostic_magic:", '.ascii "NLIRDG01"',
              ".bss", ".balign 16", "state:", ".skip 328", ".balign 8", "return_stack:",
              f".skip {RETURN_STACK_LIMIT * 8}", ".balign 8", "data_stack:",
              f".skip {DATA_STACK_SIZE}"]
    return "\n".join(lines) + "\n"

def build(code: bytes, source: Path, executable: Path, max_steps: int = 10000, *, stdin_memory: bool = False):
    source.write_text(assembly(code, max_steps, stdin_memory=stdin_memory))
    subprocess.run(["gcc", "-nostdlib", "-static", "-no-pie", "-Wl,-e,_start",
                    "-o", str(executable), str(source)], check=True)
