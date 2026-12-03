#!/usr/bin/env python3
"""Decide the intersection of two explicit, state-based Büchi automata."""
import argparse
from collections import defaultdict, deque
from dataclasses import dataclass
from itertools import product
import json
from pathlib import Path
import sys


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
        if not reasons:
            report["verdict"] = "nonempty"
    return report


def read_json(path):
    raw = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    return json.loads(raw)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    check = subs.add_parser("solve", help="decide whether a common infinite word exists")
    check.add_argument("input", help="JSON input file, or - for stdin")
    args = parser.parse_args(argv)
    try:
        answer = solve(parse(read_json(args.input)))
        print(json.dumps(answer, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError) as exc:
        print(f"crossing: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
