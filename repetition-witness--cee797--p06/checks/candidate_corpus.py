"""Compare all intended claims at two checkpoints per game with direct is_repetition."""
import hashlib
import io
import json
from pathlib import Path
import re
import sys

import chess.pgn
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from witness import audit

raw = Path(sys.argv[1]).read_bytes()
games = list(filter(str.strip, re.split(r'(?m)(?=^\[Event ")', raw.decode("utf-8-sig"))))
positions = moves_tested = matched = 0
failures = []
positive = []
for n, src in enumerate(games, start=1):
    ref = chess.pgn.read_game(io.StringIO(src))
    if ref.errors:
        raise ValueError(ref.errors)
    board = ref.end().board()
    for _ in range(2):
        ply = board.ply()
        candidates = audit(src, at=ply, candidates=True)["candidates"]
        expected = []
        checked = 0
        if not board.is_game_over(claim_draw=False):
            for move in list(board.legal_moves):
                san = board.variation_san([move]).replace(" ", "")
                board.push(move)
                if board.is_repetition(3):
                    expected.append(san)
                board.pop()
                checked += 1
        found = [opt["move"] for opt in candidates["matches"]]
        if sorted(expected) != found or candidates["legal_moves_checked"] != checked:
            failures.append(dict(game=n, ply=ply, expected=sorted(expected), found=found, legal=checked))
        positions += 1
        moves_tested += checked
        matched += len(expected)
        if expected:
            positive.append(dict(game=n, ply=ply, moves=sorted(expected)))
        if not board.move_stack:
            break
        board.pop()
print(json.dumps(dict(source_sha256=hashlib.sha256(raw).hexdigest(), games=len(games), positions=positions,
                      legal_moves=moves_tested, qualifying_moves=matched, positive=positive,
                      differences=failures), indent=2))
sys.exit(bool(failures))
