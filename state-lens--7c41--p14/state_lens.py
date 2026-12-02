"""Inspect deterministic, total, explicitly tabulated Mealy machines."""
import argparse
from collections import deque
import json
from pathlib import Path
import sys

MAX_BYTES = 4 * 1024 * 1024
MAX_STATES = 1024
MAX_INPUTS = 64
MAX_PAIRS = 250_000


class ModelError(ValueError):
    pass


def unique_keys(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ModelError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def fields(value, required, context):
    if not isinstance(value, dict) or set(value) != set(required):
        raise ModelError(f"{context} must contain exactly the keys {sorted(required)!r}")


def named(value):
    return isinstance(value, str) and value != ""


def validate(model):
    fields(model, ("alphabet", "initial", "states"), "model")
    alphabet, states = model["alphabet"], model["states"]
    if not isinstance(alphabet, list) or len(alphabet) > MAX_INPUTS or not all(map(named, alphabet)):
        raise ModelError(f"alphabet must list at most {MAX_INPUTS} nonempty strings")
    if len(set(alphabet)) != len(alphabet):
        raise ModelError("alphabet contains duplicate symbols")
    if not isinstance(states, dict) or not 1 <= len(states) <= MAX_STATES or not all(map(named, states)):
        raise ModelError(f"states must contain 1 to {MAX_STATES} named states")
    if not named(model["initial"]) or model["initial"] not in states:
        raise ModelError("initial must name a declared state")
    for state, row in states.items():
        fields(row, alphabet, f"row {state!r}")
        for symbol, edge in row.items():
            site = f"edge ({state!r}, {symbol!r})"
            fields(edge, ("next", "out"), site)
            if not named(edge["next"]) or edge["next"] not in states:
                raise ModelError(f"{site} has unknown target {edge['next']!r}")
            if not isinstance(edge["out"], str):
                raise ModelError(f"{site} needs a string output")
    return model


def read_model(filename):
    if filename == "-":
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
    else:
        with Path(filename).open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ModelError(f"{filename}: model exceeds {MAX_BYTES} bytes")
    try:
        return validate(json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys))
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise ModelError(f"{filename}: {exc}") from exc


def replay(model, word):
    state = model["initial"]
    steps = []
    for symbol in word:
        if symbol not in model["states"][state]:
            raise ModelError(f"unknown input {symbol!r}")
        edge = model["states"][state][symbol]
        steps.append({"from": state, "input": symbol, "out": edge["out"], "to": edge["next"]})
        state = edge["next"]
    return steps


class StateClasses:
    """Union-find over the disjoint copies of the left and right states."""

    def __init__(self):
        self.parent = {}
        self.size = {}

    def root(self, node):
        if node not in self.parent:
            self.parent[node] = node
            self.size[node] = 1
        while node != self.parent[node]:
            self.parent[node] = self.parent[self.parent[node]]
            node = self.parent[node]
        return node

    def join(self, pair):
        a = self.root(("left", pair[0]))
        b = self.root(("right", pair[1]))
        if a == b:
            return False
        if self.size[a] < self.size[b]:
            a, b = b, a
        self.parent[b] = a
        self.size[a] += self.size[b]
        return True

    def certificate(self):
        names = {}
        result = {"left": {}, "right": {}}
        for side, state in self.parent:
            root = self.root((side, state))
            result[side][state] = names.setdefault(root, len(names))
        return result


def compare(left, right, compact=False):
    symbols = sorted(left["alphabet"])
    if symbols != sorted(right["alphabet"]):
        raise ModelError("models use different input alphabets")
    start = (left["initial"], right["initial"])
    classes = StateClasses() if compact else None
    if classes is not None:
        classes.join(start)
    parents = {start: None}
    queue = deque([start])
    while queue:
        pair = queue.popleft()
        for symbol in symbols:
            a = left["states"][pair[0]][symbol]
            b = right["states"][pair[1]][symbol]
            if a["out"] != b["out"]:
                word = [symbol]
                while parents[pair] is not None:
                    pair, via = parents[pair]
                    word.append(via)
                word.reverse()
                return {"equivalent": False, "word": word,
                        "left_trace": replay(left, word), "right_trace": replay(right, word)}
            successor = (a["next"], b["next"])
            if classes is not None:
                if not classes.join(successor):
                    continue
            elif successor in parents:
                continue
            elif len(parents) >= MAX_PAIRS:
                raise ModelError(f"comparison exceeds the {MAX_PAIRS} discovered-pair limit")
            parents[successor] = (pair, symbol)
            queue.append(successor)
    if classes is not None:
        return {"equivalent": True, "certificate": classes.certificate()}
    return {"equivalent": True, "relation": list(parents)}


def reachable_states(model, symbols):
    order = [model["initial"]]
    seen = set(order)
    for state in order:
        for symbol in symbols:
            target = model["states"][state][symbol]["next"]
            if target not in seen:
                order.append(target)
                seen.add(target)
    return order


def compact_json(value):
    # Escaped unpaired UTF-16 surrogates are accepted by Python's JSON reader.
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8", "backslashreplace")


def refine(states, symbols, order):
    """Split output-compatible blocks by predecessors of queued splitters."""
    blocks = []
    outputs = {}
    groups = {}
    for state in order:
        signature = tuple(states[state][s]["out"] for s in symbols)
        group = outputs.setdefault(signature, len(outputs))
        if group == len(blocks):
            blocks.append(set())
        blocks[group].add(state)
        groups[state] = group
    if 1 < len(blocks) < len(order):
        predecessors = {s: {} for s in symbols}
        for state in order:
            for symbol, edge in states[state].items():
                predecessors[symbol].setdefault(edge["next"], []).append(state)
        queue = deque(range(len(blocks)))
        while queue:
            # The underlying block may split before all symbols are inspected.
            splitter = tuple(blocks[queue.popleft()])
            for symbol in symbols:
                touched = {}
                for target in splitter:
                    for source in predecessors[symbol].get(target, ()):
                        touched.setdefault(groups[source], set()).add(source)
                for group, inside in touched.items():
                    old = blocks[group]
                    if len(inside) == len(old):
                        continue
                    smaller = inside if len(inside) * 2 <= len(old) else old - inside
                    old.difference_update(smaller)
                    new = len(blocks)
                    blocks.append(smaller)
                    for source in smaller:
                        groups[source] = new
                    # Any queued entry for the old block now visits its larger part.
                    queue.append(new)
    # Publish class numbers in BFS order, independently of internal split order.
    names = {}
    return {state: names.setdefault(groups[state], len(names)) for state in order}


def minimize(model):
    symbols = sorted(model["alphabet"])
    states = model["states"]
    order = reachable_states(model, symbols)
    groups = refine(states, symbols, order)
    members = {}
    for state in order:
        members.setdefault(groups[state], []).append(state)

    def quotient_with(names):
        mapping = {s: names[groups[s]] for s in order}
        classes = {names[g]: original for g, original in members.items()}
        rows = {}
        for name, originals in classes.items():
            row = states[originals[0]]
            rows[name] = {s: {"next": mapping[row[s]["next"]], "out": row[s]["out"]}
                          for s in symbols}
        return {"alphabet": symbols, "initial": mapping[order[0]], "states": rows}, classes, mapping

    quotient, classes, mapping = quotient_with({g: f"q{g}" for g in members})
    if len(compact_json(quotient)) > MAX_BYTES:
        # Every serialized reference now costs at most its original reference.
        names = {g: min(group, key=lambda s: len(compact_json(s))) for g, group in members.items()}
        quotient, classes, mapping = quotient_with(names)
    unreachable = sorted(states.keys() - mapping.keys())
    return {"machine": quotient, "classes": classes, "unreachable": unreachable,
            "mapping": {s: mapping.get(s) for s in sorted(states)}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    comp = commands.add_parser("compare", help="shortest distinguishing word or a closed relation")
    comp.add_argument("left")
    comp.add_argument("right")
    comp.add_argument("--compact", action="store_true",
                      help="prove equivalence with shared class labels instead of a product relation")
    mini = commands.add_parser("minimize", help="remove inaccessible states and merge equivalent ones")
    mini.add_argument("model")
    mini.add_argument("--table", action="store_true", help="emit only the reusable quotient model")
    run = commands.add_parser("run", help="replay input symbols as separate arguments")
    run.add_argument("model")
    run.add_argument("word", nargs="*")
    args = parser.parse_args(argv)
    try:
        if args.action == "compare":
            if args.left == args.right == "-":
                raise ModelError("only one input can read stdin")
            result = compare(read_model(args.left), read_model(args.right), args.compact)
        elif args.action == "minimize":
            result = minimize(read_model(args.model))
            if args.table:
                data = compact_json(result["machine"])
                sys.stdout.buffer.write(data)
                if len(data) < MAX_BYTES:
                    sys.stdout.buffer.write(b"\n")
                return 0
        else:
            result = replay(read_model(args.model), args.word)
        print(json.dumps(result, indent=2))
        return int(args.action == "compare" and not result["equivalent"])
    except (ModelError, OSError) as exc:
        print(f"state-lens: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
