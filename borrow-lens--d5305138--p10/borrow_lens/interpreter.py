"""Independent concrete interpreter and witness verifier.

This module deliberately does NOT import analysis.py. Its lifetime oracle is
graph reachability (use before a definition), not the static fixed-point code.
"""
from __future__ import annotations

from itertools import product

from .model import InputError, Program


class FutureUse:
    def __init__(self, program):
        self.program, self.cache = program, {}

    def live(self, pc, reference):
        key = (pc, reference)
        if key in self.cache:
            return self.cache[key]
        pending, visited = [pc], set()
        while pending:
            point = pending.pop()
            if point in visited:
                continue
            visited.add(point)
            statement = self.program.instructions[point]
            # Read precedes kill for explicit drop(ref).
            if statement.op in ("use", "write", "drop") and statement.args[0] == reference:
                self.cache[key] = True
                return True
            if statement.op == "borrow" and statement.args[0] == reference:
                continue
            pending.extend(self.program.successors[point])
        self.cache[key] = False
        return False


class Fault(Exception):
    def __init__(self, code, subject, message, loan=None):
        self.data = {"code": code, "subject": subject, "message": message, "loan": loan}


def _snapshot(owners, refs, booleans):
    return {"owners": dict(sorted(owners.items())), "references": dict(sorted(refs.items())),
            "booleans": dict(sorted(booleans.items()))}


def run_input(program: Program, inputs, mode="nll", max_steps=10000, max_states=100000,
              future_use=None):
    """Run one complete immutable input assignment, stopping at its first error."""
    if mode not in {"nll", "lexical"}:
        raise ValueError("lifetime mode must be nll or lexical")
    if max_steps < 1 or max_states < 1:
        raise ValueError("execution budgets must be positive")
    if set(inputs) != set(program.inputs) or any(type(v) is not bool for v in inputs.values()):
        raise ValueError("execution requires exactly one boolean for every input")
    oracle = future_use or FutureUse(program)
    owners = dict.fromkeys(program.owners, "uninitialized")
    refs = dict.fromkeys(program.references, "uninitialized")
    booleans = {**program.booleans, **inputs}
    pc, seen, trace = program.entry, {}, []

    def owner_available(name, reference=None, loan=None):
        if owners[name] != "alive":
            if reference:
                raise Fault("BL006", reference, f"reference '{reference}' targets {owners[name]} owner '{name}'", loan)
            raise Fault("BL001", name, f"owner '{name}' is {owners[name]}")

    def free_destination(name):
        if owners[name] == "alive":
            raise Fault("BL003", name, f"destination '{name}' already owns a resource")

    def reference_binding(name):
        binding = refs[name]
        if not isinstance(binding, int):
            raise Fault("BL002", name, f"reference '{name}' is {binding}")
        return binding, program.instructions[binding]

    def ensure_access(place, exclusive, subject, exclude_ref=None, own_loan=None):
        active = []
        for reference, binding in refs.items():
            if reference == exclude_ref or not isinstance(binding, int):
                continue
            if mode == "lexical" or oracle.live(pc, reference):
                active.append(binding)
        for binding in sorted(set(active)):
            loan = program.instructions[binding]
            if binding == own_loan or loan.args[2] != place:
                continue
            if exclusive or loan.args[1] == "mutable":
                raise Fault("BL004", subject,
                            f"access to '{subject}' conflicts with {loan.args[1]} loan L{binding}", binding)

    while True:
        state_key = (pc, tuple(sorted(owners.items())), tuple(sorted(refs.items())),
                     tuple(sorted(booleans.items())))
        if state_key in seen:
            return {"outcome": "cycle", "trace": trace, "steps": len(trace),
                    "cycle_start": seen[state_key], "complete": True}
        if len(trace) >= max_steps or len(trace) >= max_states:
            return {"outcome": "budget", "trace": trace, "steps": len(trace), "complete": False,
                    "reason": "max_steps" if len(trace) >= max_steps else "max_states",
                    "next_node": pc}
        seen[state_key] = len(trace)
        statement = program.instructions[pc]
        op, args = statement.op, statement.args
        step = {"step": len(trace), "node": pc, "span": statement.span.as_dict(),
                "instruction": statement.text, "before": _snapshot(owners, refs, booleans)}
        trace.append(step)
        try:
            if op == "new":
                free_destination(args[0])
                ensure_access(args[0], True, args[0])
                owners[args[0]] = "alive"
            elif op == "move":
                target, source = args
                if target == source:
                    raise Fault("BL007", source, "self move is not allowed")
                owner_available(source)
                free_destination(target)
                ensure_access(source, True, source)
                ensure_access(target, True, target)
                owners[source], owners[target] = "moved", "alive"
            elif op == "borrow":
                reference, kind, place = args
                owner_available(place)
                # Rebinding explicitly releases the old binding for this IR.
                ensure_access(place, kind == "mutable", place, exclude_ref=reference)
                refs[reference] = pc
            elif op in ("use", "write", "drop"):
                name = args[0]
                if name in owners:
                    owner_available(name)
                    ensure_access(name, op != "use", name)
                    if op == "drop":
                        owners[name] = "dropped"
                else:
                    binding, loan = reference_binding(name)
                    if op == "drop":
                        refs[name] = "dropped"
                    else:
                        owner_available(loan.args[2], name, binding)
                        if op == "write" and loan.args[1] != "mutable":
                            raise Fault("BL005", name, f"reference '{name}' is shared and read-only", binding)
                        ensure_access(loan.args[2], loan.args[1] == "mutable", name, own_loan=binding)
            elif op == "set":
                target, expression = args
                operand = expression.lstrip("!")
                value = operand == "true" if operand in ("true", "false") else booleans[operand]
                booleans[target] = not value if expression.startswith("!") else value
            step["after"] = _snapshot(owners, refs, booleans)
        except Fault as failure:
            failure.data.update({"node": pc, "file": program.filename, "span": statement.span.as_dict()})
            step["error"] = failure.data
            return {"outcome": "error", "trace": trace, "steps": len(trace),
                    "diagnostic": failure.data, "complete": True}
        if op == "return":
            return {"outcome": "return", "trace": trace, "steps": len(trace), "complete": True}
        if op == "branch":
            choice = 0 if booleans[args[0]] else 1
            step["branch_taken"] = bool(booleans[args[0]])
            pc = program.successors[pc][choice]
        else:
            pc = program.successors[pc][0]


def explore(program, mode="nll", fixed_inputs=None, max_steps=10000, max_states=100000,
            max_witnesses=32):
    fixed_inputs = dict(fixed_inputs or {})
    unknown = set(fixed_inputs) - set(program.inputs)
    if unknown:
        raise InputError(f"unknown input bindings: {', '.join(sorted(unknown))}", program.filename)
    if any(type(v) is not bool for v in fixed_inputs.values()):
        raise ValueError("input bindings must be booleans")
    if min(max_steps, max_states, max_witnesses) < 1:
        raise ValueError("budgets must be positive")
    remaining = [name for name in program.inputs if name not in fixed_inputs]
    total_assignments = 2 ** len(remaining)
    outcomes, witnesses, confirmed_keys = [], [], set()
    states, errors, complete, truncations, cycles = 0, 0, True, [], 0
    future_use = FutureUse(program)
    for values in product((False, True), repeat=len(remaining)):
        if states >= max_states:
            complete = False
            truncations.append("max_states: remaining input assignments were not explored")
            break
        assignment = dict(sorted({**fixed_inputs, **dict(zip(remaining, values))}.items()))
        result = run_input(program, assignment, mode, max_steps, max_states - states, future_use)
        states += result["steps"]
        outcome = {"inputs": assignment, "outcome": result["outcome"], "steps": result["steps"]}
        if result["outcome"] == "cycle":
            cycles += 1
            outcome["cycle_start"] = result["cycle_start"]
        if not result["complete"]:
            complete = False
            outcome["reason"] = result["reason"]
            outcome["next_node"] = result["next_node"]
            truncations.append(result["reason"])
        if result["outcome"] == "error":
            errors += 1
            diagnostic = result["diagnostic"]
            key = tuple(diagnostic[k] for k in ("node", "code", "subject", "loan"))
            outcome["diagnostic"] = diagnostic
            # Prefer distinct first-error witnesses; aggregate counts retain every input result.
            if key not in confirmed_keys and len(witnesses) < max_witnesses:
                witness = {"schema": "borrow-lens-witness/v1", "id": f"W{len(witnesses) + 1:03d}",
                           "source_sha256": program.sha256, "source_name": program.filename,
                           "lifetime_mode": mode, "inputs": assignment,
                           "node_path": [step["node"] for step in result["trace"]],
                           "diagnostic": diagnostic, "trace": result["trace"]}
                witnesses.append(witness)
                confirmed_keys.add(key)
        outcomes.append(outcome)
    return {"complete": complete and len(outcomes) == total_assignments,
            "scope": "all_boolean_inputs" if not fixed_inputs else "specified_input_slice",
            "fixed_inputs": fixed_inputs, "input_assignments_total": total_assignments,
            "input_assignments_checked": len(outcomes), "states_executed": states,
            "error_inputs": errors, "closed_cycles": cycles,
            "budgets": {"max_steps_per_input": max_steps, "max_states_total": max_states,
                        "max_saved_witnesses": max_witnesses},
            "truncations": sorted(set(truncations)), "outcomes": outcomes, "witnesses": witnesses,
            "interpretation": "Each input stops at its first error. Closed cycles prove safety only in this finite IR, not termination."}


def replay(program, witness):
    """Re-execute untrusted saved evidence; return only a freshly computed trace."""
    if not isinstance(witness, dict) or witness.get("schema") != "borrow-lens-witness/v1":
        raise InputError("not a borrow-lens-witness/v1 document", program.filename)
    if witness.get("source_sha256") != program.sha256:
        raise InputError("witness source hash differs; analyze the edited source again", program.filename)
    mode, inputs, path, expected = (witness.get(k) for k in
                                    ("lifetime_mode", "inputs", "node_path", "diagnostic"))
    if not isinstance(mode, str) or mode not in {"nll", "lexical"} or not isinstance(inputs, dict):
        raise InputError("invalid witness mode or input assignment", program.filename)
    if not isinstance(path, list) or not path or len(path) > 1_000_000 or any(type(n) is not int for n in path):
        raise InputError("invalid witness node path", program.filename)
    if not isinstance(expected, dict):
        raise InputError("missing witness diagnostic", program.filename)
    try:
        result = run_input(program, inputs, mode, len(path) + 1, len(path) + 1)
    except ValueError as error:
        raise InputError(str(error), program.filename) from error
    actual_path = [step["node"] for step in result["trace"]]
    keys = ("node", "code", "subject", "loan")
    if (result["outcome"] != "error" or actual_path != path or
            any(result["diagnostic"].get(k) != expected.get(k) for k in keys)):
        raise InputError("witness does not replay: path or first error differs", program.filename)
    return {"schema": "borrow-lens-replay/v1", "verified": True,
            "source_sha256": program.sha256, "lifetime_mode": mode, "inputs": inputs,
            "node_path": actual_path, "diagnostic": result["diagnostic"], "trace": result["trace"]}
