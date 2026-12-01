"""Dice Foundry. Values in a die's face list have equal physical multiplicity."""
from collections import Counter
from fractions import Fraction
from functools import lru_cache
import re


def match(a, b):
    wins = sum(x > y for x in a for y in b)
    ties = sum(x == y for x in a for y in b)
    return wins, ties, len(a) * len(b) - wins - ties


def accepts(result, rule):
    w, t, l = result
    return w > l if rule == "reroll" else w > l + t


def validate(spec):
    if not isinstance(spec, dict) or set(spec) != {"sizes", "inventory", "edges", "rule"}:
        raise ValueError("spec needs exactly sizes, inventory, edges and rule")
    sizes = spec["sizes"]
    if not isinstance(sizes, dict) or not 2 <= len(sizes) <= 8:
        raise ValueError("provide 2..8 dice in sizes")
    for name, size in sizes.items():
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,15}", name):
            raise ValueError("die IDs must be 1..16 ASCII letters, digits, _ or -, starting with a letter")
        if type(size) is not int or not 2 <= size <= 20:
            raise ValueError("each die needs 2..20 faces")
    stock = spec["inventory"]
    if not isinstance(stock, list) or len(stock) != sum(sizes.values()):
        raise ValueError("inventory length must equal total face count")
    if any(type(x) is not int or abs(x) > 999 for x in stock):
        raise ValueError("face labels must be integers from -999 to 999")
    if spec["rule"] not in ("reroll", "majority"):
        raise ValueError("rule must be majority or reroll")
    edges = spec["edges"]
    if not isinstance(edges, list) or not edges:
        raise ValueError("provide at least one directed edge")
    seen = set()
    for edge in edges:
        if (not isinstance(edge, list) or len(edge) != 2 or
                any(not isinstance(x, str) or x not in sizes for x in edge) or edge[0] == edge[1]):
            raise ValueError("an edge must contain two distinct declared die IDs")
        if tuple(edge) in seen:
            raise ValueError("duplicate directed edge")
        seen.add(tuple(edge))


def choices(remaining, length):
    """Canonical sorted subsequences. Skip a repeated value at the same depth."""
    if length == len(remaining):
        yield remaining
        return

    def visit(start, prefix):
        if len(prefix) == length:
            yield tuple(prefix)
            return
        end = len(remaining) - (length - len(prefix)) + 1
        for index in range(start, end):
            if index > start and remaining[index] == remaining[index - 1]:
                continue
            prefix.append(remaining[index])
            yield from visit(index + 1, prefix)
            prefix.pop()
    yield from visit(0, [])


def solve(spec, limit):
    validate(spec)
    if type(limit) is not int or limit < 1:
        raise ValueError("budget must be a positive integer")
    names = list(spec["sizes"])
    by_last = {n: [] for n in names}
    for a, b in spec["edges"]:
        by_last[names[max(names.index(a), names.index(b))]].append((a, b))
    visited = 0
    pruned = 0
    faces = {}
    @lru_cache(maxsize=8192)
    def qualifies(a, b):
        return accepts(match(a, b), spec["rule"])

    def assign(level, remaining):
        nonlocal visited, pruned
        name = names[level]
        for die in choices(remaining, spec["sizes"][name]):
            if visited == limit:
                return "budget"
            visited += 1
            faces[name] = die
            if not all(qualifies(faces[a], faces[b]) for a, b in by_last[name]):
                pruned += 1
                continue
            if level + 1 == len(names):
                return "solved"
            rest = tuple(sorted((Counter(remaining) - Counter(die)).elements()))
            status = assign(level + 1, rest)
            if status != "exhausted":
                return status
        faces.pop(name, None)
        return "exhausted"
    status = assign(0, tuple(sorted(spec["inventory"])))
    result = {"status":status, "budget":limit, "visited":visited, "pruned":pruned}
    if status == "solved":
        result["faces"] = {n:list(faces[n]) for n in names}
    return result


def audit(spec, faces):
    validate(spec)
    if not isinstance(faces, dict) or set(faces) != set(spec["sizes"]):
        raise ValueError("faces must specify exactly the declared dice")
    for n, size in spec["sizes"].items():
        die = faces[n]
        if not isinstance(die, list) or len(die) != size or any(type(v) is not int for v in die):
            raise ValueError(f"{n} must have {size} integer labels")
    used = Counter(x for die in faces.values() for x in die)
    if used != Counter(spec["inventory"]):
        raise ValueError("allocated labels do not match the physical inventory")
    matrix = []
    ok = True
    required = set(map(tuple, spec["edges"]))
    for a in spec["sizes"]:
        for b in spec["sizes"]:
            w, t, l = match(faces[a], faces[b])
            passes = accepts((w, t, l), spec["rule"])
            required_edge = (a, b) in required
            ok = ok and (passes or not required_edge)
            matrix.append({"left":a, "right":b, "wins":w, "ties":t, "losses":l,
                           "raw_win":str(Fraction(w, w+t+l)),
                           "decisive_win":str(Fraction(w, w+l)) if w+l else None,
                           "required":required_edge, "advantage":passes})
    return {"target_met":ok, "matrix":matrix,
            "inventory":[{"label":x, "available":used[x], "allocated":used[x],
                          "by_die":{n:faces[n].count(x) for n in spec["sizes"]}} for x in sorted(used)]}


def tune(spec, faces):
    """Find a strict improvement among unchanged and all one-swap designs."""
    from itertools import combinations
    audit(spec, faces)
    names = list(spec["sizes"])

    @lru_cache(maxsize=8192)
    def margin(left, right):
        w,t,l = match(left,right)
        if spec["rule"] == "majority":
            return Fraction(w, w+t+l) - Fraction(1,2)
        return Fraction(w, w+l) - Fraction(1,2) if w+l else Fraction(0)

    def score(dice):
        margins = sorted(margin(dice[a],dice[b]) for a,b in spec["edges"])
        return sum(m > 0 for m in margins), tuple(margins)

    def summary(value):
        met, margins = value
        return {"met":met,"sorted_margins_over_half":[str(m) for m in margins]}

    base = {n:tuple(sorted(faces[n])) for n in names}
    initial = best = score(base)
    action = None
    considered = 0
    for a,b in combinations(names,2):
        for x in sorted(set(base[a])):
            for y in sorted(set(base[b])):
                if x == y:
                    continue
                left,right = list(base[a]),list(base[b])
                left[left.index(x)],right[right.index(y)] = y,x
                trial = {**base,a:tuple(sorted(left)),b:tuple(sorted(right))}
                value = score(trial)
                considered += 1
                if value > best:
                    best = value
                    action = {"a":a,"a_face":faces[a].index(x)+1,"a_value":x,
                              "b":b,"b_face":faces[b].index(y)+1,"b_value":y}
    output = {n:faces[n].copy() for n in names}
    if action:
        output[action["a"]][action["a_face"]-1] = action["b_value"]
        output[action["b"]][action["b_face"]-1] = action["a_value"]
    return output, {"considered":considered,"before":summary(initial),"after":summary(best),"swap":action}
