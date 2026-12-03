"""Independently inspect each locally available successor on a tie-free failure."""
import json
from pathlib import Path
from leash import analyze, validate
from validate import all_costs, distance, replay


def run():
    source = Path(__file__).parent / "examples/unique-trap.json"
    data = json.loads(source.read_text())
    a, b, _ = validate(data)
    result = analyze(data, "compare", True)
    optimum = min(all_costs(a, b))
    best = result["certificate"]["path"]
    chosen = result["greedy"]["path"]
    assert replay(a, b, best) == optimum == result["exact_sq"] == 4
    assert replay(a, b, chosen) == result["greedy"]["maximum_sq"] == 49
    moves = []
    for (i, j), next_cell in zip(chosen, chosen[1:]):
        candidates = {(i + di, j + dj): distance(a, b, i + di, j + dj)
                      for di, dj in ((0, 1), (1, 0), (1, 1))
                      if i + di < len(a) and j + dj < len(b)}
        winners = [key for key, value in candidates.items() if value == min(candidates.values())]
        assert winners == [next_cell]
        moves.append(dict(cell=[i, j], choices=[dict(cell=key, squared=value)
                                                for key, value in candidates.items()],
                          unique_minimum=next_cell))
    return dict(optimal_sq=optimum, greedy_sq=49, length_ratio="7/2",
                optimal_path=best, greedy_path=chosen, local_moves=moves)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
