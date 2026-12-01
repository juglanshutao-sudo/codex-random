"""Deterministic point-key snapshot isolation. Input is validated by the CLI."""

import operator
from dataclasses import dataclass, field
from itertools import permutations

from dependencies import explain


COMPARE = {"==": operator.eq, "!=": operator.ne, "<": operator.lt, "<=": operator.le,
           ">": operator.gt, ">=": operator.ge}


@dataclass
class Session:
    snapshot: int
    pc: int = 0
    locals: dict = field(default_factory=dict)
    pending: dict = field(default_factory=dict)
    observed: list = field(default_factory=list)
    status: str = "open"


def invariant(rule, state):
    terms = {key: state[key] for key in rule["sum"]}
    total = sum(terms.values())
    return {"terms": terms, "sum": total, "minimum": rule["at_least"],
            "holds": total >= rule["at_least"]}


def execute(case, schedule):
    """Execute complete, lifecycle-validated schedules (or a serial projection)."""
    history = {k: [{"version": 0, "writer": None, "value": v}]
               for k, v in case["initial"].items()}
    sessions, trace = {}, []
    clock = 0
    for step, (name, action) in enumerate(schedule, 1):
        event = {"step": step, "tx": name, "action": action}
        trace.append(event)
        if action == "begin":
            sessions[name] = Session(clock)
            event["snapshot"] = clock
            continue
        tx = sessions[name]
        if action == "next":
            op = case["transactions"][name][tx.pc]
            tx.pc += 1
            event["instruction"] = tx.pc
            if "read" in op:
                key = op["read"]
                if key in tx.pending:
                    source = {"source": "own_buffer", "writer": name, "value": tx.pending[key]}
                else:
                    record = next(v for v in reversed(history[key]) if v["version"] <= tx.snapshot)
                    source = {"source": "committed", **record}
                tx.locals[op["as"]] = source["value"]
                event.update(read=key, binding=op["as"], **source)
                tx.observed.append(["read", key, source["value"]])
            else:
                key = op["write"]
                take = True
                if "when" in op:
                    var, cmp, literal = op["when"]
                    actual = tx.locals[var]
                    take = COMPARE[cmp](actual, literal)
                    event["guard"] = {"register": var, "actual": actual, "op": cmp, "literal": literal}
                value = op["value"] if "value" in op else tx.locals[op["from"]]
                event.update(write=key, value=value, buffered=take)
                tx.observed.append(["write", key, value if take else None])
                if take:
                    tx.pending[key] = value
        elif action == "abort":
            tx.status = "aborted"
            event.update(status=tx.status, reason="explicit", discarded=dict(tx.pending))
        else:
            conflicts = {k: history[k][-1] for k in tx.pending
                         if history[k][-1]["version"] > tx.snapshot}
            if conflicts:
                tx.status = "aborted"
                event.update(status=tx.status, reason="write_conflict", snapshot=tx.snapshot,
                             conflicts=conflicts, discarded=dict(tx.pending))
                continue
            tx.status = "committed"
            clock += 1
            for key, value in tx.pending.items():
                history[key].append({"version": clock, "writer": name, "value": value})
            event.update(status=tx.status, version=clock, writes=dict(tx.pending))
            state = {k: versions[-1]["value"] for k, versions in history.items()}
            event["invariant"] = invariant(case["invariant"], state)
    final = {k: versions[-1]["value"] for k, versions in history.items()}
    return {"trace": trace, "versions": history, "final": final,
            "initial_invariant": invariant(case["invariant"], case["initial"]),
            "invariant": invariant(case["invariant"], final),
            "status": {n: tx.status for n, tx in sessions.items()},
            "observations": {n: tx.observed for n, tx in sessions.items() if tx.status == "committed"}}


def analyze(case):
    run = execute(case, case["schedule"])
    serial = []
    for order in permutations(sorted(run["observations"])):
        schedule = []
        for name in order:
            acts = ["begin"] + ["next"] * len(case["transactions"][name]) + ["commit"]
            schedule.extend((name, action) for action in acts)
        other = execute(case, schedule)
        commits = [{key: e[key] for key in ("step", "tx", "version", "writes", "invariant")}
                   for e in other["trace"] if e.get("status") == "committed"]
        serial.append({"initial_invariant": other["initial_invariant"], "commits": commits,
                       "final_invariant": other["invariant"], "order": list(order), "final": other["final"], "invariant": other["invariant"],
                       "observations": other["observations"],
                       "matches_final": other["final"] == run["final"],
                       "matches_observations": other["observations"] == run["observations"]})
    matches = [s["order"] for s in serial if s["matches_final"] and s["matches_observations"]]
    return {**run, "serial": serial, "matching_serial_orders": matches,
            "version_order": explain(run, (s["order"] for s in serial))}
