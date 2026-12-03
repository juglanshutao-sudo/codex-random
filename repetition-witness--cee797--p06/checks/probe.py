"""V0 risk probe. Run from the project root."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "vendor"))
import chess

cases = [
    ("pinned", "k3r3/8/8/3pP3/8/8/8/4K3 w - d6 0 2"),
    ("free", "k7/8/8/3pP3/8/8/8/4K3 w - d6 0 2"),
    ("rook_right", "4k3/8/8/8/8/8/8/R3K2R w KQ - 0 1"),
]
for name, fen in cases:
    board = chess.Board(fen)
    assert board.is_valid()
    baseline = board.fen(en_passant="legal").split()[:4]
    if name == "rook_right":
        for san in ["Rh2", "Kf8", "Rh1", "Ke8"]:
            board.push_san(san)
    else:
        board.ep_square = None
    compare = board.fen(en_passant="legal").split()[:4]
    print(json.dumps(dict(case=name, before=fen, after=board.fen(), key_before=baseline,
                          key_after=compare, equal=baseline==compare)))
