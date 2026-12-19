"""Shared differential wire format for the IR native backends.

Legacy cases keep the Lab 21/22 protocol. Lab 23 programs add all 256
data-stack bytes and the byte-offset dsp, derived from the reference outcome.
Both ARM64 and x86-64 differential runners use these exact functions.
"""
from non_lang.ir import DiagnosticOutcome


def expected_native_bytes(outcome, *, data_stack=False):
    registers = b"".join(r.to_bytes(8, "little") for r in outcome.registers)
    if isinstance(outcome, DiagnosticOutcome):
        payload = b"NLIRDG01" + registers + outcome.memory
        payload += outcome.steps.to_bytes(8, "little")
        if data_stack:
            payload += outcome.data_stack + outcome.dsp.to_bytes(8, "little")
        return payload
    payload = registers + outcome.memory
    if data_stack:
        payload = outcome.data_stack + outcome.dsp.to_bytes(8, "little") + payload
    return payload


def expected_native_exit(outcome):
    if isinstance(outcome, DiagnosticOutcome):
        if outcome.kind == "invalid_input":
            return 202
        return 201 if outcome.kind == "budget_exhausted" else 200
    return 0
