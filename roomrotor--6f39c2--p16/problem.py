"""Input contracts and independent blocking-pair audit."""
from itertools import combinations


class InputError(ValueError):
    pass


def validate_profile(prefs):
    if not isinstance(prefs, dict) or len(prefs) < 2 or len(prefs) % 2:
        raise InputError("偏好表须为 JSON 对象，成员数须为至少 2 的偶数")
    people = set(prefs)
    if any(not isinstance(p, str) or not p.strip() or not p.isprintable() for p in prefs):
        raise InputError("成员编号须为非空、可打印的字符串")
    for p, row in prefs.items():
        if (not isinstance(row, list) or len(row) != len(prefs) - 1
                or any(not isinstance(q, str) for q in row) or set(row) != people - {p}):
            raise InputError(f"{p} 的偏好表须完整且严格，每位其他成员恰好出现一次")
    return prefs


def partner_map(prefs, pairs):
    if not isinstance(pairs, list):
        raise InputError("候选配对须为二元数组组成的列表")
    mate = {}
    for pair in pairs:
        if not isinstance(pair, list) or len(pair) != 2:
            raise InputError("每组须恰有两名成员")
        a, b = pair
        if (not isinstance(a, str) or not isinstance(b, str) or a not in prefs
                or b not in prefs or a == b or a in mate or b in mate):
            raise InputError(f"配对含未知、重复或自配的成员 {pair!r}")
        mate[a], mate[b] = b, a
    if len(mate) != len(prefs):
        raise InputError("配对须覆盖所有成员")
    return mate


def audit(prefs, pairs):
    mate = partner_map(prefs, pairs)
    ranks = {a: {b: rank for rank, b in enumerate(row, 1)} for a, row in prefs.items()}
    blocks = []
    for a, b in combinations(sorted(prefs), 2):
        if ranks[a][b] < ranks[a][mate[a]] and ranks[b][a] < ranks[b][mate[b]]:
            blocks.append({"pair": [a, b], "partners": [mate[a], mate[b]],
                           "mutual_ranks": [ranks[a][b], ranks[b][a]],
                           "partner_ranks": [ranks[a][mate[a]], ranks[b][mate[b]]]})
    return {"stable": not blocks, "blocking_pairs": blocks}
