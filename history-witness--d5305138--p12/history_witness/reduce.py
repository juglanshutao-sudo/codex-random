"""Deletion-only reduction with conservative, explicitly qualified minimality."""
from time import monotonic
from .search import check, Limits
from .history import HistoryError


def minimize(history, limits=None, max_checks=200, total_seconds=30, checker=check):
    limits = limits or Limits()
    limits.validate()
    if type(max_checks) is not int or max_checks < 1:
        raise HistoryError("max_checks must be a positive integer")
    if not isinstance(total_seconds, (int, float)) or not 0 < total_seconds < float("inf"):
        raise HistoryError("reduction total_seconds must be positive and finite")
    start = monotonic()
    calls = 0
    evidence = []

    def run(h):
        nonlocal calls
        remaining = total_seconds - (monotonic() - start)
        if calls >= max_checks or remaining <= 0:
            return {"status": "unknown", "reason": "reduction_budget"}
        calls += 1
        cap = Limits(limits.states, limits.steps, min(limits.seconds, remaining))
        return checker(h, cap)

    first = run(history)
    if first["status"] != "nonlinearizable":
        return {"status": first["status"], "reason": "requires_proven_failure", "checks": calls,
                "minimality": "not_attempted", "analysis": first}, history
    current = history
    # Restart after every accepted deletion: validity is not monotonic under deletion.
    while True:
        changed, all_decided = False, True
        for op in current.operations:
            candidate = current.subset(o.id for o in current.operations if o.id != op.id)
            result = run(candidate)
            evidence.append({"removed": op.id, "from_operations": len(current.operations),
                             "status": result["status"], "reason": result["reason"]})
            if result["status"] == "nonlinearizable":
                current = candidate
                changed = True
                break
            if result["status"] == "unknown":
                all_decided = False
            if calls >= max_checks or monotonic() - start >= total_seconds:
                all_decided = False
                break
        if not changed:
            break
    return {"status": "nonlinearizable", "reason": "deletion_reduction", "checks": calls,
            "minimality": "one_minimal" if all_decided else "incomplete",
            "original_operations": len(history.operations), "operations": len(current.operations),
            "original_sha256": history.digest, "reduced_sha256": current.digest,
            "retained_ids": [op.id for op in current.operations], "trials": evidence,
            "elapsed_seconds": round(monotonic() - start, 6)}, current
