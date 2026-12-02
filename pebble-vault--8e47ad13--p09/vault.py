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

    def neighbors(self, state):
        if state & self.goal:
            return
        for name, bit in self.bits.items():
            if state & bit:
                yield "-" + name, state ^ bit
            elif state.bit_count() < self.capacity and not self.parents[name] & ~state:
                yield "+" + name, state | bit

    def advice(self):
        """Walk reachable states, then measure distances backward from all wins."""
        incoming = {0: []}
        queue = deque([0])
        wins = []
        while queue:
            state = queue.popleft()
            if state & self.goal:
                wins.append(state)
            for move, target in self.neighbors(state):
                if target not in incoming:
                    incoming[target] = []
                    queue.append(target)
                incoming[target].append((state, move))
        policy = {state: (0, None) for state in wins}
        queue.extend(wins)
        while queue:
            target = queue.popleft()
            for source, move in incoming[target]:
                if source not in policy:
                    policy[source] = (policy[target][0] + 1, move)
                    queue.append(source)
        return policy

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
            for move, target in self.neighbors(state):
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
    coach = sub.add_parser("coach", help="read one hint for a partial paper trail")
    coach.add_argument("level", choices=LEVELS)
    coach.add_argument("trail", nargs="?", default="", help="quoted space-separated moves, e.g. '+A +B -A'")
    replay = sub.add_parser("replay")
    replay.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        if args.verb == "solve":
            level = LEVELS[args.level]
            cap = level["cap"] if args.capacity is None else args.capacity
            print(json.dumps(certificate(Board(level, cap)), indent=2))
        elif args.verb == "coach":
            level = LEVELS[args.level]
            board = Board(level, level["cap"])
            trail = args.trail.split()
            state = 0
            for step, move in enumerate(trail, 1):
                try:
                    state = board.apply(state, move)
                except ValueError as error:
                    raise ValueError(f"step {step}: {error}") from error
            policy = board.advice()
            left, move = policy[state]
            print(json.dumps(dict(occupied=board.labels(state), steps=len(trail),
                                  remaining=left, next_move=move,
                                  extra_steps=len(trail) + left - policy[0][0])))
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
