"""Developer check: python-chess PGN parser & is_repetition vs CLI audit over each real game."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
# Use separate installed chess package, including the reference PGN parser.
import chess.pgn
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from witness import audit, key

p = argparse.ArgumentParser()
p.add_argument("corpus", type=Path)
args = p.parse_args()
raw = args.corpus.read_bytes()
games = re.split(r'(?m)(?=^\[Event ")', raw.decode("utf-8-sig"))
import io
count = positions = 0
failures = []
for text in filter(str.strip, games):
    count += 1
    ref = chess.pgn.read_game(io.StringIO(text))
    board = ref.board()
    expect = []
    for ply, move in enumerate(ref.mainline_moves(), 1):
        board.push(move)
        positions += 1
        if board.is_repetition(3):
            expect.append((ply, board.is_repetition(5)))
    if ref.errors:
        raise ValueError(ref.errors)
    try:
        report = audit(text)
        events = [(e["witnesses"][-1]["ply"], e["status"] == "fivefold") for e in report["events"]]
        assert events == expect, (events, expect)
        assert report["current"]["position_key"] == key(board)
    except (ValueError, AssertionError) as exc:
        failures.append([count, str(exc)])
    if count == 10:
        print(json.dumps(dict(game=count, last=board.ply(), expected=expect,
                              witness_plies=[s["game_ply"] for s in report["current"]["witnesses"]])))
print(json.dumps(dict(sha256=hashlib.sha256(raw).hexdigest(), games=count, post_move_positions=positions,
                      differences=failures), ensure_ascii=False))
sys.exit(bool(failures))
