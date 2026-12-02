"""Generate legal opening trees and independently check every exported path."""
from pathlib import Path
import random
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from variation_press import chess, compile_pages

import io
import json


def fill(node, board, rng, depth, fork_depths, width, expected, path=()):
    if depth == 8:
        return
    moves = sorted(board.legal_moves, key=lambda m: m.uci())
    count = min(len(moves), width if depth in fork_depths else 1)
    for i, move in enumerate(rng.sample(moves, count)):
        child = node.add_variation(move)
        steps = (*path, i)
        if i > 0 or len(steps) == 1:
            expected[steps] = child
        board.push(move)
        fill(child, board, rng, depth + 1, fork_depths, width, expected, steps)
        board.pop()


def check(name, fork_depths, width):
    games = []
    expected = []
    for seed in range(12):
        game = chess.pgn.Game()
        lookup = {}
        fill(game, chess.Board(), random.Random(seed), 0, fork_depths, width, lookup)
        expected.append(lookup)
        games.append(str(game))
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "seeded.pgn"
        source.write_text("\n\n".join(games), encoding="utf-8")
        pages, game_count, card_count = compile_pages(source)
    manifest = json.loads(pages["index.json"])
    assert game_count == 12
    assert card_count == sum(len(x) for x in expected)
    for card in manifest["cards"]:
        node = expected[card["game"] - 1].pop(tuple(card["child_path"]))
        answer = chess.pgn.read_game(io.StringIO(pages[card["answer"]]))
        question = chess.pgn.read_game(io.StringIO(pages[card["question"]]))
        assert not question.errors and not question.variations and not question.comment
        assert not answer.errors
        assert answer.headers["FEN"] == question.headers["FEN"] == node.parent.board().fen(en_passant="fen")
        assert list(answer.mainline_moves()) == [node.move, *node.mainline_moves()]
        assert answer.end().board().fen(en_passant="fen") == node.end().board().fen(en_passant="fen")
    assert not any(expected)
    print(f"{name}: {game_count} games, {card_count} distinct paths, 0 mismatches")


if __name__ == "__main__":
    check("single line", set(), 1)
    check("nested binary", {1, 3, 6}, 2)
    check("three siblings", {0, 4}, 3)
