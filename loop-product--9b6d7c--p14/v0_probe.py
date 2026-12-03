"""Hand-labelled seam fixtures, independent of the production algebra."""
import json


def inspect(edges):
    touching = {}
    for index, (a, b) in enumerate(edges):
        for v in (a, b):
            touching.setdefault(v, []).append(index)
    used = set()
    paths, loops = [], []
    for start in sorted(touching, key=lambda v: (v.startswith("M"), v)):
        if all(index in used for index in touching[start]):
            continue
        v = start
        steps = [v]
        while remaining := [index for index in touching[v] if index not in used]:
            index = remaining[0]
            a, b = edges[index]
            v = b if a == v else a
            used.add(index)
            steps.extend([index, v])
        (loops if v == start else paths).append(steps)
    assert used == set(range(len(edges)))
    return {"paths": paths, "loops": loops}


if __name__ == "__main__":
    parallel = [("M1", "M2"), ("M1", "M2")]
    samples = {
        "no_loop": ([("T1", "M1"), ("M1", "B1")], []),
        "parallel_plus_through": (parallel + [("T3", "M3"), ("M3", "B3")], [2]),
        "alternating_square": ([("M1", "M2"), ("M3", "M4"), ("M1", "M4"), ("M2", "M3")], [4]),
        "two_parallel_pairs": (parallel + [("M3", "M4"), ("M3", "M4")], [2, 2]),
    }
    for name, (edges, lengths) in samples.items():
        found = inspect(edges)
        assert sorted((len(path) - 1) // 2 for path in found["loops"]) == lengths
        print(json.dumps({"case": name, "edges": edges, **found}))
