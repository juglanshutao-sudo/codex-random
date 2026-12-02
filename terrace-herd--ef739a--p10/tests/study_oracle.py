"""Independently reconstruct and solve the four Terrace Herd studies.

Run with --write to regenerate evidence/oracle.json, or without arguments to
verify that the checked-in fixture matches a fresh exhaustive calculation.
Only the legal prefixes and the published answers are read from studies.js.
"""
import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
SOURCE = PROJECT / "studies.js"
FIXTURE = PROJECT / "evidence" / "oracle.json"
DEPTH_LIMIT = {"lock": 1, "leap": 1, "fork": 3, "branch": 3}
DIRECTIONS = [(dr, dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if dr or dc]


@dataclass(frozen=True)
class Position:
    tigers: frozenset
    goats: frozenset
    placed: int
    turn: str

    @property
    def captures(self):
        return self.placed - len(self.goats)


START = Position(frozenset((0, 4, 20, 24)), frozenset(), 0, "goats")


def label(point):
    row, col = divmod(point, 5)
    return f"{chr(ord('A') + col)}{5 - row}"


def on_board(row, col):
    return 0 <= row < 5 and 0 <= col < 5


def legal_moves(pos):
    occupied = pos.tigers | pos.goats
    if pos.turn == "goats" and pos.placed < 20:
        return [(-1, dst) for dst in range(25) if dst not in occupied]
    movable = pos.goats if pos.turn == "goats" else pos.tigers
    moves = []
    for src in movable:
        row, col = divmod(src, 5)
        for dr, dc in DIRECTIONS:
            if dr and dc and (row + col) % 2:
                continue
            nr, nc = row + dr, col + dc
            if not on_board(nr, nc):
                continue
            near = 5 * nr + nc
            if near not in occupied:
                moves.append((src, near))
            elif pos.turn == "tigers" and near in pos.goats:
                rr, cc = nr + dr, nc + dc
                if on_board(rr, cc) and 5 * rr + cc not in occupied:
                    moves.append((src, 5 * rr + cc))
    return sorted(moves)


def advance(pos, move):
    src, dst = move
    if pos.turn == "goats":
        goats = (pos.goats - {src}) | {dst}
        return Position(pos.tigers, goats, pos.placed + (src == -1), "tigers")
    tigers = (pos.tigers - {src}) | {dst}
    row, col = divmod(src, 5)
    end_row, end_col = divmod(dst, 5)
    goats = pos.goats
    if max(abs(end_row - row), abs(end_col - col)) == 2:
        goats = goats - {(src + dst) // 2}
    return Position(tigers, goats, pos.placed, "goats")


def adjudicate(pos, history):
    if pos.captures >= 5:
        return "tigers"
    if not legal_moves(pos):
        return "goats" if pos.turn == "tigers" else "tigers"
    if pos.placed == 20 and history[pos] >= 3:
        return "draw"
    return None


def replay(prefix):
    pos = START
    history = Counter()
    for ply, pair in enumerate(prefix, 1):
        move = tuple(pair)
        if adjudicate(pos, history) or move not in legal_moves(pos):
            raise ValueError(f"illegal prefix move {move} at ply {ply}")
        pos = advance(pos, move)
        if pos.placed == 20:
            history[pos] += 1
    if adjudicate(pos, history):
        raise ValueError("prefix ends in a terminal position")
    return pos


def child(pos, move, history):
    result = advance(pos, move)
    updated = history.copy()
    if result.placed == 20:
        updated[result] += 1
    return result, updated


def forces_win(pos, history, attacker, remaining):
    winner = adjudicate(pos, history)
    if winner:
        return winner == attacker
    if not remaining:
        return False
    quantifier = any if pos.turn == attacker else all
    return quantifier(
        forces_win(*child(pos, move, history), attacker, remaining - 1)
        for move in legal_moves(pos)
    )


def winning_defenses(pos, moves, history):
    result = []
    for move in moves:
        after_first, first_history = child(pos, move, history)
        for defense in legal_moves(after_first):
            reply_pos, reply_history = child(after_first, defense, first_history)
            replies = [
                r for r in legal_moves(reply_pos)
                if forces_win(*child(reply_pos, r, reply_history), pos.turn, 0)
            ]
            if not replies:
                raise ValueError(f"defense {defense} refutes {move}")
            result.append({
                "first_move": move,
                "defense": defense,
                "winning_replies": replies,
            })
    return result


def explain(pos):
    rows = []
    for row in range(5):
        cells = []
        for col in range(5):
            point = 5 * row + col
            cells.append("T" if point in pos.tigers else "G" if point in pos.goats else ".")
        rows.append("".join(cells))
    return {
        "turn": pos.turn,
        "phase": "movement" if pos.placed == 20 else "placement",
        "goats_placed": pos.placed,
        "goats_captured": pos.captures,
        "tigers": [label(p) for p in sorted(pos.tigers)],
        "goats": [label(p) for p in sorted(pos.goats)],
        "rows_5_to_1": rows,
    }


def solve(study, max_depth):
    pos = replay(study["prefix"])
    history = Counter({pos: 1}) if pos.placed == 20 else Counter()
    roots = legal_moves(pos)
    by_depth = {}
    for depth in range(1, max_depth + 1):
        winners = [
            move for move in roots
            if forces_win(*child(pos, move, history), pos.turn, depth - 1)
        ]
        by_depth[str(depth)] = winners
        if winners:
            break
    if depth != max_depth or winners != [tuple(study["answer"])]:
        raise ValueError(f"original answer disagrees with independent solution {by_depth}")
    result = {
        "prefix_plies": len(study["prefix"]),
        "position": explain(pos),
        "legal_first_moves": roots,
        "winning_first_moves_by_ply_limit": by_depth,
        "minimum_winning_plies": depth,
        "winning_first_moves": winners,
    }
    if depth == 3:
        result["defenses"] = winning_defenses(pos, winners, history)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="update evidence/oracle.json")
    args = parser.parse_args()
    source = SOURCE.read_bytes()
    wrapper = "globalThis.TerraceStudies = "
    js = source.decode("utf-8").strip()
    if not js.startswith(wrapper) or not js.endswith(";"):
        raise ValueError("expected a fixed JSON object in studies.js")
    studies = json.loads(js[len(wrapper):-1])
    if set(studies) != set(DEPTH_LIMIT):
        raise ValueError("unexpected study names")
    evidence = {
        "study_source_sha256": hashlib.sha256(source).hexdigest(),
        "notation": "Points 0–24 span A5 to E1 in row-major order. Each move is [from, to]. A placement uses -1 as its origin. T = tiger, G = goat, . = empty.",
        "studies": {name: solve(studies[name], limit) for name, limit in DEPTH_LIMIT.items()},
    }
    output = (json.dumps(evidence, ensure_ascii=False, indent=2) + "\n").encode()
    if args.write:
        FIXTURE.write_bytes(output)
    elif FIXTURE.read_bytes() != output:
        raise SystemExit("evidence/oracle.json differs from the independent calculation")
    for name, result in evidence["studies"].items():
        print(f"{name}: minimum {result['minimum_winning_plies']} ply, "
              f"winners {result['winning_first_moves']}, "
              f"{len(result['legal_first_moves'])} legal first moves")
    print(f"{hashlib.sha256(output).hexdigest()}  evidence/oracle.json")


if __name__ == "__main__":
    main()
