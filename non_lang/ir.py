"""non_lang IR v0.1: fixed-width portable bytecode and reference interpreter.

Instruction: opcode:u8, dst:u8, src1:u8, src2:u8, imm:u32 LE.
Eight 64-bit registers, initially zero; 256-byte zeroed linear memory.
All arithmetic wraps mod 2**64. Addresses and branch targets are unsigned.
Unaligned memory access is defined; bounds errors trap before any write.
Budget counts completed IR instructions. Before the next instruction, if steps >=
max_steps, diagnostic mode returns budget_exhausted with the unchanged state.
Diagnostic mode distinguishes budget_exhausted from error; normal HALT is Result.
"""
from dataclasses import dataclass

MASK = (1 << 64) - 1
REGISTERS = 8
MEMORY_SIZE = 256
INSTRUCTION_SIZE = 8
RETURN_STACK_LIMIT = 32
DATA_STACK_SIZE = 256
# Explicit comparison result, never implicit condition flags.
CONST, MOV, ADD, SUB, EQ, LT_U, BR, BR_IF, HALT, LOAD64, STORE64, CALL, RET, PUSH, POP = range(1, 16)
OPS = {CONST, MOV, ADD, SUB, EQ, LT_U, BR, BR_IF, HALT, LOAD64, STORE64, CALL, RET, PUSH, POP}

class IRValidationError(ValueError):
    pass

class IRTrap(RuntimeError):
    pass

@dataclass(frozen=True)
class Instruction:
    op: int
    dst: int = 0
    a: int = 0
    b: int = 0
    imm: int = 0

def encode(instructions):
    return b"".join(bytes((i.op, i.dst, i.a, i.b)) + i.imm.to_bytes(4, "little") for i in instructions)

def decode(data: bytes):
    if not data or len(data) % INSTRUCTION_SIZE:
        raise IRValidationError("program must contain complete 8-byte instructions")
    instructions = [Instruction(data[p], data[p+1], data[p+2], data[p+3],
                                int.from_bytes(data[p+4:p+8], "little"))
                    for p in range(0, len(data), INSTRUCTION_SIZE)]
    verify(instructions)
    return instructions

def verify(program):
    if not program:
        raise IRValidationError("empty program")
    for pc, i in enumerate(program):
        if i.op not in OPS:
            raise IRValidationError(f"unknown opcode at {pc}")
        if not 0 <= i.imm < (1 << 32):
            raise IRValidationError(f"invalid immediate at {pc}")
        if any(not 0 <= r < REGISTERS for r in (i.dst, i.a, i.b)):
            raise IRValidationError(f"invalid register at {pc}")
        if i.op in (BR, BR_IF, CALL) and i.imm >= len(program):
            raise IRValidationError(f"branch target outside program at {pc}")
        if i.op in (BR, BR_IF, CALL) and i.imm < 0:
            raise IRValidationError(f"negative branch target at {pc}")
    return True

@dataclass(frozen=True)
class Result:
    exit_code: int
    registers: tuple
    memory: bytes
    steps: int
    dsp: int = 0
    data_stack: bytes = bytes(DATA_STACK_SIZE)

@dataclass(frozen=True)
class DiagnosticOutcome:
    """Terminal outcome for differential tests; no stdout payload on failure."""
    kind: str  # "budget_exhausted" or "error"
    registers: tuple
    memory: bytes
    steps: int
    dsp: int = 0
    data_stack: bytes = bytes(DATA_STACK_SIZE)

def run(program: bytes, max_steps: int = 10000, on_backward_branch=None, diagnostic=False, on_stack_op=None, on_control_event=None, initial_memory=None) -> Result:
    instructions = decode(program)
    if max_steps <= 0:
        raise ValueError("max_steps must be positive")
    regs = [0] * REGISTERS
    memory = bytearray(MEMORY_SIZE)
    if initial_memory is not None:
        if not isinstance(initial_memory, bytes):
            raise TypeError("initial_memory must be bytes or None")
        if len(initial_memory) != 64:
            if diagnostic:
                return DiagnosticOutcome("invalid_input", tuple(regs), bytes(memory), 0)
            raise IRTrap("invalid_input: initial_memory must contain exactly 64 bytes")
        memory[:64] = initial_memory
    pc = 0
    steps = 0
    return_stack = []
    data_stack = bytearray(DATA_STACK_SIZE)
    dsp = 0
    def terminate(kind, message):
        if diagnostic:
            return DiagnosticOutcome(kind, tuple(regs), bytes(memory), steps, dsp, bytes(data_stack))
        raise IRTrap(message)

    while True:
        # Count completed IR instructions; do not execute instruction max_steps + 1.
        if steps >= max_steps:
            return terminate("budget_exhausted", "instruction budget exceeded")
        if pc >= len(instructions):
            return terminate("error", "fell off end of program")
        i = instructions[pc]
        steps += 1
        next_pc = pc + 1
        if i.op == CONST:
            regs[i.dst] = i.imm
        elif i.op == MOV:
            regs[i.dst] = regs[i.a]
        elif i.op == ADD:
            regs[i.dst] = (regs[i.a] + regs[i.b]) & MASK
        elif i.op == SUB:
            regs[i.dst] = (regs[i.a] - regs[i.b]) & MASK
        elif i.op == EQ:
            regs[i.dst] = int(regs[i.a] == regs[i.b])
        elif i.op == LT_U:
            regs[i.dst] = int(regs[i.a] < regs[i.b])
        elif i.op == BR:
            next_pc = i.imm
        elif i.op == BR_IF:
            if regs[i.a] != 0:
                next_pc = i.imm
        elif i.op == CALL:
            if len(return_stack) >= RETURN_STACK_LIMIT:
                return terminate("error", "return stack overflow")
            return_stack.append(pc + 1)
            if on_control_event is not None: on_control_event("call", dsp, len(return_stack), pc, i.imm)
            next_pc = i.imm
        elif i.op == RET:
            if not return_stack:
                return terminate("error", "return without call")
            next_pc = return_stack.pop()
            if on_control_event is not None: on_control_event("ret", dsp, len(return_stack), pc, next_pc)
        elif i.op == PUSH:
            if dsp >= DATA_STACK_SIZE:
                if on_stack_op is not None: on_stack_op("push", False)
                return terminate("error", "data stack overflow")
            data_stack[dsp:dsp+8] = regs[i.a].to_bytes(8, "little")
            dsp += 8
            if on_stack_op is not None: on_stack_op("push", True)
        elif i.op == POP:
            if dsp == 0:
                if on_stack_op is not None: on_stack_op("pop", False)
                return terminate("error", "data stack underflow")
            dsp -= 8
            regs[i.dst] = int.from_bytes(data_stack[dsp:dsp+8], "little")
            if on_stack_op is not None: on_stack_op("pop", True)
        elif i.op == HALT:
            return Result(regs[i.a] & 255, tuple(regs), bytes(memory), steps, dsp, bytes(data_stack))
        elif i.op in (LOAD64, STORE64):
            addr = regs[i.a]
            if addr > MEMORY_SIZE - 8:
                return terminate("error", f"out-of-bounds memory access at {addr}")
            if i.op == LOAD64:
                regs[i.dst] = int.from_bytes(memory[addr:addr+8], "little")
            else:
                memory[addr:addr+8] = regs[i.b].to_bytes(8, "little")
        if next_pc < pc and i.op in (BR, BR_IF):
            if on_backward_branch is not None: on_backward_branch(pc, next_pc)
            if on_control_event is not None: on_control_event("backward", dsp, len(return_stack), pc, next_pc)
        pc = next_pc
