"""A finite matching-by-matching certificate requiring no Irving reductions."""
from itertools import combinations
from math import prod

from oracle import matchings
from problem import InputError, audit, partner_map

MAX_MEMBERS = 10
SCHEMA = "roomrotor/census/1"


def size_limit(prefs):
    if len(prefs) > MAX_MEMBERS:
        raise InputError("逐项清单限 10 位成员（945 组配对）；较大实例请使用 solve 与 verify")


def census(prefs):
    size_limit(prefs)
    cases = []
    stable_count = 0
    for matching in matchings(sorted(prefs)):
        pairs = [list(pair) for pair in matching]
        blocks = audit(prefs, pairs)["blocking_pairs"]
        witness = blocks[0]["pair"] if blocks else None
        stable_count += witness is None
        cases.append({"pairs": pairs, "blocker": witness})
    return {"schema": SCHEMA, "status": "stable" if stable_count else "impossible",
            "total": len(cases), "stable_count": stable_count, "cases": cases}


def check_census(prefs, cert):
    size_limit(prefs)
    if (not isinstance(cert, dict) or set(cert) != {"schema", "status", "total", "stable_count", "cases"}
            or cert["schema"] != SCHEMA or not isinstance(cert["cases"], list)):
        raise InputError("逐项清单的格式不正确")
    # With 2k members there are (2k-1)!! distinct perfect matchings. Checking
    # exactly that many distinct legal partitions proves complete coverage.
    total = prod(range(1, len(prefs), 2))
    if type(cert["total"]) is not int or cert["total"] != total or len(cert["cases"]) != total:
        raise InputError(f"逐项清单必须覆盖全部 {total} 个不同的完美配对")
    seen = set()
    stable_count = 0
    for i, case in enumerate(cert["cases"], 1):
        if not isinstance(case, dict) or set(case) != {"pairs", "blocker"}:
            raise InputError(f"第 {i} 组字段无效")
        mate = partner_map(prefs, case["pairs"])
        key = frozenset(frozenset(pair) for pair in case["pairs"])
        if key in seen:
            raise InputError(f"第 {i} 组重复了先前配对")
        seen.add(key)

        def blocks(a, b):
            return (prefs[a].index(b) < prefs[a].index(mate[a])
                    and prefs[b].index(a) < prefs[b].index(mate[b]))

        witness = case["blocker"]
        if witness is None:
            if any(blocks(a, b) for a, b in combinations(prefs, 2)):
                raise InputError(f"第 {i} 组声称稳定，但原始排序中存在阻塞对")
            stable_count += 1
        elif (not isinstance(witness, list) or len(witness) != 2
              or any(not isinstance(p, str) or p not in prefs for p in witness)
              or witness[0] == witness[1] or not blocks(*witness)):
            raise InputError(f"第 {i} 组给出的阻塞对不满足双方严格偏好")
    status = "stable" if stable_count else "impossible"
    if type(cert["stable_count"]) is not int or cert["stable_count"] != stable_count or cert["status"] != status:
        raise InputError("逐项清单的汇总与已核对配对不符")
    return {"verified": True, "status": status, "matchings_checked": total, "stable_count": stable_count}
