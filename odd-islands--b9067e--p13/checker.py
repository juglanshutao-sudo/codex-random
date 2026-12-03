"""Check a primal matching and a Tutte–Berge upper bound without optimization."""
from graphio import InputError, array, keys, names

FIELDS = ("format", "matching", "unmatched", "barrier", "components")
FORMAT = "odd-islands/1"


def components(graph, barrier):
    unseen = set(graph) - set(barrier)
    parts = []
    for first in sorted(graph):
        if first not in unseen:
            continue
        unseen.remove(first)
        stack = [first]
        found = []
        while stack:
            here = stack.pop()
            found.append(here)
            for neighbor in graph[here]:
                if neighbor in unseen:
                    unseen.remove(neighbor)
                    stack.append(neighbor)
        parts.append({"vertices": sorted(found), "parity": "odd" if len(found) % 2 else "even"})
    return parts


def verify(graph, cert):
    keys(cert, FIELDS, "证书")
    if cert["format"] != FORMAT:
        raise InputError("证书格式版本未知")
    covered = set()
    matching = array(cert["matching"], "matching")
    for i, pair in enumerate(matching):
        if not isinstance(pair, list) or len(pair) != 2:
            raise InputError(f"matching[{i}] 需要两个端点")
        a, b = pair
        if not all(isinstance(v, str) for v in pair) or a not in graph or b not in graph[a]:
            raise InputError(f"matching[{i}] 并非输入图中的边")
        if a in covered or b in covered:
            raise InputError(f"matching[{i}] 重用了已配对的端点")
        covered.update(pair)
    if set(names(cert["unmatched"], "unmatched")) != set(graph) - covered:
        raise InputError("未配对名单与配对边不符")
    barrier = set(names(cert["barrier"], "barrier"))
    if not barrier <= graph.keys():
        raise InputError("障碍集含陌生端点")
    actual = components(graph, barrier)
    claimed = []
    for part in array(cert["components"], "components"):
        keys(part, ("vertices", "parity"), "分量")
        members = tuple(sorted(names(part["vertices"], "分量成员")))
        if not members or part["parity"] != ("odd" if len(members) % 2 else "even"):
            raise InputError("分量为空或标注奇偶错误")
        claimed.append(members)
    if sorted(claimed) != sorted(tuple(p["vertices"]) for p in actual):
        raise InputError("分量与删去障碍集后的连通性不符")
    odd = sum(p["parity"] == "odd" for p in actual)
    bound = (len(graph) + len(barrier) - odd) // 2
    if 2 * len(matching) != len(graph) + len(barrier) - odd:
        raise InputError(f"配对数 {len(matching)} 未达到证书的上界 {bound}")
    return {"valid": True, "pairs": len(matching), "upper_bound": bound,
            "odd_components": odd, "barrier_size": len(barrier),
            "unmatched_count": len(graph) - 2 * bound}

COVER_FORMAT = "odd-islands/cover/1"


def verify_cover(graph, report, person):
    """Bind the query result to the requested name as well as the input graph."""
    keys(report, ("format", "person", "outcome", "certificate"), "个人证书")
    if report["format"] != COVER_FORMAT:
        raise InputError("个人证书格式版本未知")
    if person not in graph:
        raise InputError("查询者未登记在 vertices")
    if person != report["person"]:
        raise InputError("个人证书不属于所查询的人")
    cert = report["certificate"]
    proof = verify(graph, cert)
    partner = None
    if report["outcome"] == "covered":
        for a, b in cert["matching"]:
            if a == person or b == person:
                partner = b if a == person else a
                break
        if partner is None:
            raise InputError("证书中的最优名单未给查询者配对")
    elif report["outcome"] == "isolated":
        if graph[person]:
            raise InputError("查询者存在兼容边，孤立证明无效")
    else:
        raise InputError("个人证书的结论未知")
    return {**proof, "person": person, "outcome": report["outcome"], "partner": partner}
