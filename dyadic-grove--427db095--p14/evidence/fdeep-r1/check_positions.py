"""Compare the real fork and CLI-balanced board to the standalone game oracle."""
from collections import defaultdict
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import enumerate_game as oracle

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT))
from grove import Board, bits
from play import Match, read_json


def topology(ground, edges):
    """Represent the rooted, edge-labelled graphs independently of vertex IDs."""
    incident = defaultdict(list)
    colors = {}
    for name, (color, u, v) in edges.items():
        colors[name] = color
        incident[u].append(name)
        incident[v].append(name)
    ground_edges = sorted(incident.pop(ground))
    return colors, ground_edges, sorted(sorted(names) for names in incident.values())


def check_fixture(board, names, root):
    actual = {names[e.id]: (e.color, e.u, e.v) for e in board.edges}
    expected = {name: oracle.EDGES[name] for name in root}
    assert topology(board.ground, actual) == topology("ground", expected)
    positions = oracle.reachable(root)
    transitions = hints = terminals = 0
    for position in positions:
        remaining = [edge for edge in board.edges if names[edge.id] in position]
        current = Board(board.ground, remaining)
        score = oracle.value(position)
        assert current.value(current.full) == score
        for side in ("B", "R"):
            game = Match(current, side)
            options = dict(oracle.moves(position, side))
            legal_ids = [current.edges[i].id for i in game.legal()]
            assert {names[edge_id] for edge_id in legal_ids} == options.keys()
            if legal_ids:
                best_id = current.edges[game.best()].id
                optimum = max if side == "B" else min
                assert oracle.value(options[names[best_id]]) == optimum(map(oracle.value, options.values()))
                hints += 1
            else:
                terminals += 1
            for edge_id in legal_ids:
                name = names[edge_id]
                child = options[name]
                record = game.play(edge_id)
                live = {names[current.edges[i].id] for i in bits(game.mask)}
                assert live == child and game.side == oracle.OPPONENT[side]
                assert {names[e] for e in record["fell"]} == position - child - {name}
                assert Fraction(record["before"]) == score
                assert Fraction(record["after"]) == oracle.value(child) == current.value(game.mask)
                game.undo()
                transitions += 1
            while game.legal():
                game.play(current.edges[game.best()].id)
            assert (game.side != side) == oracle.can_win(position, side)
    print(f"{''.join(name for name in oracle.EDGES if name in root)}: {len(positions)} positions, "
          f"{2 * len(positions)} starting turns and perfect-play outcomes, {transitions} legal cuts, "
          f"{hints} best-value hints, {terminals} no-move turns")
    return positions


def cli(*args):
    return subprocess.check_output([sys.executable, "-B", PROJECT / "cli.py", *args], text=True)


def main():
    fork = HERE / "fork.grove"
    with TemporaryDirectory() as directory:
        target, result = Path(directory) / "zero.grove", Path(directory) / "balanced.grove"
        cli("make", "0", target)
        assert not Board.read(read_json(target)).edges
        certificate = json.loads(cli("balance", fork, target, result))
        assert certificate == {"base": "1", "target": "0", "correction": "-1",
                               "ground_up": "R", "verified_result": "0"}
        originals = check_fixture(Board.read(read_json(fork)),
                                  {"trunk": "T", "bud": "U", "leaf": "L"}, oracle.ORIGINAL)
        balanced = check_fixture(Board.read(read_json(result)),
                                 {"c1e1": "T", "c1e2": "U", "c1e3": "L", "c2e1": "A"},
                                 oracle.BALANCED)
        print(f"{len(originals | balanced)} distinct positions across both fixtures. All comparisons passed.")


if __name__ == "__main__":
    main()
