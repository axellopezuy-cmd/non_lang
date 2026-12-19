"""Linux x86-64 backend for IR v0.1. Native differential state protocol.

Eight virtual registers occupy r8-r15. No virtual-register spills.
HALT writes 8 u64 registers and 256 memory bytes to stdout.
Errors exit 200; exhausted budgets exit 201. Both write 336 diagnostic
bytes to stderr: 8 u64 registers, 256 memory bytes, u64 completed IR steps.
"""
from pathlib import Path
import subprocess
from .ir import decode, CONST, MOV, ADD, SUB, EQ, LT_U, BR, BR_IF, HALT, LOAD64, STORE64, CALL, RET, PUSH, POP, DATA_STACK_SIZE, RETURN_STACK_LIMIT

REGS = tuple(f"r{i}" for i in range(8, 16))
SPILL_COUNT = 0

def assembly(code: bytes, max_steps: int = 10000, *, stdin_memory: bool = False) -> str:
    program = decode(code)
    if not 0 < max_steps < (1 << 32):
        raise ValueError("max_steps out of range")
    lines = [".intel_syntax noprefix", ".text", ".global _start", "_start:",
             "lea rbx, [rip + state]", "lea rdx, [rip + return_stack]",
             "xor rsi, rsi", "xor ecx, ecx",
             "xor ebp, ebp"]
    if stdin_memory:
        # Read exactly 64 bytes, allowing short reads, then probe for surplus.
        # Input handling precedes the first IR instruction/step.
        lines += [
            "xor r12d, r12d", "stdin_read:",
            "xor eax, eax", "xor edi, edi",
            "lea rsi, [rbx + r12 + 64]",
            "mov edx, 64", "sub rdx, r12", "syscall",
            "test rax, rax", "jle invalid_input",
            "add r12, rax", "cmp r12, 64", "jb stdin_read",
            "xor eax, eax", "xor edi, edi",
            "lea rsi, [rbx + 336]", "mov edx, 1", "syscall",
            "test rax, rax", "jne invalid_input",
            "xor esi, esi", "xor ecx, ecx",
            "lea rdx, [rip + return_stack]",
        ]
    lines += [f"xor {r}, {r}" for r in REGS]
    extended = any(i.op in (PUSH, POP) for i in program)
    for pc, i in enumerate(program):
        d, a, b = (REGS[v] for v in (i.dst, i.a, i.b))
        lines += [f"L{pc}:", f"cmp rsi, {max_steps}", "jae budget_exhausted", "inc rsi"]
        if i.op == CONST:
            lines.append(f"mov {d}d, {i.imm}" if False else f"mov {d}, {i.imm}")
            # mov r64, unsigned imm32 is sign-extended by GAS; use eax then mov for high-bit constants.
            if i.imm >= (1 << 31):
                lines[-1:] = [f"mov eax, {i.imm}", f"mov {d}, rax"]
        elif i.op == MOV:
            lines.append(f"mov {d}, {a}")
        elif i.op == ADD:
            lines.append(f"add {d}, {b}" if d == a else f"mov {d}, {a}")
            if d != a: lines.append(f"add {d}, {b}")
            # Preserve src2 when destination aliases src2.
            if d == b and d != a:
                lines[-2:] = [f"mov rax, {a}", f"add rax, {b}", f"mov {d}, rax"]
        elif i.op == SUB:
            lines += [f"mov rax, {a}", f"sub rax, {b}", f"mov {d}, rax"]
        elif i.op in (EQ, LT_U):
            lines += [f"cmp {a}, {b}", f"set{'e' if i.op == EQ else 'b'} al",
                      f"movzx {d}, al"]
        elif i.op == BR:
            lines.append(f"jmp L{i.imm}")
        elif i.op == BR_IF:
            lines += [f"test {a}, {a}", f"jnz L{i.imm}"]
        elif i.op in (LOAD64, STORE64):
            lines += [f"cmp {a}, 248", "ja trap", f"mov rdi, {a}"]
            if i.op == LOAD64:
                lines.append(f"mov {d}, QWORD PTR [rbx + rdi + 64]")
            else:
                lines.append(f"mov QWORD PTR [rbx + rdi + 64], {b}")
        elif i.op == PUSH:
            lines += [f"cmp rbp, {DATA_STACK_SIZE}", "jae trap",
                      "lea rax, [rip + data_stack]", f"mov QWORD PTR [rax + rbp], {a}",
                      "add rbp, 8"]
        elif i.op == POP:
            lines += ["test rbp, rbp", "jz trap", "sub rbp, 8",
                      "lea rax, [rip + data_stack]", f"mov {d}, QWORD PTR [rax + rbp]"]
        elif i.op == CALL:
            lines += [f"cmp rcx, {RETURN_STACK_LIMIT}", "jae trap",
                      f"mov eax, {pc + 1}", "mov QWORD PTR [rdx + rcx*8], rax",
                      "inc rcx", f"jmp L{i.imm}"]
        elif i.op == RET:
            lines += ["test rcx, rcx", "jz trap", "dec rcx",
                      "mov rax, QWORD PTR [rdx + rcx*8]"]
            for target in range(len(program)):
                lines += [f"cmp rax, {target}", f"je L{target}"]
            lines.append("jmp trap")
        elif i.op == HALT:
            lines += [f"mov QWORD PTR [rbx + {j*8}], {r}" for j, r in enumerate(REGS)]
            if extended:
                lines += ["mov eax, 1", "mov edi, 1", "lea rsi, [rip + data_stack]",
                          "mov edx, 256", "syscall", "cmp rax, 256", "jne trap",
                          "mov QWORD PTR [rbx + 320], rbp", "mov eax, 1", "mov edi, 1",
                          "lea rsi, [rbx + 320]", "mov edx, 8", "syscall"]
            lines += ["mov eax, 1", "mov edi, 1", "mov rsi, rbx",
                      "mov edx, 320", "syscall", "cmp rax, 320", "jne trap",
                      "xor edi, edi", "mov eax, 60", "syscall"]
    if stdin_memory:
        lines += ["invalid_input:", "lea rdi, [rbx + 64]", "mov ecx, 8", "xor eax, eax", "rep stosq", "xor esi, esi"]
        lines += [f"xor {r}, {r}" for r in REGS]
        lines += ["mov QWORD PTR [rbx + 328], 202", "jmp diagnostic"]
    lines += ["jmp trap", "budget_exhausted:", "mov QWORD PTR [rbx + 328], 201", "jmp diagnostic",
              "trap:", "mov QWORD PTR [rbx + 328], 200", "diagnostic:"]
    lines += [f"mov QWORD PTR [rbx + {j*8}], {r}" for j, r in enumerate(REGS)]
    lines += ["mov QWORD PTR [rbx + 320], rsi",
              "mov eax, 1", "mov edi, 2", "lea rsi, [rip + diagnostic_magic]",
              "mov edx, 8", "syscall",
              "mov eax, 1", "mov edi, 2", "mov rsi, rbx",
              "mov edx, 328", "syscall",
              *( ["mov eax, 1", "mov edi, 2", "lea rsi, [rip + data_stack]", "mov edx, 256", "syscall",
                  "mov QWORD PTR [rbx + 336], rbp", "mov eax, 1", "mov edi, 2",
                  "lea rsi, [rbx + 336]", "mov edx, 8", "syscall"] if extended else [] ),
              "mov edi, DWORD PTR [rbx + 328]", "mov eax, 60", "syscall",
              ".section .rodata", "diagnostic_magic:", '.ascii "NLIRDG01"',
              ".bss", ".balign 16", "state:", ".zero 344", ".balign 8", "return_stack:",
              f".zero {RETURN_STACK_LIMIT * 8}", ".balign 8", "data_stack:",
              f".zero {DATA_STACK_SIZE}"]
    return "\n".join(lines) + "\n"

def build(code: bytes, source: Path, executable: Path, max_steps: int = 10000, *, stdin_memory: bool = False):
    source.write_text(assembly(code, max_steps, stdin_memory=stdin_memory))
    subprocess.run(["gcc", "-nostdlib", "-static", "-no-pie", "-Wl,-e,_start",
                    "-o", str(executable), str(source)], check=True)
