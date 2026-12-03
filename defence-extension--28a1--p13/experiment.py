"""Search loop-free graphs by order and all single edge additions, counting every witnessed flip."""
import itertools
import json
from v0 import definitions


def classify(family, q):
    if not family:
        return None
    included = [q in s for s in family]
    return (any(included), all(included))


def study(order):
    nodes = "abc"[:order]
    pairs = list(itertools.permutations(nodes, 2))
    cases = []
    for mask in range(1 << len(pairs)):
        edges = [e for i, e in enumerate(pairs) if (1 << i) & mask]
        families = definitions(nodes, edges)
        cases.append((edges, {q: {k: classify(v, q) for k, v in families.items()} for q in nodes}))
    tally = {"order": order, "graphs": len(cases), "edge_additions": 0,
             "query_observations": 0, "flips": 0, "remote_flips": 0, "first_remote": None}
    for mask, (edges, before) in enumerate(cases):
        for i, edge in enumerate(pairs):
            if edge in edges:
                continue
            tally["edge_additions"] += 1
            after = cases[mask | (1 << i)][1]
            for q in nodes:
                tally["query_observations"] += 1
                pairs_of_verdicts = [(before[q][k], after[q][k]) for k in before[q]]
                if not all(a is not None and b is not None and
                           a[0] != b[0] and a[1] != b[1] for a, b in pairs_of_verdicts):
                    continue
                tally["flips"] += 1
                if q not in edge:
                    tally["remote_flips"] += 1
                    if tally["first_remote"] is None:
                        tally["first_remote"] = {"before_edges": edges, "add": edge, "query": q,
                                                 "before": before[q], "after": after[q]}
    return tally


if __name__ == "__main__":
    for order in range(4):
        print(json.dumps(study(order), ensure_ascii=False))
