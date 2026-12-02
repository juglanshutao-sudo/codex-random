"""Duplicate bridge using integer raw scores and half-matchpoint units."""
from bisect import bisect_left, bisect_right
import re


def contract_parts(contract, seat, tricks, vul):
    """Validate a played result and itemize it from declarer's perspective."""
    match = re.fullmatch(r"([1-7])(NT|[CDHS])(XX|X)?", contract)
    if not match:
        raise ValueError("contract must be 1C through 7NT, optionally suffixed X or XX")
    if seat not in ("N", "E", "S", "W"):
        raise ValueError("declarer must be N, E, S or W")
    if type(tricks) is not int or not 0 <= tricks <= 13:
        raise ValueError("tricks must be a total from 0 to 13")
    if vul not in ("NONE", "NS", "EW", "BOTH"):
        raise ValueError("vul must be NONE, NS, EW or BOTH")
    level, strain, penalty = match.groups()
    level = int(level)
    multiplier = {None: 1, "X": 2, "XX": 4}[penalty]
    side = "NS" if seat in "NS" else "EW"
    vulnerable = vul in (side, "BOTH")
    extra = tricks - (6 + level)
    parts = dict(contract_points=0, overtricks=0, game_or_partscore=0,
                 slam=0, double_bonus=0, undertricks=0)
    if extra < 0:
        down = -extra
        if multiplier == 1:
            cost = down * (100 if vulnerable else 50)
        else:
            if vulnerable:
                cost = 200 + 300 * (down - 1)
            else:
                cost = 100 + 200 * min(2, down - 1) + 300 * max(0, down - 3)
            cost *= multiplier // 2
        parts["undertricks"] = -cost
    else:
        unit = 20 if strain in ("C", "D") else 30
        base = level * unit + (10 if strain == "NT" else 0)
        parts["contract_points"] = base * multiplier
        parts["overtricks"] = extra * (unit if multiplier == 1 else multiplier * (100 if vulnerable else 50))
        parts["game_or_partscore"] = (500 if vulnerable else 300) if base * multiplier >= 100 else 50
        if level >= 6:
            parts["slam"] = (750 if vulnerable else 500) * (level - 5)
        parts["double_bonus"] = {1: 0, 2: 50, 4: 100}[multiplier]
    total = sum(parts.values())
    return {"declarer_side": side, "vulnerable": vulnerable, "target": 6 + level,
            "delta": extra, "components": parts, "declarer_score": total,
            "ns_raw": total if side == "NS" else -total}


def comparisons(sorted_scores, raw):
    """Count other results each way, excluding the row itself from ties."""
    lower = bisect_left(sorted_scores, raw)
    end = bisect_right(sorted_scores, raw)
    equal = end - lower - 1
    higher = len(sorted_scores) - end
    return lower, equal, higher, 2 * lower + equal
