"""Replay V1 controls, exact-swap witnesses, and two independent isomorphism checks."""
import itertools
import json
from pathlib import Path

from graphcanon import canonicalize, mapped_triple
from nameless import analyze
from nt_subset import parse
from probe import as_graph, relabel_mask

ROOT = Path(__file__).resolve().parent


def audit(name, baseline):
    path = ROOT / "examples" / (name + ".nt")
    with path.open() as stream:
        graph = set(parse(stream))
    full, cut = [analyze(path, 10000, prune) for prune in (False, True)]
    assert full["canonical"] == cut["canonical"]
    assert {key: full[key] for key in baseline} == baseline
    short = analyze(path, cut["expanded"] - 1)
    assert short["status"] == "undecided" and "canonical" not in short
    assert analyze(path, cut["expanded"])["canonical"] == full["canonical"]
    for a, b in cut["symmetry"]["swap_examples"]:
        swap = {a: b, b: a}
        assert {mapped_triple(t, swap) for t in graph} == graph
    return {"full_partitions": full["expanded"], "full_leaves": full["leaves"],
            "pruned_partitions": cut["expanded"], "pruned_leaves": cut["leaves"],
            "symmetry": cut["symmetry"], "last_insufficient_budget": short["budget"],
            "sha256": cut["sha256"]}


def main():
    before = json.loads((ROOT/"evidence/v2/measured-v1.json").read_text())
    cases = {name: audit(name, baseline) for name, baseline in before.items()}
    by_mask, by_text = {}, {}
    for mask in range(512):
        graph = as_graph(mask, 3)
        text = canonicalize(graph)["lines"]
        assert text == canonicalize(graph, prune=False)["lines"]
        key = min(relabel_mask(mask, p) for p in itertools.permutations(range(3)))
        assert by_mask.setdefault(key, text) == text
        assert by_text.setdefault(text, key) == key
    graphs = []
    for name in ("prism","k33"):
        with (ROOT/"examples"/(name+".nt")).open() as stream:
            graphs.append(set(parse(stream)))
    labels = [f"_:v{i}" for i in range(6)]
    isomorphisms = sum({mapped_triple(t, dict(zip(labels, perm))) for t in graphs[0]} == graphs[1]
                       for perm in itertools.permutations(labels))
    assert not isomorphisms
    print(json.dumps({"cases": cases, "oracle_masks": 512, "oracle_classes": len(by_text),
                      "prism_k33_permutations": 720, "prism_k33_matches": isomorphisms}, indent=2))


if __name__ == "__main__":
    main()
