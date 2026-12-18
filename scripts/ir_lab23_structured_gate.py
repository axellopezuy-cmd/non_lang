"""Precommitted Lab23 structured corpus gate; execute oracle before native tests."""
from collections import Counter
from non_lang.ir import encode, run, DiagnosticOutcome, Instruction as I, BR, BR_IF, CALL, CONST, PUSH, POP, HALT
from scripts.ir_lab23_structured import structured

LIMITS = {
    "push_success": 170, "pop_success": 160, "both_success": 150,
    "backward": 60, "backward_live": 40, "call_ret_live": 40,
    "combined_live": 20, "distinct_shapes": 20, "distinct_bytes": 180,
}
INVALID = {"pop_empty", "push33", "call33", "ret_empty"}


def evaluate(cases):
    cases = list(cases)
    assert len(cases) == 200, f"structured count={len(cases)}, required=200"
    counts = Counter()
    shapes = Counter()
    serialized = set()
    invalid_seen = Counter()
    for name, program in cases:
        code = encode(program)
        serialized.add(code)
        stack_events = []
        control = []
        depth = [0]
        max_depth = [0]
        def stack(op, success):
            stack_events.append((op, success))
            if success:
                depth[0] += 1 if op == "push" else -1
                max_depth[0] = max(max_depth[0], depth[0])
            control.append((op, success, depth[0]))
        def event(kind, dsp, rsp, pc, target):
            control.append((kind, dsp // 8, rsp, pc, target))
        result = run(code, max_steps=1000, diagnostic=True,
                     on_stack_op=stack, on_control_event=event)
        push = ("push", True) in stack_events
        pop = ("pop", True) in stack_events
        back = any(e[0] == "backward" for e in control)
        back_live = any(e[0] == "backward" and e[1] > 0 for e in control)
        call_live = any(e[0] == "call" and e[1] > 0 for e in control)
        ret_live = any(e[0] == "ret" and e[1] > 0 for e in control)
        calls = call_live and ret_live
        for key, yes in (("push_success", push), ("pop_success", pop),
                         ("both_success", push and pop), ("backward", back),
                         ("backward_live", back_live), ("call_ret_live", calls),
                         ("combined_live", back_live and calls)):
            counts[key] += bool(yes)
        # Full opcode/target structure + observed control flow, including
        # iteration count and depth. Registers/constants are excluded.
        skeleton = tuple((i.op, i.imm if i.op in (BR, BR_IF, CALL) else None)
                         for i in program)
        outcome = ("error" if isinstance(result, DiagnosticOutcome) and result.kind == "error"
                   else "budget" if isinstance(result, DiagnosticOutcome) else "halt")
        shape = (skeleton, tuple(control), max_depth[0], outcome)
        shapes[shape] += 1
        index = int(name.rsplit("-", 1)[-1])
        if index % 40 < 4:
            category = ("pop_empty", "push33", "call33", "ret_empty")[index % 40]
            assert outcome == "error", (name, outcome)
            invalid_seen[category] += 1
        else:
            assert outcome == "halt", (name, outcome)
    counts["distinct_shapes"] = len(shapes)
    counts["distinct_bytes"] = len(serialized)
    counts["max_shape_frequency"] = max(shapes.values())
    counts["invalid"] = sum(invalid_seen.values())
    print("structured coverage:", " ".join(f"{k}={counts[k]}/200" for k in LIMITS))
    print("structured diversity:", f"max_shape_frequency={counts['max_shape_frequency']}/200",
          f"invalid={counts['invalid']}/200", f"invalid_classes={dict(invalid_seen)}", flush=True)
    for key, minimum in LIMITS.items():
        assert counts[key] >= minimum, f"structured {key}={counts[key]}/200 below {minimum}/200"
    assert counts["max_shape_frequency"] <= 40, (
        f"structured max_shape_frequency={counts['max_shape_frequency']}/200 exceeds 40/200")
    assert 10 <= counts["invalid"] <= 20, f"structured invalid={counts['invalid']}/200 outside 10..20"
    assert set(invalid_seen) == INVALID, f"structured invalid classes={dict(invalid_seen)}"
    return cases


def negative_control(seed=20261217):
    """Deliberately destroy taken-loop coverage; the gate MUST reject it."""
    original = list(structured(seed=seed))
    damaged = []
    changed = 0
    for name, program in original:
        index = int(name.rsplit("-", 1)[-1])
        if index % 40 >= 4 and changed < 150:
            program = [I(CONST, dst=0, imm=index + 1), I(PUSH, a=0),
                       I(POP, dst=1), I(HALT, a=1)]
            changed += 1
        damaged.append((name, program))
    assert changed == 150
    try:
        evaluate(damaged)
    except AssertionError as exc:
        message = str(exc)
        assert message.startswith("structured backward="), (
            f"negative control failed for unexpected reason: {message}")
        print(f"PASS negative-control: gate rejected reduced loop coverage: {message}", flush=True)
    else:
        raise AssertionError("negative control FAILED: gate accepted reduced loop coverage")


if __name__ == "__main__":
    negative_control()
    evaluate(structured())
