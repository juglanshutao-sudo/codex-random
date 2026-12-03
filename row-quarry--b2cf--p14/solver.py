"""Ordered-interval rows. API indexes are zero based; pitch classes start at C=0."""
from collections.abc import Mapping

GROUPS = {"none": ("P",), "T": ("P",), "TI": ("P", "I"),
          "TR": ("P", "R"), "full": ("P", "I", "R", "RI")}


def intervals(row):
    n = len(row)
    return [(b-a) % n for a, b in zip(row, row[1:])]


def form(row, kind, anchor):
    """Zero-centered labels: anchor is the first (P/I) or last (R/RI) pitch."""
    if kind not in GROUPS["full"]:
        raise ValueError("form must be P, I, R or RI")
    n = len(row)
    sign = -1 if "I" in kind else 1
    result = tuple((anchor + sign * (p - row[0])) % n for p in row)
    return result[::-1] if "R" in kind else result


def shapes(row, group):
    if group == "none":
        return {tuple(row)}
    versions = (form(row, kind, 0) for kind in GROUPS[group])
    return {tuple((p-r[0]) % len(r) for p in r) for r in versions}


def orbit_key(row, group):
    return min(shapes(row, group))


def integer(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{label} must be an integer in {low}..{high}")
    return value


def solve(n, notes, steps, group="full", limit=8, budget=500000):
    integer(n, 2, 12, "modulus")
    integer(limit, 1, 100000, "limit")
    integer(budget, 1, 100000000, "budget")
    if group not in GROUPS:
        raise ValueError(f"group must be one of {', '.join(GROUPS)}")
    for locks, size, minimum, name in ((notes, n, 0, "note"), (steps, n-1, 1, "step")):
        if not isinstance(locks, Mapping):
            raise ValueError(f"{name} locks must map positions to values")
        for pos, value in locks.items():
            integer(pos, 0, size-1, name+" position")
            integer(value, minimum, n-1, name)
    candidates = []
    seen = set()
    result = dict(status="exhausted", prefix_nodes=0, raw_witnesses=0,
                  group=group, limit=limit, budget=budget, candidates=candidates)
    endpoint = n * (n-1) // 2 % n
    note_owner = {v: k for k,v in notes.items()}
    step_owner = {v: k for k,v in steps.items()}
    if len(notes) != len(note_owner) or len(steps) != len(step_owner):
        result["proof"] = "two positions reserve the same pitch or interval"
        return result
    if endpoint == 0 or (0 in notes and n-1 in notes and (notes[n-1]-notes[0]) % n != endpoint):
        result["proof"] = "the sum of all directed intervals fixes the endpoint"
        return result
    for i, delta in steps.items():
        if i in notes and i+1 in notes and (notes[i+1]-notes[i]) % n != delta:
            result["proof"] = "a fixed interval disagrees with its two fixed notes"
            return result

    row = []

    def visit(used_note, used_step):
        if result["prefix_nodes"] == budget:
            result["status"] = "node_budget"
            return
        result["prefix_nodes"] += 1
        i = len(row)
        if i == n:
            result["raw_witnesses"] += 1
            shape_set = shapes(row, group)
            key = min(shape_set)
            if key not in seen:
                seen.add(key)
                candidates.append(dict(row=row.copy(), intervals=intervals(row), class_key=list(key),
                                       orbit_size=len(shape_set)*(1 if group=="none" else n)))
                if len(candidates) == limit:
                    result["status"] = "quota"
            return
        if i in notes:
            allowed = (notes[i],)
        elif i == 0 and n-1 in notes:
            allowed = ((notes[n-1]-endpoint) % n,)
        elif i-1 in steps:
            allowed = ((row[-1]+steps[i-1]) % n,)
        elif i == n-1:
            allowed = ((row[0]+endpoint) % n,)
        else:
            allowed = range(n)
        for p in allowed:
            bit = 1 << p
            if used_note & bit or note_owner.get(p, i) != i:
                continue
            delta_bit = 0
            if i:
                if (p == (row[0]+endpoint)%n) != (i == n-1):
                    continue
                delta = (p-row[-1]) % n
                delta_bit = 1 << delta
                if used_step & delta_bit or step_owner.get(delta, i-1) != i-1 or steps.get(i-1, delta) != delta:
                    continue
            row.append(p)
            visit(used_note | bit, used_step | delta_bit)
            row.pop()
            if result["status"] != "exhausted":
                return

    visit(0, 0)
    return result
