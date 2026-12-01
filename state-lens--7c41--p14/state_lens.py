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


def compare(left, right):
    symbols = sorted(left["alphabet"])
    if symbols != sorted(right["alphabet"]):
        raise ModelError("models use different input alphabets")
    start = (left["initial"], right["initial"])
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
            if successor not in parents:
                if len(parents) >= MAX_PAIRS:
                    raise ModelError(f"comparison exceeds the {MAX_PAIRS} discovered-pair limit")
                parents[successor] = (pair, symbol)
                queue.append(successor)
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


def minimize(model):
    symbols = sorted(model["alphabet"])
    states = model["states"]
    order = reachable_states(model, symbols)
    groups = {state: 0 for state in order}
    while True:
        signatures = {}
        refined = {}
        for state in order:
            row = states[state]
            signature = (groups[state], tuple((row[s]["out"], groups[row[s]["next"]]) for s in symbols))
            refined[state] = signatures.setdefault(signature, len(signatures))
        if refined == groups:
            break
        groups = refined

    mapping = {state: f"q{groups[state]}" for state in order}
    quotient = {"alphabet": symbols, "initial": mapping[order[0]], "states": {}}
    classes = {}
    for state in order:
        name = mapping[state]
        if name not in classes:
            classes[name] = []
            quotient["states"][name] = {
                s: {"next": mapping[states[state][s]["next"]], "out": states[state][s]["out"]}
                for s in symbols
            }
        classes[name].append(state)
    unreachable = sorted(states.keys() - mapping.keys())
    return {"machine": quotient, "classes": classes, "unreachable": unreachable,
            "mapping": {s: mapping.get(s) for s in sorted(states)}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    comp = commands.add_parser("compare", help="shortest distinguishing word or a closed relation")
    comp.add_argument("left")
    comp.add_argument("right")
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
            result = compare(read_model(args.left), read_model(args.right))
        elif args.action == "minimize":
            result = minimize(read_model(args.model))
            if args.table:
                result = result["machine"]
        else:
            result = replay(read_model(args.model), args.word)
        print(json.dumps(result, indent=2))
        return int(args.action == "compare" and not result["equivalent"])
    except (ModelError, OSError) as exc:
        print(f"state-lens: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
