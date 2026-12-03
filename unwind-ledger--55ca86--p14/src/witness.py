"""Solve a reported path's scalar/exception inputs, then replay independently."""
from collections import Counter

from .checker import verify
from .machine import run


def derive(p, path, last_edge):
    """Interpret only scalar expressions and attempt numbers on this *one* route.

    coin expressions have a single consumer: UL1 lacks instructions that copy
    a boolean. Integer expressions are concrete constants or read ordinals.
    """
    stack, bits, failures = [], [], {}
    attempts = Counter()
    for index, node in enumerate(path):
        pc = node["pc"]
        op, *args = p.code[pc]
        edge = path[index + 1]["via"] if index + 1 < len(path) else last_edge
        if edge is None:
            break   # Only the frame before the endpoint is constrained.
        if op in ("read", "call"):
            name = "read" if op == "read" else args[0]
            attempts[name] += 1
            if edge.startswith(("catch:", "escape:")):
                failures[(name, attempts[name])] = edge.split(":", 1)[1]
            elif op == "read":
                stack.append(attempts[name])
        elif op == "coin":
            stack.append(("coin", len(bits)))
            bits.append("0")
        elif op == "push":
            stack.append(args[0])
        elif op == "drop":
            stack.pop()
        elif op == "nonzero":
            stack.append(stack.pop() != 0)
        elif op == "branch":
            value = stack.pop()
            wanted = edge == "taken"
            if isinstance(value, tuple):
                bits[value[1]] = str(int(wanted))
            elif value != wanted:
                return None, {"pc": pc, "line": p.lines[pc], "required": wanted, "computed": value}
        if edge.startswith("catch:"):
            stack = [edge.split(":", 1)[1]]
    return ("".join(bits), failures), None


def concrete_frame(step):
    names = {bool: "bool", int: "int", str: "error"}
    return {"stack": [names[type(x)] for x in step["stack"]], "owned": sorted(step["slots"])}


def replay_path(p, source, path, frame, diagnosis, steps, role):
    code = diagnosis["code"]
    result = {"role": role, "endpoint": path[-1]["pc"], "path_length": len(path)}
    if len(path) > steps:
        return dict(result, outcome="budget-unobserved", step_budget=steps)
    edge = None
    if code != "join":
        edge = diagnosis.get("edge")
        if "exception" in diagnosis:
            edge = "escape:" + diagnosis["exception"]
    inputs, conflict = derive(p, path, edge)
    if conflict:
        return dict(result, outcome="infeasible-path", branch_conflict=conflict)
    bits, failures = inputs
    execution = run(p, bits, failures, steps)
    prefix = execution["trace"][:len(path)]
    observed = [(s["pc"], s["via"]) for s in prefix]
    expected = [(n["pc"], n["via"]) for n in path]
    expected_frame = {"stack": list(frame["stack"]), "owned": frame["owned"]}
    confirmed = observed == expected and concrete_frame(prefix[-1]) == expected_frame
    if code != "join":
        expected_reason = diagnosis["exception"] if code == "effect" else code
        confirmed &= execution["status"] == "fault" and execution["reason"] == expected_reason
        confirmed &= len(execution["trace"]) == len(path)
    flags = []
    if bits:
        flags.extend(["--choices", bits])
    for (name, attempt), kind in failures.items():
        flags.extend(["--fail-at", f"{name}#{attempt}:{kind}"])
    confirmed &= all(s["outcome"] == "hit" for s in execution["selectors"])
    if confirmed:
        verdict = "replayed"
    elif execution["status"] == "step-limit":
        verdict = "budget-unobserved"
    else:
        verdict = "unconfirmed"
    return dict(result, outcome=verdict, replay=["python3", "ledger.py", "run", source, *flags,
                                                "--steps", str(steps)],
                observed_prefix=observed, observed_frame=concrete_frame(prefix[-1]),
                run_status=execution["status"], run_reason=execution["reason"],
                releases=execution["releases"], selectors=execution["selectors"])


def witnesses(p, source, steps):
    checked = verify(p)
    if checked["accepted"]:
        return {"accepted": True, "witnesses": []}
    d = checked["diagnostic"]
    if d["code"] == "join":
        paths = [(d[key + "_path"], d[key], key + "-incoming-frame") for key in ("first", "second")]
    else:
        paths = [(d["path"], d["incoming"], "runtime-fault")]
    return {"accepted": False, "diagnostic": d,
            "witnesses": [replay_path(p, source, path, frame, d, steps, role)
                          for path, frame, role in paths]}
