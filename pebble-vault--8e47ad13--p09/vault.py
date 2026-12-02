"""Exact black-pebble search and checked solution replay for the four chambers."""
import argparse
from collections import deque
from dataclasses import dataclass
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
LEVELS = {level["id"]: level for level in json.loads((ROOT / "levels.json").read_text())}


@dataclass
class Board:
    level: dict
    capacity: int

    def __post_init__(self):
        self.names = tuple(self.level["parents"])
        if not 0 <= self.capacity <= len(self.names):
            raise ValueError(f"capacity must be between 0 and {len(self.names)}")
        self.bits = {name: 1 << i for i, name in enumerate(self.names)}
        self.parents = {name: sum(self.bits[p] for p in parents)
                        for name, parents in self.level["parents"].items()}
        self.goal = self.bits[self.level["goal"]]

    def apply(self, state, move):
        if not isinstance(move, str) or len(move) != 2 or move[0] not in "+-" or move[1] not in self.bits:
            raise ValueError(f"invalid move {move!r}")
        if state & self.goal:
            raise ValueError("chamber already complete")
        sign, name = move
        bit = self.bits[name]
        if sign == "-":
            if not state & bit:
                raise ValueError(f"{name} is empty")
            return state ^ bit
        if state & bit:
            raise ValueError(f"{name} already occupied")
        if self.parents[name] & ~state:
            raise ValueError(f"{name} is missing a predecessor")
        if state.bit_count() >= self.capacity:
            raise ValueError("rack is full")
        return state | bit

    def labels(self, state):
        return "".join(name for name in self.names if self.bits[name] & state)

    def solve(self, start=0):
        queue = deque([start])
        previous = {start: None}
        while queue:
            state = queue.popleft()
            if state & self.goal:
                moves = []
                while previous[state] is not None:
                    state, move = previous[state]
                    moves.append(move)
                return list(reversed(moves))
            for name, bit in self.bits.items():
                if state & bit:
                    move = "-" + name
                elif state.bit_count() < self.capacity and not self.parents[name] & ~state:
                    move = "+" + name
                else:
                    continue
                target = state ^ bit
                if target not in previous:
                    previous[target] = (state, move)
                    queue.append(target)
        return None

    def replay(self, moves):
        state, frames = 0, []
        if not isinstance(moves, list):
            raise ValueError("moves must be a list")
        for step, move in enumerate(moves, 1):
            try:
                state = self.apply(state, move)
            except ValueError as error:
                raise ValueError(f"step {step}: {error}") from error
            frames.append(self.labels(state))
        if not state & self.goal:
            raise ValueError("goal not reached")
        return frames


def certificate(board):
    moves = board.solve()
    if moves is None:
        raise ValueError("no solution at this capacity")
    return {"level": board.level["id"], "capacity": board.capacity, "moves": moves,
            "states": board.replay(moves)}


def replay_certificate(proof):
    if not isinstance(proof, dict) or not isinstance(proof.get("level"), str) or proof["level"] not in LEVELS:
        raise ValueError("unknown or missing level")
    if type(proof.get("capacity")) != int:
        raise ValueError("capacity must be an integer")
    board = Board(LEVELS[proof["level"]], proof["capacity"])
    frames = board.replay(proof.get("moves"))
    if "states" in proof and frames != proof["states"]:
        raise ValueError("reported states disagree with replay")
    return frames


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="verb", required=True)
    solver = sub.add_parser("solve")
    solver.add_argument("level", choices=LEVELS)
    solver.add_argument("--capacity", type=int)
    replay = sub.add_parser("replay")
    replay.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        if args.verb == "solve":
            level = LEVELS[args.level]
            cap = level["cap"] if args.capacity is None else args.capacity
            print(json.dumps(certificate(Board(level, cap)), indent=2))
        else:
            proof = json.loads(args.file.read_text())
            states = replay_certificate(proof)
            for i, (move, frame) in enumerate(zip(proof["moves"], states), 1):
                print(f"{i:02}  {move}  {frame}")
            print(f"WIN  {len(states)} moves")
    except (ValueError, OSError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()
