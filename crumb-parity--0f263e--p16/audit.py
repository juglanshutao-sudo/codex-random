"""Replay recorded decisions and check geometric and utility invariants independently.

This module never invokes the allocator. Its valuation oracle computes differences of
cumulative integrals. It validates cut equations and local leftmostness at the
claimed marks rather than generating cuts by the allocator's inverse walk.
"""
from fractions import Fraction
from model import PEOPLE, exact


def demand(condition, message):
    if not condition:
        raise ValueError(message)


def audit(cake, cert):
    keys = {"format", "profile_sha256", "events", "allocation", "values"}
    demand(isinstance(cert, dict) and set(cert) == keys and cert["format"] == "crumb-parity/1", "unknown certificate format")
    demand(cert["profile_sha256"] == cake.digest(), "certificate does not match input profile")
    demand(isinstance(cert["events"], list), "events must be a list")
    log = iter(cert["events"])
    parts = {}
    assigned = {p: [] for p in PEOPLE}

    def cumulative(who, x):
        return sum(d * (min(x, r) - l) for l, r, d in zip(cake.grid, cake.grid[1:], cake.densities[who]) if l < x)

    def cost(who, ab):
        l, r = ab
        return cumulative(who, r) - cumulative(who, l)

    def event(op):
        e = next(log, None)
        demand(isinstance(e, dict) and e.get("op") == op, "missing or unexpected event: expected " + op)
        return e

    def validate_mark(who, ab, target, x):
        l, r = ab
        demand(l <= x <= r and cost(who, (l, x)) == target, f"{who}: mark misses target")
        left_positive = any(a < x <= b and d > 0 for a, b, d in zip(cake.grid, cake.grid[1:], cake.densities[who]))
        demand((x == l if target == 0 else left_positive), f"{who}: mark is not the leftmost solution")

    def check_thirds(who, phase, span):
        e = event("thirds")
        ids = [phase[0].upper() + str(j) for j in (1, 2, 3)]
        goal = cost(who, span) / 3
        demand(isinstance(e.get("cuts"), list) and len(e["cuts"]) == 2, "two cut coordinates required")
        cuts = list(map(exact, e["cuts"]))
        l, r = span
        for j, x in enumerate(cuts, 1):
            if goal:
                validate_mark(who, span, goal * j, x)
            else:
                demand(x == l + (r-l) * j / 3, "zero-mass interval must be split geometrically")
        demand(e == {"op": "thirds", "phase": phase, "actor": who, "span": list(map(str, span)),
                     "target": str(goal), "cuts": list(map(str, cuts)), "ids": ids}, "thirds metadata mismatch")
        ab = [l, *cuts, r]
        parts.update(zip(ids, zip(ab, ab[1:])))
        return ids

    def scores(who, pool):
        vals = {k: cost(who, parts[k]) for k in pool}
        best = [k for k in pool if vals[k] == max(vals.values())]
        return {k: str(v) for k, v in vals.items()}, best

    def check_take(who, phase, pool, mandatory=None):
        e = event("take")
        vals, best = scores(who, pool)
        preferred = next(phase[0].upper() + str(i) for i in cake.ranks[who][phase] if phase[0].upper() + str(i) in best)
        chosen = mandatory or preferred
        rule = "mandatory" if mandatory else ("remainder" if len(pool) == 1 else "favorite")
        demand(chosen in best, f"{who}: mandatory piece is not maximal")
        demand(e == {"op": "take", "phase": phase, "actor": who, "rule": rule,
                     "values": vals, "maximizers": best, "piece": chosen}, f"{phase}/{who}: illegal selection or value record")
        assigned[who].append(chosen)
        pool.remove(chosen)
        return chosen

    mains = check_thirds("A", "main", (Fraction(0), Fraction(1)))
    t = event("trim")
    vals, best = scores("B", mains)
    trimmed = target = cut_text = None
    if len(best) == 1:
        trimmed = best[0]
        target = str(max(exact(v) for k, v in vals.items() if k != trimmed))
        x = exact(t.get("cut"))
        cut_text = str(x)
        l, r = parts[trimmed]
        validate_mark("B", (l, r), exact(target), x)
        tail = (x, r)
        parts[trimmed] = (l, x)
    demand(t == {"op": "trim", "actor": "B", "values": vals, "maximizers": best,
                 "piece": trimmed, "target": target, "cut": cut_text}, "trim decision or target mismatch")
    c_piece = check_take("C", "main", mains)
    check_take("B", "main", mains, trimmed if trimmed in mains else None)
    check_take("A", "main", mains)
    if trimmed:
        who_took_trim = "C" if trimmed == c_piece else "B"
        cutter = "B" if who_took_trim == "C" else "C"
        tails = check_thirds(cutter, "tail", tail)
        for who in (who_took_trim, "A", cutter):
            check_take(who, "tail", tails)
    sentinel = object()
    demand(next(log, sentinel) is sentinel, "extra event after allocation")
    allocation = {p: [{"id": k, "span": list(map(str, parts[k]))} for k in assigned[p]] for p in PEOPLE}
    demand(cert["allocation"] == allocation, "allocation differs from replay")
    cursor = Fraction(0)
    for l, r in sorted(ab for ab in parts.values() if ab[0] < ab[1]):
        demand(l == cursor, "gap or interior overlap")
        cursor = r
    demand(cursor == 1, "incomplete geometric coverage")
    matrix = {}
    for p in PEOPLE:
        row = {q: sum(cost(p, parts[k]) for k in assigned[q]) for q in PEOPLE}
        demand(row[p] == max(row.values()), p + " envies another bundle")
        demand(sum(row.values()) == cumulative(p, 1), p + ": inconsistent total value")
        matrix[p] = {q: str(v) for q, v in row.items()}
    demand(cert["values"] == matrix, "cross-valuation matrix differs")
    return f"Verified {len(cert['events'])} events, {len(parts)} fragments, full coverage and 9 exact valuations."
