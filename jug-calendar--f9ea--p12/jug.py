#!/usr/bin/env python3
"""Exact plans and independently checked evidence for labelled water jugs."""
import argparse
import hashlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def integer(value, minimum=0):
    return type(value) is int and value >= minimum


def unique(items):
    values = {}
    for key, value in items:
        require(key not in values, f"duplicate JSON key {key!r}")
        values[key] = value
    return values


def read_json(path):
    data = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    return json.loads(data, object_pairs_hook=unique)


@dataclass(frozen=True)
class Puzzle:
    names: tuple
    caps: tuple
    start: tuple
    ops: frozenset
    any_amount: int | None
    demands: tuple
    digest: str

    def goal(self, state):
        if self.any_amount is not None:
            return self.any_amount in state
        return all(state[index] == amount for index, amount in self.demands)

    def state(self, value):
        return (isinstance(value, (list, tuple)) and len(value) == len(self.caps)
                and all(integer(n) and n <= cap for n, cap in zip(value, self.caps)))


def parse(spec):
    require(isinstance(spec, dict) and set(spec) == {"jugs", "operations", "goal"},
            "puzzle needs exactly jugs, operations and goal")
    records = spec["jugs"]
    require(isinstance(records, list) and records, "jugs must be a nonempty array")
    names, caps, start = [], [], []
    for i, row in enumerate(records):
        require(isinstance(row, dict) and set(row) == {"name", "capacity", "start"},
                f"jug {i} needs name, capacity and start")
        name, cap, amount = row["name"], row["capacity"], row["start"]
        require(isinstance(name, str) and name.strip() == name and name and name not in names,
                f"jug {i} needs a unique, nonblank, trimmed name")
        require(integer(cap, 1) and integer(amount) and amount <= cap,
                f"jug {name}: require positive integer capacity and start within capacity")
        names.append(name)
        caps.append(cap)
        start.append(amount)
    ops = spec["operations"]
    require(isinstance(ops, list) and all(op in ("fill", "empty", "pour") for op in ops)
            and len(ops) == len(set(ops)), "operations must list distinct fill, empty or pour")
    goal = spec["goal"]
    require(isinstance(goal, dict) and set(goal) in ({"any"}, {"volumes"}),
            "goal must specify either any or volumes")
    demands, any_amount = [], None
    if "any" in goal:
        any_amount = goal["any"]
        require(integer(any_amount), "any goal must be a nonnegative integer")
    else:
        volumes = goal["volumes"]
        require(isinstance(volumes, dict) and volumes, "volumes needs one or more jug targets")
        for name, amount in volumes.items():
            require(name in names and integer(amount), f"invalid volume target {name!r}")
            demands.append((names.index(name), amount))
    canonical = dict(spec, operations=sorted(ops))
    digest = hashlib.sha256(json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return Puzzle(tuple(names), tuple(caps), tuple(start), frozenset(ops),
                  any_amount, tuple(demands), digest)


def moves(puzzle, state):
    for i, (volume, cap) in enumerate(zip(state, puzzle.caps)):
        if "fill" in puzzle.ops and volume < cap:
            yield ("fill", i), state[:i] + (cap,) + state[i+1:], cap - volume
        if "empty" in puzzle.ops and volume:
            yield ("empty", i), state[:i] + (0,) + state[i+1:], volume
        if "pour" in puzzle.ops and volume:
            for j, capacity in enumerate(puzzle.caps):
                transfer = min(volume, capacity - state[j])
                if i != j and transfer:
                    after = list(state)
                    after[i] -= transfer
                    after[j] += transfer
                    yield ("pour", i, j), tuple(after), transfer


def step_record(puzzle, move, after, amount):
    return {"move": [move[0], *(puzzle.names[i] for i in move[1:])],
            "amount": amount, "after": list(after)}


def ranked_route(puzzle, goals, layers, counts, rank):
    """Unrank by terminal volume tuple, then recursively by predecessor tuple."""
    for state in sorted(goals):
        if rank < counts[state]:
            break
        rank -= counts[state]
    route = []
    for layer in reversed(layers[:-1]):
        for previous in sorted(layer):
            edge = next(((move, amount) for move, after, amount in moves(puzzle, previous)
                         if after == state), None)
            if edge is None:
                continue
            if rank >= counts[previous]:
                rank -= counts[previous]
                continue
            move, amount = edge
            route.append(step_record(puzzle, move, state, amount))
            state = previous
            break
    return route[::-1]


def solve(puzzle, budget, rank=None):
    require(rank is None or integer(rank), "rank must be a nonnegative integer")
    require(integer(budget, 1), "budget must be positive")
    frontier = [puzzle.start]
    counts = {puzzle.start: 1}
    parent = {}
    layers = []
    depth = 0
    base = {"format": "jug-proof/1", "puzzle_sha256": puzzle.digest}
    while frontier:
        if rank is not None:
            layers.append(frontier)
        goals = [state for state in frontier if puzzle.goal(state)]
        if goals:
            total = sum(counts[g] for g in goals)
            result = dict(base, status="solved", distance=depth, shortest_routes=str(total))
            if rank is not None:
                require(rank < total, f"rank must be in 0..{total-1}")
                return dict(result, route_rank=str(rank),
                            route=ranked_route(puzzle, goals, layers, counts, rank))
            at = goals[0]
            route = []
            while at != puzzle.start:
                prev, move, amount = parent[at]
                route.append(step_record(puzzle, move, at, amount))
                at = prev
            return dict(result, route=route[::-1])
        following = {}
        for state in frontier:
            for move, after, amount in moves(puzzle, state):
                if after in counts:
                    continue
                if after not in following:
                    if len(counts) + len(following) >= budget:
                        return dict(base, status="budget_exhausted", retained_states=budget,
                                    budget=budget, excluded_goal_through_depth=depth)
                    following[after] = 0
                    if rank is None:
                        parent[after] = (state, move, amount)
                following[after] += counts[state]
        counts.update(following)
        frontier = list(following)
        depth += 1
    return dict(base, status="unreachable", shortest_routes="0",
                closed_set=[list(s) for s in counts])


# Separate physics for certificate replay and independent breadth-layer audit.
# The planner uses transferred volume; the checker computes the settled pair
# directly from its conserved total and the receiver capacity.
def settle(puzzle, state, move):
    operation, i, *rest = move
    after = list(state)
    if operation == "fill":
        after[i] = puzzle.caps[i]
    elif operation == "empty":
        after[i] = 0
    else:
        j, = rest
        total = state[i] + state[j]
        after[i] = max(0, total - puzzle.caps[j])
        after[j] = total - after[i]
    return tuple(after), abs(after[i] - state[i])


def all_actions(puzzle):
    for op in ("empty", "pour", "fill"):
        if op not in puzzle.ops:
            continue
        for i in range(len(puzzle.names)):
            if op == "pour":
                for j in range(len(puzzle.names)):
                    if j != i:
                        yield (op, i, j)
            else:
                yield (op, i)


def checked_steps(puzzle, route):
    require(isinstance(route, list), "route must be an array of moves or step records")
    state = puzzle.start
    trace = []
    for number, row in enumerate(route, 1):
        prefix = f"step {number}: "
        supplied = isinstance(row, dict)
        if supplied:
            require(set(row) == {"move", "amount", "after"}, prefix + "invalid step record")
        move = row["move"] if supplied else row
        require(isinstance(move, list) and move and isinstance(move[0], str)
                and move[0] in puzzle.ops, prefix + "operation unavailable")
        expected = 3 if move[0] == "pour" else 2
        require(len(move) == expected and all(name in puzzle.names for name in move[1:]),
                prefix + "wrong operands or unknown jug")
        require(expected != 3 or move[1] != move[2], prefix + "cannot pour into the same jug")
        indexes = (move[0], *(puzzle.names.index(name) for name in move[1:]))
        after, amount = settle(puzzle, state, indexes)
        require(amount > 0, prefix + "move changes no water")
        if supplied:
            require(integer(row["amount"]) and row["amount"] == amount, prefix + "transfer mismatch")
            require(puzzle.state(row["after"]) and tuple(row["after"]) == after,
                    prefix + "state mismatch")
        trace.append(step_record(puzzle, indexes, after, amount))
        state = after
    return trace, state


def audit_layers(puzzle, max_depth, budget, witness=None):
    frontier = {puzzle.start: 1}
    seen = {puzzle.start}
    actions = tuple(all_actions(puzzle))
    ordinal = 0
    for depth in range(max_depth + 1):
        goals = [state for state in frontier if puzzle.goal(state)]
        if goals:
            if witness is not None:
                ordinal += sum(frontier[g] for g in goals if g < witness[depth])
            return depth, sum(frontier[g] for g in goals), ordinal
        if depth == max_depth or not frontier:
            break
        following = {}
        for state, multiplicity in frontier.items():
            for move in actions:
                after, amount = settle(puzzle, state, move)
                if amount and after not in seen:
                    if witness is not None and after == witness[depth+1] and state < witness[depth]:
                        ordinal += multiplicity
                    if after not in following and len(seen) + len(following) >= budget:
                        return None
                    following[after] = following.get(after, 0) + multiplicity
        seen.update(following)
        frontier = following
    raise Invalid("no goal within the claimed distance")


def verify(puzzle, proof, budget):
    require(integer(budget, 1), "budget must be positive")
    require(isinstance(proof, dict) and proof.get("format") == "jug-proof/1"
            and proof.get("puzzle_sha256") == puzzle.digest, "proof format or puzzle digest mismatch")
    status = proof.get("status")
    if status == "solved":
        distance = proof.get("distance")
        require(integer(distance), "invalid distance")
        route = proof.get("route")
        require(isinstance(route, list) and all(isinstance(step, dict) for step in route),
                "certificate requires complete step records")
        steps, end = checked_steps(puzzle, route)
        require(puzzle.goal(end) and len(steps) == distance, "route/goal or distance mismatch")
        witness = None
        if "route_rank" in proof:
            rank = proof["route_rank"]
            require(isinstance(rank, str) and rank.isascii() and rank.isdecimal()
                    and (rank == "0" or not rank.startswith("0")), "invalid route_rank")
            witness = [puzzle.start] + [tuple(step["after"]) for step in steps]
        audit = audit_layers(puzzle, distance, budget, witness)
        if audit is None:
            return {"status": "budget_exhausted", "phase": "audit_optimality", "budget": budget}
        best, count, ordinal = audit
        require(distance == best and proof.get("shortest_routes") == str(count),
                "claimed optimal distance or shortest route count is wrong")
        result = {"verified": "solved", "distance": best, "shortest_routes": str(count)}
        if witness is not None:
            require(str(ordinal) == rank, "route rank does not match its witness")
            result["route_rank"] = rank
        return result
    require(status == "unreachable", "only solved or unreachable results certify an answer")
    rows = proof.get("closed_set")
    require(isinstance(rows, list) and all(puzzle.state(row) for row in rows),
            "invalid closed-set state")
    require(proof.get("shortest_routes") == "0" and list(puzzle.start) in rows,
            "invalid closed-set header")
    if len(rows) > budget:
        return {"status": "budget_exhausted", "phase": "audit_closed_set", "budget": budget,
                "listed_states": len(rows)}
    states = {tuple(row) for row in rows}
    require(len(states) == len(rows), "closed set contains duplicate states")
    actions = tuple(all_actions(puzzle))
    for state in states:
        require(not puzzle.goal(state), "closed set contains a goal")
        for action in actions:
            after, _ = settle(puzzle, state, action)
            require(after in states, "a legal move escapes the purported closed set")
    return {"verified": "unreachable", "closed_set_size": len(states)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for cmd, description in (("solve", "compute an optimum or an impossibility proof"),
                             ("replay", "check named moves or a solved route step by step"),
                             ("verify", "independently certify a saved result")):
        sub = commands.add_parser(cmd, help=description)
        sub.add_argument("puzzle", help="JSON puzzle file (or - for stdin)")
        if cmd == "solve":
            sub.add_argument("--rank", type=int, help="select a zero-based shortest route ordinal")
        else:
            sub.add_argument("document", help="JSON move list or result file")
        if cmd != "replay":
            sub.add_argument("--budget", type=int, default=100000, help="maximum distinct states (default 100000)")
    args = parser.parse_args()
    try:
        puzzle = parse(read_json(args.puzzle))
        if args.command == "solve":
            result = solve(puzzle, args.budget, args.rank)
        else:
            require(args.document != "-" or args.puzzle != "-", "only one input may use stdin")
            document = read_json(args.document)
            if args.command == "verify":
                result = verify(puzzle, document, args.budget)
            else:
                if isinstance(document, dict):
                    require(document.get("puzzle_sha256") == puzzle.digest
                            and document.get("status") == "solved", "expected a solved result for this puzzle")
                    document = document.get("route")
                trace, end = checked_steps(puzzle, document)
                result = {"start": list(puzzle.start), "route": trace, "final": list(end),
                          "goal_reached": puzzle.goal(end)}
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 3 if result.get("status") == "budget_exhausted" else 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
