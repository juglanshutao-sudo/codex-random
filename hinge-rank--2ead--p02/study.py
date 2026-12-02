"""Deterministic experiments and checks independent of the reported certificates."""
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path
from random import Random

from hinge import analyze
from rigidity import generic_basis

ROOT = Path(__file__).resolve().parent


def exhaustive_rank(edges):
    """Search every edge subset. A set is sparse iff it AND all proper subsets
    satisfy |F| <= 2|endpoints(F)| - 3. Checking one-edge deletions is sufficient
    by induction. Uses no vertex-subset counter or greedy basis.
    """
    endpoints = [0] * (1 << len(edges))
    edge_masks = [(1 << i) | (1 << j) for i, j in edges]
    valid = [True] * len(endpoints)
    best = 0
    for subset in range(1, len(valid)):
        low = subset & -subset
        endpoints[subset] = endpoints[subset ^ low] | edge_masks[low.bit_length() - 1]
        size = subset.bit_count()
        if size > 2 * endpoints[subset].bit_count() - 3:
            valid[subset] = False
        else:
            remaining = subset
            while remaining:
                bit = remaining & -remaining
                if not valid[subset ^ bit]:
                    valid[subset] = False
                    break
                remaining ^= bit
        if valid[subset]:
            best = max(best, size)
    return best


def check_velocity(result):
    """Direct dot products plus an independent angular-velocity fit."""
    witness = result["witness"]
    if not witness:
        assert result["internal_motion_dimension"] == 0
        return
    model = result["model"]
    points = {n: tuple(map(Fraction, xy)) for n, xy in model["vertices"].items()}
    velocity = {n: tuple(map(Fraction, xy)) for n, xy in witness["velocities"].items()}
    for i, j in model["bars"]:
        assert sum((points[i][k] - points[j][k]) * (velocity[i][k] - velocity[j][k])
                   for k in (0, 1)) == 0
    origin = next(iter(points))
    # Translation cancels in differences. Every equation is coefficient * omega = rhs.
    equations = []
    for i in points:
        dx, dy = (points[i][k] - points[origin][k] for k in (0, 1))
        vx, vy = (velocity[i][k] - velocity[origin][k] for k in (0, 1))
        equations.extend([(-dy, vx), (dx, vy)])
    omega = next((rhs / coeff for coeff, rhs in equations if coeff), Fraction(0))
    assert any(coeff * omega != rhs for coeff, rhs in equations), "trivial witness"


def read_example(name):
    return json.loads((ROOT / "examples" / (name + ".json")).read_text())


def run():
    tiny = "1/" + "1" + "0" * 30
    cases = [
        ("square", "square", [], None, (4, 4)),
        ("diagonal", "square", [], ["A", "C"], (5, 5)),
        ("triangle", "triangle", [], None, (3, 3)),
        ("flat", "triangle", [("C", "1", "0")], None, (3, 2)),
        ("near_flat", "triangle", [("C", "1", tiny)], None, (3, 3)),
        ("dense_leaf", "leaf", [], None, (6, 6)),
        ("axial_leaf_brace", "leaf", [], ["A", "E"], (7, 6)),
        ("inclined_leaf_brace", "leaf", [], ["C", "E"], (7, 7)),
    ]
    samples = []
    for label, path, moves, brace, expected in cases:
        states = analyze(read_example(path), moves, brace)
        for state in states.values():
            check_velocity(state)
        last = list(states.values())[-1]
        ranks = last["generic_rank"], last["realized_rank"]
        assert ranks == expected, (label, ranks)
        samples.append({"case": label, "count_rigid": last["count_predicts_rigid"], "generic_rigid": last["generic_rigid"],
                        "actual_rigid": last["first_order_rigid"], "generic_rank": ranks[0], "realized_rank": ranks[1],
                        "rank_gap": last["rank_gap"], "motion_dimension": last["internal_motion_dimension"]})
    dense = analyze(read_example("leaf"))["original"]
    assert [(c["generic_gain"], c["realized_gain"]) for c in dense["brace_options"]] == [(1, 0), (1, 1), (1, 1)]
    issue = dense["overfull_subsets"][0]
    assert set(issue["vertices"]) == set("ABCD") and len(issue["bars"]) == 6 and issue["capacity"] == 5
    rng = Random(20261202)
    trials = []
    for index in range(96):
        n = rng.randint(2, 6)
        universe = list(combinations(range(n), 2))
        edges = rng.sample(universe, rng.randint(0, min(11, len(universe))))
        oracle = exhaustive_rank(edges)
        got = len(generic_basis(n, edges)[0])
        assert got == oracle == len(generic_basis(n, edges[::-1])[0])
        model = {"vertices": {str(v): [rng.randint(-2, 2), rng.randint(-2, 2)] for v in range(n)},
                 "bars": [[str(a), str(b)] for a, b in edges]}
        state = analyze(model)["original"]
        check_velocity(state)
        assert state["realized_rank"] <= oracle
        trials.append({"index": index, "n": n, "bars": edges, "coordinates": list(model["vertices"].values()),
                       "oracle": oracle, "greedy": got, "realized": state["realized_rank"],
                       "edge_subsets": 1 << len(edges), "witness_verified": state["witness"] is not None})
    return {
        "seed": 20261202, "canonical_cases": samples,
        "count_vs_realized_false_positives": sum(s["count_rigid"] and not s["actual_rigid"] for s in samples),
        "generic_vs_realized_false_positives": sum(s["generic_rigid"] and not s["actual_rigid"] for s in samples),
        "count_vs_generic_false_positives": sum(s["count_rigid"] and not s["generic_rigid"] for s in samples),
        "oracle_trials": len(trials), "oracle_disagreements": sum(t["oracle"] != t["greedy"] for t in trials),
        "edge_subsets_examined": sum(t["edge_subsets"] for t in trials),
        "random_witnesses_verified": sum(t["witness_verified"] for t in trials), "trials": trials,
    }


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
