"""Print two serialization sizes and independently checked node counts."""
import csv
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mint import Board, check_proof, encoded, make_proof


def measure():
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["cap", "moves", "outcome", "tree_nodes", "dag_nodes", "tree_bytes", "dag_bytes"])
    for cap, moves in [(1, []), (4, []), (8, []), (10, []), (12, []), (12, [4, 5])]:
        board = Board(cap)
        for move in moves:
            board.play(move)
        t = make_proof(board)
        d = make_proof(board, "dag")
        tw, tn = check_proof(t)
        dw, dn = check_proof(d)
        assert tw == dw
        out.writerow([cap, json.dumps(moves), tw, tn, dn, len(encoded(t)), len(encoded(d))])


if __name__ == "__main__":
    measure()
