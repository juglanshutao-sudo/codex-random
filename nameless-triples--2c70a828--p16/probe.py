"""Independent adjacency-mask oracle and invariant/limit probes."""
import itertools
import json
import random
from graphcanon import canonicalize, mapped_triple, sorted_lines

P = "<urn:edge>"


def relabel_mask(mask, perm):
    n = len(perm)
    return sum(1 << (perm[i] * n + perm[j])
               for i in range(n) for j in range(n) if mask & (1 << (i * n + j)))


def as_graph(mask, n):
    return {(f"_:v{i}", P, f"_:v{j}") for i in range(n) for j in range(n)
            if mask & (1 << (n*i+j))}


def cycles(lengths):
    mask = 0
    start = 0
    n = sum(lengths)
    for length in lengths:
        for j in range(length):
            mask |= 1 << ((start+j)*n + start + (j+1) % length)
        start += length
    return mask


def main():
    by_text, by_oracle = {}, {}
    for mask in range(512):
        graph = as_graph(mask, 3)
        oracle = min(relabel_mask(mask, perm) for perm in itertools.permutations(range(3)))
        result = canonicalize(graph)
        text = result["lines"]
        assert by_oracle.setdefault(oracle, text) == text
        assert by_text.setdefault(text, oracle) == oracle
        assert sorted_lines(graph, result["mapping"]) == text
        assert len(set(result["mapping"].values())) == len(result["mapping"])

    ring, split = cycles([6]), cycles([3, 3])
    masks = [min(relabel_mask(mask, perm) for perm in itertools.permutations(range(6)))
             for mask in (ring, split)]
    assert masks[0] != masks[1]
    graphs = [as_graph(mask, 6) for mask in (ring, split)]
    results = [canonicalize(g) for g in graphs]
    assert results[0]["lines"] != results[1]["lines"]
    rng = random.Random(8160)
    relabels = 0
    for graph, result in zip(graphs, results):
        for _ in range(100):
            names = [f"_:ren{v}" for v in rng.sample(range(100), 6)]
            rename = dict(zip((f"_:v{i}" for i in range(6)), names))
            triples = [mapped_triple(t, rename) for t in sorted(graph)]
            rng.shuffle(triples)
            assert canonicalize(triples)["lines"] == result["lines"]
            relabels += 1
        limit = result["expanded"]
        short = canonicalize(graph, limit-1)
        assert short["status"] == "undecided" and "mapping" not in short and "lines" not in short
        assert canonicalize(graph, limit)["status"] == "complete"

    print(json.dumps({"three_vertex_masks": 512, "oracle_permutations_each": 6,
                      "oracle_classes": len(by_oracle), "distinct_texts": len(by_text),
                      "random_seed": 8160, "relabel_shuffle_checks": relabels,
                      "six_vertex_oracle_permutations_each": 720,
                      "six_vertex_cases": [{"cycles": sizes, "oracle_min_mask": mask,
                                            "expanded": result["expanded"], "leaves": result["leaves"],
                                            "one_less_than_complete": "undecided",
                                            "canonical_lines": result["lines"]}
                                           for sizes, mask, result in zip([[6], [3, 3]], masks, results)]},
                     indent=2))


if __name__ == "__main__":
    main()
