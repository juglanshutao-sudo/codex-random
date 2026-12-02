"""Independent square-board snapshots. Optional external dependency: sgfmill==1.1.1."""
import hashlib
import json
from pathlib import Path
from sgfmill import boards, sgf, sgf_grammar


def inspect(source):
    raw = source.read_bytes()
    # Only square games are supported by Sgfmill; select game 1 in each fixture.
    game = sgf.Sgf_game.from_coarse_game_tree(sgf_grammar.parse_sgf_collection(raw)[0])
    size = game.get_size()
    stack, results = [(game.get_root(), boards.Board(size), None)], []
    while stack:
        node, before, parent = stack.pop()
        board = before.copy()
        setup = node.get_setup_stones()
        if any(setup):
            assert board.apply_setup(*setup), "unexpected illegal setup in oracle input"
        color, move = node.get_move()
        if color is not None and move is not None:
            board.play(*move, color)
        rows = ["".join({None: ".", "b": "X", "w": "O"}[board.get(row, col)]
                        for col in range(size)) for row in reversed(range(size))]
        node_id = len(results) + 1
        results.append(dict(id=node_id, parent=parent, board=rows))
        stack.extend((child, board, node_id) for child in reversed(list(node)))
    return dict(file=source.name, game=1, sha256=hashlib.sha256(raw).hexdigest(), nodes=results)


if __name__ == "__main__":
    print(json.dumps([inspect(Path("fixtures") / name) for name in
                     ["ko-lesson.sgf", "sgfmill-sample.sgf"]], indent=2))
