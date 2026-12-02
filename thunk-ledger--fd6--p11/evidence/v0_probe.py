"""V0 feasibility probe: separate sharing from evaluation of a live thunk."""
import json


class Cycle(Exception):
    pass


def experiment(share, recursive):
    state = "suspended"
    evaluations = 0
    value = None

    def force():
        nonlocal state, evaluations, value
        if state == "evaluating":
            raise Cycle
        if state == "evaluated":
            return value
        state = "evaluating"
        evaluations += 1
        value = force() if recursive else 7
        state = "evaluated" if share else "suspended"
        return value

    try:
        answer = force() + force()
    except Cycle:
        answer = "cycle"
    return {"share": share, "recursive": recursive, "answer": answer, "starts": evaluations}


rows = [experiment(share, recursive) for recursive in (False, True) for share in (True, False)]
assert [(row["answer"], row["starts"]) for row in rows] == [(14, 1), (14, 2), ("cycle", 1), ("cycle", 1)]
print(json.dumps(rows, indent=2))
