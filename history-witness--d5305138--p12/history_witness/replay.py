"""Certificate verification with a separate evaluator for every built-in.

No search, memo keys, component decomposition or search model transitions are used
for built-ins. Plugins use their own declared model semantics (not independent).
"""
from copy import deepcopy
from .history import parse_records, HistoryError, canonical, same


class WitnessError(ValueError):
    pass


def evaluate(name, state, op):
    """Independent direct sequential evaluator (single transition for built-ins)."""
    s, a, f = deepcopy(state), op.args, op.name
    if name == "cas-register":
        if f == "read":
            return s, deepcopy(s)
        if f == "write":
            return deepcopy(a["value"]), None
        ok = canonical(s) == canonical(a["expected"])
        return (deepcopy(a["value"]) if ok else s), ok
    if name == "keyed-register":
        if f == "write_many":
            for key, value in a["values"].items():
                s[key] = deepcopy(value)
            return s, None
        if f == "read_many":
            return s, {key: deepcopy(s.get(key)) for key in a["keys"]}
        key = a["key"]
        if f == "read":
            return s, deepcopy(s.get(key))
        if f == "write":
            s[key] = deepcopy(a["value"])
            return s, None
        ok = canonical(s.get(key)) == canonical(a["expected"])
        if ok:
            s[key] = deepcopy(a["value"])
        return s, ok
    if name == "queue":
        if f == "enqueue":
            s.append(deepcopy(a["value"]))
            return s, None
        if len(s) == 0:
            return s, {"empty": True}
        head = deepcopy(s[0])
        if f == "dequeue":
            del s[0]
        return s, {"empty": False, "value": head}
    if name == "set":
        if f == "snapshot":
            return s, deepcopy(s)
        index = next((i for i, x in enumerate(s) if canonical(x) == canonical(a["value"])), None)
        if f == "contains":
            return s, index is not None
        if f == "add":
            if index is None:
                s.append(deepcopy(a["value"]))
                s.sort(key=canonical)
            return s, index is None
        if index is not None:
            del s[index]
        return s, index is not None
    raise WitnessError(f"no independent evaluator for {name}")


def replay(witness, check_final=True):
    if type(witness) is not dict or witness.get("format") != "history-witness-certificate/v1":
        raise WitnessError("unsupported witness format")
    try:
        h = parse_records(witness["history"])
        if h.digest != witness["history_sha256"] or h.meta["model"] != witness["model"]:
            raise WitnessError("history digest/model mismatch")
        from .models import get_model
        model = get_model(h.meta["model"])
        state = model.initial(h.meta["initial"])
        for op in h.operations:
            model.validate(op)
        ops = {op.id: op for op in h.operations}
        order = witness["order"]
        if type(order) is not list or type(witness["dropped"]) is not list:
            raise WitnessError("order and dropped must be arrays")
        ids = [step["id"] for step in order]
        dropped = witness["dropped"]
        if len(set(ids)) != len(ids) or len(set(dropped)) != len(dropped):
            raise WitnessError("duplicate operation in witness")
        if set(ids) & set(dropped) or set(ids) | set(dropped) != set(ops):
            raise WitnessError("witness must cover every operation exactly once")
        if any(not ops[oid].pending for oid in dropped):
            raise WitnessError("cannot delete a completed operation")
        rank = {oid: i for i, oid in enumerate(ids)}
        for oid in ids:
            for aid in ids:
                if ops[aid].end is not None and ops[aid].end < ops[oid].call and rank[aid] >= rank[oid]:
                    raise WitnessError(f"real-time order violated: {aid} must precede {oid}")
        independent = h.meta["model"] in ("cas-register", "keyed-register", "queue", "set")
        for step in order:
            op = ops[step["id"]]
            completion = "inferred" if op.pending else op.status
            if step.get("completion") != completion:
                raise WitnessError(f"{op.id}: wrong completion classification")
            if op.status == "fail":
                new, actual = state, None
            elif independent:
                new, actual = evaluate(h.meta["model"], state, op)
            else:
                matches = [t for t in model.transitions(state, op) if same(t.result, step["result"])]
                # Plugin certificates must identify a next state to remove ambiguity.
                if "state" in step:
                    matches = [t for t in matches if same(t.state, step["state"])]
                if len(matches) != 1:
                    raise WitnessError(f"{op.id}: plugin needs one exact transition/state in certificate")
                new, actual = matches[0].state, matches[0].result
            if not same(actual, step["result"]) or (op.status == "ok" and not same(actual, op.result)):
                raise WitnessError(f"{op.id}: sequential result mismatch")
            if "state" in step and not same(new, step["state"]):
                raise WitnessError(f"{op.id}: state trace mismatch")
            state = new
        if check_final and not same(state, witness["final_state"]):
            raise WitnessError("final state mismatch")
        return {"valid": True, "steps": len(order), "dropped": len(dropped), "final_state": state,
                "history_sha256": h.digest, "independent_builtin_evaluator": independent}
    except (KeyError, TypeError, HistoryError) as exc:
        raise WitnessError(f"invalid witness: {exc}") from exc
