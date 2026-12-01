"""Independent certificate checker. Does not import or invoke the solver."""
from itertools import product


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_model(model, n):
    require(isinstance(model, list) and len(model) == n and
            all(type(value) is bool for value in model),
            f"model must contain exactly {n} Boolean values")


def true_under(clause, model):
    return any(model[abs(lit) - 1] == (lit > 0) for lit in clause)


def check(formula, certificate):
    require(isinstance(certificate, dict), "certificate must be a JSON object")
    require(certificate.get("format") == "clause-court/1", "unknown certificate format")
    require(certificate.get("sha256") == formula.digest, "certificate belongs to different input bytes")
    status = certificate.get("status")
    require(status in ("SAT", "UNSAT"), "status must be SAT or UNSAT")
    payload = {"model"} if status == "SAT" else {"core", "witnesses"}
    extra = set(certificate) - {"format", "sha256", "status"} - payload
    require(not extra, f"unexpected certificate fields: {sorted(extra)}")
    if status == "SAT":
        check_model(certificate.get("model"), formula.variables)
        for cid, clause in enumerate(formula.clauses, 1):
            require(true_under(clause, certificate["model"]), f"model falsifies clause {cid}")
        return f"Verified SAT: model satisfies all {len(formula.clauses)} clauses."

    core = certificate.get("core")
    require(isinstance(core, list) and bool(core), "core must be a nonempty list")
    require(all(type(i) is int and 1 <= i <= len(formula.clauses) for i in core),
            "core has an invalid clause ID")
    require(len(set(core)) == len(core), "duplicate core ID")
    witnesses = certificate.get("witnesses")
    require(isinstance(witnesses, list) and len(witnesses) == len(core),
            "expected one deletion witness per core clause")
    seen = set()
    for w in witnesses:
        require(isinstance(w, dict), "expected a witness object")
        extra = set(w) - {"removed", "model"}
        require(not extra, f"unexpected witness fields: {sorted(extra)}")
        removed = w.get("removed")
        require(type(removed) is int and removed in core and removed not in seen,
                "unexpected or repeated deletion witness ID")
        seen.add(removed)
        check_model(w.get("model"), formula.variables)
        for cid in core:
            require(true_under(formula.clauses[cid - 1], w["model"]) == (cid != removed),
                    f"deletion witness for {removed} disagrees with clause {cid}")

    # The witness rows establish necessity. A separate exhaustive check establishes conflict.
    selected = [formula.clauses[i - 1] for i in core]
    used = sorted({abs(lit) for clause in selected for lit in clause})
    values = [False] * formula.variables
    for row in product((False, True), repeat=len(used)):
        for index, bit in zip(used, row):
            values[index - 1] = bit
        if all(true_under(c, values) for c in selected):
            raise ValueError(f"claimed UNSAT core has a satisfying assignment {values}")
    return (f"Verified UNSAT: {len(core)} core clauses, {len(seen)} deletion witnesses, "
            f"{2 ** len(used)} assignments exhausted.")
