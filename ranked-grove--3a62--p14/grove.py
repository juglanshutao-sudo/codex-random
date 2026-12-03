"""Ranked Grove: minimum-size separators for partial deterministic tree automata."""
import argparse
import heapq
import itertools
import json
import sys
from pathlib import Path


class InputError(ValueError):
    pass


class BudgetError(Exception):
    pass


def require(ok, message):
    if not ok:
        raise InputError(message)


def unique_object(items):
    result = {}
    for key, value in items:
        require(key not in result, f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    except (OSError, ValueError, RecursionError) as exc:
        raise InputError(f"{path}: {exc}") from exc


def fields(obj, keys, path):
    require(isinstance(obj, dict), f"{path}: expected an object")
    missing = set(keys) - obj.keys()
    extra = obj.keys() - set(keys)
    require(not missing and not extra,
            f"{path}: expected {', '.join(keys)}; missing={sorted(missing)}, extra={sorted(extra)}")


def name(value):
    return isinstance(value, str) and len(value) > 0


def name_list(value, path):
    require(isinstance(value, list) and all(map(name, value)), f"{path}: expected a list of nonempty names")
    require(len(value) == len(set(value)), f"{path}: repeated name")
    return set(value)


class Machine:
    def __init__(self, obj, alphabet, side):
        fields(obj, ("states", "final", "rules"), side)
        self.states = name_list(obj["states"], f"{side}.states")
        self.final = name_list(obj["final"], f"{side}.final")
        require(self.final <= self.states, f"{side}.final: undeclared state")
        self.rules = {}
        require(isinstance(obj["rules"], list), f"{side}.rules: expected a list")
        for index, rule in enumerate(obj["rules"]):
            ctx = f"{side}.rules[{index}]"
            require(isinstance(rule, list) and len(rule) == 3, f"{ctx}: expected [symbol, children, target]")
            op, args, out = rule
            require(name(op) and op in alphabet, f"{ctx}: undeclared symbol {op!r}")
            require(isinstance(args, list) and len(args) == alphabet[op], f"{ctx}: {op!r} needs {alphabet[op]} children")
            require(all(name(x) and x in self.states for x in args), f"{ctx}: undeclared child state")
            require(name(out) and out in self.states, f"{ctx}: undeclared target state")
            key = (op, tuple(args))
            require(key not in self.rules, f"{ctx}: repeated transition for {op!r} and {args!r}; keep one deterministic rule")
            self.rules[key] = (out, index)

    def transition(self, op, args):
        return self.rules.get((op, args), (None, None))

    def explain(self, op, args):
        state, index = self.transition(op, args)
        reason = "rule" if index is not None else "trap-child" if None in args else "missing-rule"
        return {"state": state, "rule_index": index, "reason": reason}


def parse(obj):
    fields(obj, ("alphabet", "left", "right"), "input")
    alphabet = obj["alphabet"]
    require(isinstance(alphabet, dict), "alphabet: expected a symbol-to-rank object")
    for op, rank in alphabet.items():
        require(name(op) and type(rank) is int and rank >= 0, f"alphabet[{op!r}]: expected nonempty name and nonnegative integer rank")
    return alphabet, tuple(Machine(obj[side], alphabet, side) for side in ("left", "right"))


def replay(alphabet, machines, dag):
    """Evaluate a topologically ordered witness DAG and count unfolded occurrences."""
    require(isinstance(dag, list) and dag, "witness nodes: expected a nonempty list")
    rows = []
    sizes, heights = [], []
    for index, item in enumerate(dag):
        op, children = item
        require(name(op) and op in alphabet, f"witness.nodes[{index}]: unknown symbol")
        require(isinstance(children, list) and len(children) == alphabet[op],
                f"witness.nodes[{index}]: expected {alphabet[op]} children")
        require(all(type(child) is int and 0 <= child < index for child in children),
                f"witness.nodes[{index}]: child IDs must reference earlier nodes")
        row = {"symbol": op, "children": children}
        for side, machine in zip(("left", "right"), machines):
            args = tuple(rows[i][side]["state"] for i in children)
            row[side] = machine.explain(op, args)
        rows.append(row)
        sizes.append(1 + sum(sizes[i] for i in children))
        heights.append(1 + max((heights[i] for i in children), default=-1))
    counts = [0] * len(rows)
    counts[-1] = 1
    for index in reversed(range(len(rows))):
        require(counts[index] > 0, f"witness.nodes[{index}]: unreachable from last node")
        rows[index]["occurrences"] = counts[index]
        for child in rows[index]["children"]:
            counts[child] += counts[index]
    sides = [side for side, machine in zip(("left", "right"), machines)
             if rows[-1][side]["state"] in machine.final]
    require(len(sides) == 1, "witness root must be accepted by exactly one automaton")
    return {"node_count": sizes[-1], "edge_height": heights[-1], "accepted_by": sides[0], "nodes": rows}


def certificate(alphabet, machines, parent, goal):
    reachable = set()
    todo = [goal]
    while todo:
        pair = todo.pop()
        if pair not in reachable:
            reachable.add(pair)
            todo.extend(parent[pair][1])
    ids = {}
    dag = []
    for pair, (op, children) in parent.items():
        if pair in reachable:
            ids[pair] = len(dag)
            dag.append((op, [ids[child] for child in children]))
    return replay(alphabet, machines, dag)


def new_tuples(settled, rank):
    """Choose the first occurrence of the newest child; every ordered tuple occurs once."""
    previous = range(len(settled) - 1)
    all_ids = range(len(settled))
    newest = (len(settled) - 1,)
    positions = range(rank) if previous else range(1)
    for first in positions:
        pools = [previous] * first + [newest] + [all_ids] * (rank - first - 1)
        for indices in itertools.product(*pools):
            yield tuple(settled[i] for i in indices)


def compare(alphabet, machines, budget=2_000_000):
    require(type(budget) is int and budget > 0, "budget must be a positive integer")
    pending, best, parent, sizes, settled = [], {}, {}, {}, []
    serial = itertools.count()
    work = 0

    def candidate(op, children):
        nonlocal work
        work += 1 + len(children)
        if work > budget:
            raise BudgetError("transition work limit reached; increase --budget and retry")
        pair = tuple(machine.transition(op, tuple(child[i] for child in children))[0]
                     for i, machine in enumerate(machines))
        cost = 1 + sum(sizes[child] for child in children)
        if pair not in parent and (pair not in best or cost < best[pair]):
            best[pair] = cost
            heapq.heappush(pending, (cost, next(serial), pair, op, children))

    symbols = sorted(alphabet.items())
    for op, rank in symbols:
        if rank == 0:
            candidate(op, ())
    while pending:
        cost, _, pair, op, children = heapq.heappop(pending)
        if pair in parent or cost != best[pair]:
            continue
        parent[pair] = (op, children)
        sizes[pair] = cost
        settled.append(pair)
        if (pair[0] in machines[0].final) != (pair[1] in machines[1].final):
            return {"equivalent": False, "metric": "unfolded-nodes",
                    "settled_pairs": len(settled), "transition_work": work,
                    "witness": certificate(alphabet, machines, parent, pair)}
        for op, rank in symbols:
            if rank > 0:
                if rank + 1 > budget - work:
                    raise BudgetError("transition work limit reached; increase --budget and retry")
                for args in new_tuples(settled, rank):
                    candidate(op, args)
    unreachable = {side: sorted(machine.states - {pair[i] for pair in settled})
                   for i, (side, machine) in enumerate(zip(("left", "right"), machines))}
    return {"equivalent": True, "metric": "unfolded-nodes", "settled_pairs": len(settled),
            "transition_work": work, "ground_universe_empty": not settled,
            "unreachable_states": unreachable}


def check_saved(alphabet, machines, report):
    require(isinstance(report, dict) and report.get("equivalent") is False,
            "replay requires a comparison report with a distinguishing witness")
    witness = report.get("witness")
    require(isinstance(witness, dict) and isinstance(witness.get("nodes"), list), "report has no witness nodes")
    dag = []
    for i, row in enumerate(witness["nodes"]):
        require(isinstance(row, dict) and {"symbol", "children"} <= row.keys(), f"witness.nodes[{i}]: missing symbol or children")
        dag.append((row["symbol"], row["children"]))
    actual = replay(alphabet, machines, dag)
    # JSON serialization distinguishes booleans from integers when verifying numeric claims.
    require(json.dumps(actual, sort_keys=True) == json.dumps(witness, sort_keys=True),
            "witness metadata disagrees with replay; regenerate the report from the original input")
    return {"verified": "distinguishing run", "accepted_by": actual["accepted_by"],
            "node_count": actual["node_count"], "edge_height": actual["edge_height"],
            "distinct_subtrees": len(actual["nodes"])}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    cmp = commands.add_parser("compare", help="decide equivalence and find a minimum-node witness")
    cmp.add_argument("input", help="automaton pair JSON")
    cmp.add_argument("--budget", type=int, default=2_000_000, help="transition work units (default 2000000)")
    check = commands.add_parser("replay", help="verify every certificate node against the original rules")
    check.add_argument("input")
    check.add_argument("report", help="JSON output of compare")
    args = cli.parse_args()
    try:
        alphabet, machines = parse(read_json(args.input))
        if args.command == "compare":
            result = compare(alphabet, machines, args.budget)
        else:
            result = check_saved(alphabet, machines, read_json(args.report))
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except InputError as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    except BudgetError as exc:
        print(f"inconclusive: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
