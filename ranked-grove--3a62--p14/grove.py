"""Ranked Grove: minimum-size separators for partial deterministic tree automata."""
from collections import defaultdict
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


class Work:
    def __init__(self, budget):
        require(type(budget) is int and budget > 0, "budget must be a positive integer")
        self.limit = budget
        self.used = 0

    def charge(self, cost):
        self.used += cost
        if self.used > self.limit:
            raise BudgetError("transition work limit reached; increase --budget and retry")


def has_uncovered_tuple(count, rank, covered):
    """Test count**rank > covered without constructing an enormous integer."""
    if count > 1 and rank >= covered.bit_length():
        return True
    return pow(count, rank) > covered


def equivalence_facts(alphabet, machines, pairs, covered):
    # A minimal double-trap tree has no double-trap child.
    bottom = any(has_uncovered_tuple(len(pairs), rank, covered.get(op, 0))
                 for op, rank in alphabet.items())
    unreachable = {side: sorted(machine.states - {pair[i] for pair in pairs})
                   for i, (side, machine) in enumerate(zip(("left", "right"), machines))}
    return {"settled_pairs": len(pairs) + int(bottom), "double_trap_reachable": bottom,
            "ground_universe_empty": 0 not in alphabet.values(), "unreachable_states": unreachable}


def compare(alphabet, machines, budget=2_000_000):
    work = Work(budget)
    pending, best, parent, sizes = [], {}, {}, {}
    serial = itertools.count()
    covered = defaultdict(int)
    by_state = [defaultdict(list), defaultdict(list)]
    uses = defaultdict(list)
    for side, machine in enumerate(machines):
        for op, expected in machine.rules:
            for pos, state in enumerate(expected):
                uses[side, state].append((op, expected, pos))

    def candidate(op, children, side):
        work.charge(1 + len(children))
        left_args = tuple(child[0] for child in children)
        left = machines[0].transition(op, left_args)[0]
        if side == 1 and left is not None:
            return  # This entire tuple is also lifted from its left rule.
        right = machines[1].transition(op, tuple(child[1] for child in children))[0]
        pair = (left, right)
        if pair == (None, None):
            return
        covered[op] += 1
        cost = 1 + sum(sizes[child] for child in children)
        if pair not in parent and (pair not in best or cost < best[pair]):
            best[pair] = cost
            heapq.heappush(pending, (cost, next(serial), pair, op, children))

    for op, rank in sorted(alphabet.items()):
        if rank == 0:
            candidate(op, (), None)
    while pending:
        cost, _, pair, op, children = heapq.heappop(pending)
        if pair in parent or cost != best[pair]:
            continue
        parent[pair] = (op, children)
        sizes[pair] = cost
        if (pair[0] in machines[0].final) != (pair[1] in machines[1].final):
            return {"equivalent": False, "metric": "unfolded-nodes",
                    "settled_pairs": len(parent), "transition_work": work.used,
                    "witness": certificate(alphabet, machines, parent, pair)}
        for side, state in enumerate(pair):
            by_state[side][state].append(pair)
            for op, expected, first in uses[side, state]:
                work.charge(1 + len(expected))
                pools = []
                for pos, wanted in enumerate(expected):
                    pool = by_state[side][wanted]
                    if first == pos:
                        pool = (pair,)
                    elif pos < first and wanted == state:
                        pool = pool[:-1]
                    if not pool:
                        break
                    pools.append(pool)
                else:
                    for args in itertools.product(*pools):
                        candidate(op, args, side)

    ids = {pair: i for i, pair in enumerate(parent)}
    closure = [{"pair": list(pair), "symbol": op, "children": [ids[c] for c in children]}
               for pair, (op, children) in parent.items()]
    return {"equivalent": True, "metric": "unfolded-nodes", "transition_work": work.used,
            **equivalence_facts(alphabet, machines, parent, covered), "closure": closure}


def verify_closure(alphabet, machines, report, budget):
    work = Work(budget)
    rows = report.get("closure")
    require(isinstance(rows, list), "equivalence report requires a closure list; regenerate with compare")
    pairs, known = [], set()
    by_state = [defaultdict(list), defaultdict(list)]
    for i, row in enumerate(rows):
        path = f"closure[{i}]"
        fields(row, ("pair", "symbol", "children"), path)
        op, children = row["symbol"], row["children"]
        require(name(op) and op in alphabet, f"{path}: undeclared symbol")
        require(isinstance(children, list) and len(children) == alphabet[op]
                and all(type(c) is int and 0 <= c < i for c in children),
                f"{path}: invalid ordered child references")
        work.charge(1 + len(children))
        pair = tuple(machine.transition(op, tuple(pairs[c][side] for c in children))[0]
                     for side, machine in enumerate(machines))
        require(list(pair) == row["pair"] and pair != (None, None) and pair not in known,
                f"{path}: incorrect, duplicate or double-trap pair")
        require((pair[0] in machines[0].final) == (pair[1] in machines[1].final),
                f"{path}: final states disagree")
        pairs.append(pair)
        known.add(pair)
        for side, state in enumerate(pair):
            by_state[side][state].append(pair)

    # Independent of search order: use the complete submitted relation at once.
    covered = defaultdict(int)
    for side, machine in enumerate(machines):
        for (op, expected), (result, _) in machine.rules.items():
            work.charge(1 + len(expected))
            pools = [by_state[side][state] for state in expected]
            for args in itertools.product(*pools):
                work.charge(1 + len(expected))
                other = machines[1 - side].transition(op, tuple(c[1 - side] for c in args))[0]
                if side == 1 and other is not None:
                    continue
                target = (result, other) if side == 0 else (other, result)
                require(target in known, f"closure omits {target!r} generated by symbol {op!r}")
                covered[op] += 1
    facts = equivalence_facts(alphabet, machines, pairs, covered)
    for key, value in facts.items():
        require(json.dumps(report.get(key), sort_keys=True) == json.dumps(value, sort_keys=True),
                f"equivalence metadata disagrees with closure: {key}")
    return {"verified": "language equivalence", **facts, "verification_work": work.used}


def check_saved(alphabet, machines, report, budget=2_000_000):
    if isinstance(report, dict) and report.get("equivalent") is True:
        return verify_closure(alphabet, machines, report, budget)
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
    structural_ids = {}
    row_ids = []
    for row in actual["nodes"]:
        key = (row["symbol"], tuple(row_ids[c] for c in row["children"]))
        row_ids.append(structural_ids.setdefault(key, len(structural_ids)))
    return {"verified": "distinguishing run", "accepted_by": actual["accepted_by"],
            "node_count": actual["node_count"], "edge_height": actual["edge_height"],
            "distinct_subtrees": len(structural_ids)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    cmp = commands.add_parser("compare", help="decide equivalence and find a minimum-node witness")
    cmp.add_argument("input", help="automaton pair JSON")
    cmp.add_argument("--budget", type=int, default=2_000_000, help="transition work units (default 2000000)")
    check = commands.add_parser("replay", help="verify a distinguishing run or an equivalence closure against the original rules")
    check.add_argument("input")
    check.add_argument("--budget", type=int, default=2_000_000, help="equivalence closure work limit")
    check.add_argument("report", help="JSON output of compare")
    args = cli.parse_args()
    try:
        alphabet, machines = parse(read_json(args.input))
        if args.command == "compare":
            result = compare(alphabet, machines, args.budget)
        else:
            result = check_saved(alphabet, machines, read_json(args.report), args.budget)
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
