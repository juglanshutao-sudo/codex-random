"""Run the monolithic and component searches on the same exact instances."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from palette import parse, search, solve


def graph(pairs):
    names = [f"{index:02d}-{side}" for index in range(pairs) for side in ("label", "card")]
    return {"tokens": {n: {"original": "#000000", "candidates": ["#ffffff"]} for n in names},
            "edges": [{"id": a[:2], "a": a, "b": b, "min": 4.5}
                      for a, b in zip(names[::2], names[1::2])]}


def tied_star(labels):
    # The reviewer's connected counterexample. Every label has two equally close repairs.
    tokens = {"paper": {"original": "#ffffff", "locked": True}}
    edges = []
    for index in range(labels):
        name = f"label{index}"
        tokens[name] = {"original": "#808080", "candidates": ["#607080", "#807060"]}
        edges.append({"id": name, "a": name, "b": "paper", "min": 4.5})
    return {"tokens": tokens, "edges": edges}


if __name__ == "__main__":
    for family, sizes, build in [("pairs", (1, 3, 6, 9, 12), graph),
                                 ("tied-star", (4, 8, 12), tied_star)]:
        for size in sizes:
            tokens, edges = parse(build(size))
            baseline, nodes = search(tokens, edges, lex_bound=False)
            result = solve(tokens, edges)
            assert baseline == (result["cost"], result["colors"])
            print(json.dumps({"family": family, "size": size,
                              "domain_size": result["assignments_in_domain"],
                              "monolithic_nodes": nodes, "solver_nodes": result["full_graph_nodes"],
                              "cost": result["cost"]}))
