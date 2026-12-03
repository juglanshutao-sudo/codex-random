#!/usr/bin/env python3
"""Decide the intersection of two explicit, state-based Büchi automata."""
import argparse
from collections import defaultdict, deque
from dataclasses import dataclass
from itertools import product
import json
from pathlib import Path
import sys

from empty_proof import verify_empty


def fields(value, keys, where):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError(f"{where} requires exactly these keys: {', '.join(keys)}")
    return value


def names(value, where):
    if (not isinstance(value, list)
            or not all(isinstance(s, str) and s for s in value)
            or len(value) != len(set(value))):
        raise ValueError(f"{where} must contain a list of distinct nonempty strings")
    return tuple(value)


@dataclass
class Machine:
    states: tuple
    initial: tuple
    accepting: frozenset
    edges: dict

    @classmethod
    def parse(cls, value, alphabet, side):
        fields(value, ("states", "initial", "accepting", "transitions"), side)
        states, initial, accepting = [names(value[k], f"{side}.{k}")
                                      for k in ("states", "initial", "accepting")]
        universe = set(states)
        if not set(initial + accepting) <= universe:
            raise ValueError(f"{side}: unknown initial or accepting state")
        edges = defaultdict(set)
        transitions = value["transitions"]
        if not isinstance(transitions, list):
            raise ValueError(f"{side}.transitions requires a list")
        for index, edge in enumerate(transitions):
            if (not isinstance(edge, list) or len(edge) != 3
                    or not all(isinstance(t, str) for t in edge)
                    or edge[0] not in universe or edge[1] not in alphabet or edge[2] not in universe):
                raise ValueError(f"{side}.transitions[{index}]: expected [known state, symbol, known state]")
            edges[edge[0], edge[1]].add(edge[2])
        return cls(states, initial, frozenset(accepting),
                   {key: tuple(sorted(destinations)) for key, destinations in edges.items()})


def parse(value):
    fields(value, ("alphabet", "left", "right"), "input")
    alphabet = names(value["alphabet"], "alphabet")
    return (alphabet, *(Machine.parse(value[side], set(alphabet), side) for side in ("left", "right")))


def reachable(alphabet, left, right):
    """Synchronize only matching symbols, keeping every nondeterministic branch."""
    parent = {p: None for p in product(left.initial, right.initial)}
    queue = deque(parent)
    graph = {}
    while queue:
        state = queue.popleft()
        edges = graph[state] = []
        for symbol in alphabet:
            for target in product(left.edges.get((state[0], symbol), ()),
                                  right.edges.get((state[1], symbol), ())):
                edges.append((symbol, target))
                if target not in parent:
                    parent[target] = (state, symbol)
                    queue.append(target)
    return graph, parent


def components(graph):
    """Iterative Kosaraju. Preserve the DFS finishing order, including dead ends."""
    reverse = {state: [] for state in graph}
    for state, edges in graph.items():
        for _, target in edges:
            reverse[target].append(state)
    visited, finished = set(), []
    for state in graph:
        if state in visited:
            continue
        visited.add(state)
        stack = [(state, iter(graph[state]))]
        while stack:
            vertex, edges = stack[-1]
            edge = next(edges, None)
            if edge is None:
                finished.append(vertex)
                stack.pop()
            elif edge[1] not in visited:
                visited.add(edge[1])
                stack.append((edge[1], iter(graph[edge[1]])))
    pending = set(graph)
    for state in reversed(finished):
        if state not in pending:
            continue
        group, stack = [], [state]
        pending.remove(state)
        while stack:
            vertex = stack.pop()
            group.append(vertex)
            for neighbor in reverse[vertex]:
                if neighbor in pending:
                    stack.append(neighbor)
                    pending.remove(neighbor)
        yield sorted(group)



def trace(parent, target):
    """Unroll labeled predecessors into a path (first state, labeled destinations)."""
    tail = []
    state = target
    while parent[state] is not None:
        previous, symbol = parent[state]
        tail.append((symbol, state))
        state = previous
    return state, list(reversed(tail))


def path_inside(graph, allowed, source, target):
    queue, parent = deque([source]), {source: None}
    while queue:
        current = queue.popleft()
        if current == target:
            return trace(parent, target)[1]
        for symbol, neighbor in graph[current]:
            if neighbor in allowed and neighbor not in parent:
                parent[neighbor] = (current, symbol)
                queue.append(neighbor)
    raise RuntimeError("SCC path construction failed")


def segment(start, steps):
    states = [start, *(target for symbol, target in steps)]
    return {"symbols": [symbol for symbol, target in steps],
            "left": [p[0] for p in states], "right": [p[1] for p in states]}


def make_witness(graph, parent, group, left_mark, right_mark):
    allowed = set(group)
    start, stem = trace(parent, left_mark)
    if left_mark != right_mark:
        loop = (path_inside(graph, allowed, left_mark, right_mark)
                + path_inside(graph, allowed, right_mark, left_mark))
    else:
        # A nonempty cycle still has to be taken when both marks coincide.
        first = next(edge for edge in graph[left_mark] if edge[1] in allowed)
        loop = [first] + path_inside(graph, allowed, first[1], left_mark)
    # Move the boundary left while the actual labeled pair-run follows the
    # same cycle backwards. Rotation preserves both projected infinite runs.
    positions = [left_mark, *(dest for _, dest in loop[:-1])]
    offset = 0
    while stem:
        previous = (offset - 1) % len(loop)
        source = stem[-2][1] if len(stem) > 1 else start
        if stem[-1] != loop[previous] or source != positions[previous]:
            break
        stem.pop()
        offset = previous
    return {"prefix": segment(start, stem),
            "loop": segment(positions[offset], loop[offset:] + loop[:offset])}


def verify(problem, witness):
    """Check a supplied certificate directly against the two source machines."""
    alphabet, left, right = problem
    fields(witness, ("prefix", "loop"), "witness")
    for name, part in witness.items():
        fields(part, ("symbols", "left", "right"), f"witness.{name}")
        symbols = part["symbols"]
        if not isinstance(symbols, list) or not all(isinstance(s, str) and s in alphabet for s in symbols):
            raise ValueError(f"{name}: expected symbols from the alphabet")
        if name == "loop" and not symbols:
            raise ValueError("loop must consume at least one symbol")
        for side, machine in (("left", left), ("right", right)):
            states = part[side]
            if (not isinstance(states, list) or len(states) != len(symbols) + 1
                    or not all(isinstance(s, str) for s in states)):
                raise ValueError(f"{name}.{side}: expected one more state than symbols")
            for i, (state, symbol, dest) in enumerate(zip(states, symbols, states[1:])):
                if dest not in machine.edges.get((state, symbol), ()):
                    raise ValueError(f"{name}.{side}[{i}]: no transition {state!r} --{symbol!r}--> {dest!r}")
    for side, machine in (("left", left), ("right", right)):
        prefix, loop = witness["prefix"][side], witness["loop"][side]
        if prefix[0] not in machine.initial:
            raise ValueError(f"prefix.{side}: expected initial state")
        if prefix[-1] != loop[0] or loop[-1] != loop[0]:
            raise ValueError(f"loop.{side}: prefix must join a closed run")
        if machine.accepting.isdisjoint(loop[:-1]):
            raise ValueError(f"loop.{side}: no accepting state visited")


def replay_text(problem, witness, cycles):
    """Render the verified trace with visit marks after each consumed symbol."""
    def state(side, name):
        text = json.dumps(name, ensure_ascii=False)
        return text + ("*" if name in side.accepting else "")

    def row(phase, index, symbol, l, r):
        return f"{phase}\t{index}\t{symbol}\t{state(problem[1], l)}\t{state(problem[2], r)}"

    lines = ["Verified common infinite word. * marks an accepting state.",
             "phase\tstep\tsymbol\tleft\tright"]
    parts = [("prefix", witness["prefix"])]
    parts.extend((f"loop {i + 1}", witness["loop"]) for i in range(cycles))
    for phase, part in parts:
        lines.append(row(phase, 0, "·", part["left"][0], part["right"][0]))
        for i, symbol in enumerate(part["symbols"], 1):
            lines.append(row(phase, i, json.dumps(symbol, ensure_ascii=False),
                             part["left"][i], part["right"][i]))
    return "\n".join(lines)


def summary(problem, report):
    if report["verdict"] == "nonempty":
        witness = report["witness"]
        def word(part):
            return " ".join(json.dumps(s, ensure_ascii=False) for s in part["symbols"]) or "ε"
        return (f"NONEMPTY   {word(witness['prefix'])} · ({word(witness['loop'])})^ω\n"
                + replay_text(problem, witness, 1))
    lines = [f"EMPTY   {report['reachable_states']} reachable pairs in {len(report['components'])} components"]
    if not report["components"]:
        lines.append("There is no initial state pair.")
    graph, parent = reachable(*problem)
    discovery = {p: i for i, p in enumerate(parent)}
    def label(value):
        return json.dumps(value, ensure_ascii=False)

    def draw(source, symbol, destination):
        return f"{label(source)} --{label(symbol)}--> {label(destination)}"

    for index, comp in enumerate(report["components"], 1):
        group = {tuple(p) for p in comp["states"]}
        states = label(comp["states"])
        lines.append(f"{index}. {states}  —  {', '.join(comp['excluded_by'])}")
        first = min(group, key=discovery.__getitem__)
        if parent[first] is None:
            lines.append(f"   initial pair: {label(first)}")
        else:
            source, symbol = parent[first]
            lines.append("   entry: " + draw(source, symbol, first))
        examples = {}
        for state in sorted(group):
            for symbol, target in graph[state]:
                kind = "internal" if target in group else "exit"
                if kind not in examples:
                    examples[kind] = draw(state, symbol, target)
        for kind, example in examples.items():
            lines.append(f"   {kind}: {example}")
        if not examples:
            if problem[0]:
                symbol = problem[0][0]
                blocked = [side for coordinate, (side, machine) in enumerate(zip(("left", "right"), problem[1:]))
                           if not machine.edges.get((first[coordinate], symbol))]
                lines.append(f"   blocked at {label(first)} on {label(symbol)}: {' and '.join(blocked)}")
            else:
                lines.append("   no outgoing symbol: the alphabet is empty")
        for i, (side, machine) in enumerate(zip(("left", "right"), problem[1:])):
            if not comp[f"{side}_marks"]:
                values = sorted({state[i] for state in group})
                lines.append(f"   {side} projection {label(values)} misses "
                             f"{side} accepting states {label(sorted(machine.accepting))}")
    return "\n".join(lines)


def solve(problem):
    alphabet, left, right = problem
    graph, parent = reachable(alphabet, left, right)
    report = {"verdict": "empty", "reachable_states": len(graph),
              "reachable_edges": sum(map(len, graph.values())), "components": []}
    for group in components(graph):
        anchor = group[0]
        cyclic = len(group) > 1 or any(target == anchor for _, target in graph[anchor])
        left_hits = [p for p in group if p[0] in left.accepting]
        right_hits = [p for p in group if p[1] in right.accepting]
        reasons = [reason for test, reason in [(cyclic, "no cycle"), (left_hits, "no left acceptance"),
                                                (right_hits, "no right acceptance")] if not test]
        report["components"].append({"states": group, "cyclic": cyclic, "left_marks": left_hits,
                                     "right_marks": right_hits, "excluded_by": reasons})
        if not reasons and "witness" not in report:
            report["verdict"] = "nonempty"
            report["witness"] = make_witness(graph, parent, group, left_hits[0], right_hits[0])
            verify(problem, report["witness"])
    return report


def read_json(path):
    raw = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    return json.loads(raw)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    check = subs.add_parser("solve", help="decide whether a common infinite word exists")
    check.add_argument("input", help="JSON input file, or - for stdin")
    check.add_argument("--text", action="store_true", help="show a compact classroom trace")
    replay = subs.add_parser("replay", help="verify either verdict and replay a positive witness")
    replay.add_argument("input", help="original pair of automata")
    replay.add_argument("result", help="saved solve result (JSON)")
    replay.add_argument("--cycles", type=int, default=2, help="number of loop repetitions (1–100)")
    args = parser.parse_args(argv)
    try:
        problem = parse(read_json(args.input))
        if args.command == "replay":
            if not 1 <= args.cycles <= 100:
                raise ValueError("--cycles must be between 1 and 100")
            if args.input == args.result == "-":
                raise ValueError("only one input may use stdin")
            report = read_json(args.result)
            if not isinstance(report, dict):
                raise ValueError("expected a solve report")
            if report.get("verdict") == "empty":
                verify_empty(problem, report)
                print("Verified empty intersection.")
                print(summary(problem, report))
            elif report.get("verdict") == "nonempty":
                witness = report.get("witness")
                verify(problem, witness)
                print(replay_text(problem, witness, args.cycles))
            else:
                raise ValueError("unknown report verdict")
        else:
            answer = solve(problem)
            print(summary(problem, answer) if args.text else json.dumps(answer, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError) as exc:
        print(f"crossing: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
