"""V0: definition-level experiment, independent of the deliverable solver."""
import itertools
import json
from pathlib import Path


def definitions(nodes, attacks):
    nodes = frozenset(nodes)
    attacks = set(map(tuple, attacks))

    def defended(group):
        hit = {target for source, target in attacks if source in group}
        return frozenset(q for q in nodes if all(
            source in hit for source, target in attacks if target == q
        ))

    current = frozenset()
    while current != defended(current):
        current = defended(current)
    sizes = range(len(nodes) + 1)
    subsets = (frozenset(s) for n in sizes for s in itertools.combinations(nodes, n))
    conflict_free = [s for s in subsets if all(
        a not in s or b not in s for a, b in attacks
    )]
    admissible = [s for s in conflict_free if s <= defended(s)]
    preferred = [s for s in admissible if not any(s < t for t in admissible)]
    stable = [s for s in conflict_free if all(
        any((m, outsider) in attacks for m in s) for outsider in nodes - s
    )]
    return {"grounded": [current], "preferred": preferred, "stable": stable}


def canon(family):
    return sorted(sorted(s) for s in family)


if __name__ == "__main__":
    for sample in ("mutual", "cycle", "unequal", "empty"):
        raw = json.loads((Path(__file__).parent / "samples" / (sample + ".json")).read_text())
        results = definitions(raw["arguments"], raw["attacks"])
        groups = results["preferred"]
        largest = [s for s in groups if len(s) == max(map(len, groups))]
        report = {
            "input": sample, **{k: canon(v) for k, v in results.items()},
            "largest_preferred_only": canon(largest),
        }
        if raw["arguments"]:
            query = raw["arguments"][0]
            report["a_in_all_stable_raw_quantifier"] = all(query in s for s in results["stable"])
            report["stable_witness_count"] = len(results["stable"])
        print(json.dumps(report, ensure_ascii=False))
    assert canon(definitions("abc", ["ab", "ba", "ac", "ca"])["preferred"]) == [["a"], ["b", "c"]]
    assert canon(definitions("abc", ["ab", "bc", "ca"])["stable"]) == []
    assert canon(definitions("", [])["stable"]) == [[]]
