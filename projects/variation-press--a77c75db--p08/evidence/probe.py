"""Minimal independent exploration of branch anchoring and python-chess recovery."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'vendor' / 'chess-1.11.2.zip'))
import io
import logging
import chess
import chess.pgn

logging.getLogger("chess.pgn").setLevel(logging.CRITICAL)
source = "1. e4 e5 (1... c5 2. Nf3 d6 (2... Nc6 3. Bb5)) 2. Nf3 *"
game = chess.pgn.read_game(io.StringIO(source))
assert not game.errors
for path, line, expected_source in [
    ((0, 1), ["c5", "Nf3", "d6"], "e4"),
    ((0, 1, 0, 1), ["Nc6", "Bb5"], "e4 c5 Nf3"),
]:
    node = game
    for i in path:
        node = node.variation(i)
    start = node.parent.board()
    root = chess.Board()
    for san in expected_source.split():
        root.push_san(san)
    assert root.fen(en_passant="fen") == start.fen(en_passant="fen")
    end = start.copy()
    for san in line:
        end.push_san(san)
    assert end.fen() == node.end().board().fen()
    print(path, "start", start.fen(en_passant="fen"), "end", end.fen(en_passant="fen"))

for moves in ["1. e4 e5 (1... Bh3) *", "1. e4 e5 (1... c5 *", "1. e4 wrong e5 *"]:
    candidate = chess.pgn.read_game(io.StringIO(moves))
    print(repr(moves), "errors", [str(e) for e in candidate.errors], "parsed", candidate.end().board().fullmove_number)
