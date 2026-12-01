"""Explain which branch outcomes force a basic block to execute."""
import argparse
import json
import sys
from collections import deque
from pathlib import Path


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def read_cfg(data):
    if not isinstance(data, dict) or set(data) != {"entry", "blocks"}:
        raise ValueError("expected a JSON object with entry and blocks")
    blocks, entry = data["blocks"], data["entry"]
    if not isinstance(blocks, dict) or not isinstance(entry, str) or entry not in blocks:
        raise ValueError("entry must name a declared block")
    for name, children in blocks.items():
        if not name.strip() or any(ord(c) < 32 for c in name):
            raise ValueError("block names must be nonblank and contain no control characters")
        if not isinstance(children, list) or any(not isinstance(c, str) or c not in blocks for c in children):
            raise ValueError(f"successors of {name!r} must be an array of declared block names")
        if len(set(children)) != len(children):
            raise ValueError(f"duplicate successor at {name!r}")
    return entry, {name: sorted(children) for name, children in sorted(blocks.items())}


def reach(graph, seeds, forbidden=None):
    seen = {node for node in seeds if node != forbidden}
    stack = list(seen)
    while stack:
        for child in graph[stack.pop()]:
            if child != forbidden and child not in seen:
                seen.add(child)
                stack.append(child)
    return seen


def all_paths_hit(graph, predecessors, targets):
    """Least fixed point of target OR (nonterminal AND all successors settled)."""
    rank = {node: 0 for node in targets}
    queue = deque(rank)
    waiting = {n: len(children) for n, children in graph.items()}
    while queue:
        node = queue.popleft()
        for parent in predecessors[node]:
            if parent in rank:
                continue
            waiting[parent] -= 1
            if waiting[parent] == 0:
                rank[parent] = 1 + max(rank[c] for c in graph[parent])
                queue.append(parent)
    return rank


def shortest_path(graph, start, predicate):
    parents = {start: None}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        if predicate(node):
            path = []
            while node is not None:
                path.append(node)
                node = parents[node]
            return path[::-1]
        for child in graph[node]:
            if child not in parents:
                parents[child] = node
                queue.append(child)
    raise RuntimeError("missing promised path")


class Analysis:
    def __init__(self, entry, blocks):
        self.entry = entry
        live = reach(blocks, [entry])
        self.ignored = sorted(set(blocks) - live)
        self.graph = {n: blocks[n] for n in sorted(live)}
        self.exits = [n for n in self.graph if not self.graph[n]]
        pred = {n: [] for n in self.graph}
        for n, children in self.graph.items():
            for c in children:
                pred[c].append(n)
        self.can_exit = reach(pred, self.exits)
        self.must_exit = set(all_paths_hit(self.graph, pred, self.exits))
        self.ranks = {t: all_paths_hit(self.graph, pred, [t]) for t in self.graph}
        # In a CFG with one synthetic exit, delete t and see who still reaches a real exit.
        self.finite = {n: [] for n in sorted(self.can_exit)}
        for target in sorted(self.can_exit):
            avoids = reach(pred, self.exits, forbidden=target)
            for n in self.can_exit - avoids:
                self.finite[n].append(target)

    def dependent_rows(self):
        for controller, children in self.graph.items():
            if len(children) < 2:
                continue
            for target, ranks in self.ranks.items():
                force = [c for c in children if c in ranks]
                if force and len(force) < len(children):
                    yield dict(controller=controller, target=target, forcing=force,
                               allowing_avoidance=[c for c in children if c not in ranks])

    def report(self):
        # Strict postdominators form an ancestor chain on the exit-reaching subgraph.
        parents = {n: max((t for t in targets if t != n),
                          key=lambda t: len(self.finite[t]), default=None)
                   for n, targets in self.finite.items()}
        return dict(entry=self.entry, unreachable=self.ignored, exits=self.exits,
                    termination={n: ("always_exits" if n in self.must_exit else
                                     "may_exit_or_diverge" if n in self.can_exit else "never_exits")
                                 for n in self.graph},
                    exit_postdominators=self.finite, exit_forest_parent=parents,
                    maximal_postdominators={n: [t for t, r in self.ranks.items() if n in r]
                                            for n in self.graph},
                    control_dependence=list(self.dependent_rows()))

    def avoid(self, start, ranks):
        path = []
        visited = {}
        node = start
        while node not in visited:
            visited[node] = len(path)
            path.append(node)
            if not self.graph[node]:
                return dict(kind="exit", path=path)
            node = next(c for c in self.graph[node] if c not in ranks)
        i = visited[node]
        return dict(kind="lasso", stem=path[:i], cycle=path[i:] + [node])

    def explain(self, controller, target):
        if controller not in self.graph or target not in self.graph:
            raise ValueError("explanation requires two reachable, declared blocks")
        ranks = self.ranks[target]
        outcomes = []
        for c in self.graph[controller]:
            if c in ranks:
                witness = dict(kind="hit", path=shortest_path(self.graph, c, lambda n: n == target),
                               worst_case_edges=ranks[c])
            else:
                witness = self.avoid(c, ranks)
            outcomes.append(dict(successor=c, forces_target=c in ranks, witness=witness))
        return dict(controller=controller, target=target,
                    dependent=len({o["forces_target"] for o in outcomes}) == 2,
                    successors=outcomes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="operation", required=True)
    for name, desc in [("report", "export sets, forest and controlling outcomes"),
                       ("explain", "explain a controller-target pair, including a negative result")]:
        sub = subs.add_parser(name, help=desc)
        sub.add_argument("graph", help="UTF-8 JSON graph or - for standard input")
        if name == "explain":
            sub.add_argument("controller")
            sub.add_argument("target")
    args = parser.parse_args()
    try:
        raw = sys.stdin.read() if args.graph == "-" else Path(args.graph).read_text(encoding="utf-8")
        analysis = Analysis(*read_cfg(json.loads(raw, object_pairs_hook=unique_pairs)))
        result = analysis.report() if args.operation == "report" else analysis.explain(args.controller, args.target)
        print(json.dumps(result, ensure_ascii=True, indent=2))
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"exit-witness: {exc}\n")


if __name__ == "__main__":
    main()
