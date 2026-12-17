"""Independent x86-64 ADD reference semantics for the supported instruction.

Models all six arithmetic flags; used as a correctness oracle, not as a
replacement for emitting native target instructions.
"""
MASK64 = (1 << 64) - 1

def add_rax_imm8(rax: int, immediate: int) -> dict[str, int | bool]:
    if not 0 <= rax <= MASK64:
        raise ValueError("RAX must be an unsigned 64-bit value")
    if not -128 <= immediate <= 127:
        raise ValueError("immediate must fit signed 8 bits")
    operand = immediate & MASK64  # x86-64 sign extends imm8 to 64 bits
    result = (rax + operand) & MASK64
    return {
        "rax": result,
        "CF": (rax + operand) > MASK64,
        "PF": (result & 0xff).bit_count() % 2 == 0,
        "AF": bool((rax ^ operand ^ result) & 0x10),
        "ZF": result == 0,
        "SF": bool(result & (1 << 63)),
        "OF": bool((~(rax ^ operand) & (rax ^ result)) & (1 << 63)),
    }

def aarch64_adds_model(x0: int, immediate: int) -> dict[str, int | bool]:
    """Independent model of AArch64 ADDS X0, X0, #imm12 (no shift)."""
    if not 0 <= x0 <= MASK64 or not 0 <= immediate <= 4095:
        raise ValueError("invalid operand")
    wide = x0 + immediate
    result = wide & MASK64
    signed_x = x0 if x0 < (1 << 63) else x0 - (1 << 64)
    signed_result = signed_x + immediate
    return {
        "x0": result,
        "N": bool(result >> 63),
        "Z": result == 0,
        "C": wide > MASK64,
        "V": not (-(1 << 63) <= signed_result < (1 << 63)),
    }
