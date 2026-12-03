"""Independent exhaustive reference model using oriented pairs, no JS runtime."""
import itertools
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
boards = json.loads((ROOT / "cases.js").read_text().removeprefix("const CASES = ").removesuffix(";\n"))


def exits(board, plan):
    gates = [[left, left + 1][:: -1 if bit else 1] for left, bit in zip(board["rungs"], plan)]
    result = []
    for track in board["entries"]:
        for gate in gates:
            if gate[0] == track:
                track = gate[1]
                gate.reverse()
        result.append(track)
    return result


def enumerate_boards():
    result = []
    for board in boards:
        n = len(board["rungs"])
        assert 1 <= n <= 12
        assert len(board["entries"]) == len(board["goals"])
        assert all(0 <= i < board["width"] for i in board["entries"] + board["goals"])
        assert all(0 <= i < board["width"] - 1 for i in board["rungs"])
        wins = [p for p in itertools.product([0, 1], repeat=n) if exits(board, p) == board["goals"]]
        assert len(wins) == 1
        minimum = sum(a != b for a, b in zip(wins[0], board["default"]))
        assert minimum == board["par"] and minimum > 0
        assert exits(board, board["default"]) != board["goals"]
        result.append(dict(case=board["name"], settings=2**n, successes=len(wins), minimum=minimum,
                           solution=list(wins[0]), initial_arrivals=exits(board,board["default"]), solution_arrivals=board["goals"]))
    assert len(result) == 8
    return result


if __name__ == "__main__":
    print(json.dumps(enumerate_boards(), indent=2))
