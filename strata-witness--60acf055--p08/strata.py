"""Source-preserving checks for a context relationship register. Python 3.9+."""
import argparse
import csv
import hashlib
import io
import json
import os
import sys
from collections import defaultdict, deque
from pathlib import Path
from tempfile import TemporaryDirectory

KINDS = {
    "before": ("before", "earlier than", "below", "早于"),
    "after": ("after", "later than", "above", "晚于"),
    "equal": ("equal", "equals", "same as", "等同"),
    "context": ("context", "登记"),
}
VOCAB = {word: kind for kind, words in KINDS.items() for word in words}
REQUIRED = {"left", "relation", "right", "source"}


def read_rows(data):
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    headers = next(reader, [])
    if len(headers) != len(set(headers)) or "" in headers or not REQUIRED <= set(headers):
        raise ValueError("header needs unique named columns including left,relation,right,source")
    rows = []
    while True:
        start = reader.line_num + 1
        cells = next(reader, None)
        if cells is None:
            break
        if not cells:
            continue
        if len(cells) != len(headers):
            raise ValueError(f"line {start}: expected {len(headers)} fields, got {len(cells)}")
        fields = dict(zip(headers, cells))
        a, b, source = (fields[k].strip() for k in ("left", "right", "source"))
        term = " ".join(fields["relation"].lower().split())
        kind = VOCAB.get(term)
        if not kind:
            raise ValueError(f"line {start}: unknown relation {term!r}")
        if not a or not source or (kind == "context") != (b == ""):
            raise ValueError(f"line {start}: left and source required; only context has blank right")
        if any(ord(c) < 32 or ord(c) == 127 for c in a + b):
            raise ValueError(f"line {start}: control character in context identifier")
        if kind == "after":
            a, b, kind = b, a, "before"
        rows.append(dict(line=start, end_line=reader.line_num, fields=fields, kind=kind, a=a, b=b))
    if not rows:
        raise ValueError("no observations")
    return rows


class Groups:
    def __init__(self, nodes):
        self.parent = {n: n for n in nodes}

    def find(self, n):
        while n != self.parent[n]:
            self.parent[n] = self.parent[self.parent[n]]
            n = self.parent[n]
        return n

    def join(self, a, b):
        a, b = sorted((self.find(a), self.find(b)))
        self.parent[b] = a


def strongly_connected(graph):
    reverse = {n: [] for n in graph}
    for a in graph:
        for b in graph[a]:
            reverse[b].append(a)
    done, order = set(), []
    for root in graph:
        if root in done:
            continue
        done.add(root)
        stack = [(root, iter(graph[root]))]
        while stack:
            node, children = stack[-1]
            nxt = next(children, None)
            if nxt is None:
                order.append(node)
                stack.pop()
            elif nxt not in done:
                done.add(nxt)
                stack.append((nxt, iter(graph[nxt])))
    done.clear()
    for root in reversed(order):
        if root in done:
            continue
        part, pending = [], [root]
        done.add(root)
        while pending:
            node = pending.pop()
            part.append(node)
            for prev in reverse[node]:
                if prev not in done:
                    done.add(prev)
                    pending.append(prev)
        yield sorted(part)


def reduce_dag(graph):
    indegree = dict.fromkeys(graph, 0)
    for children in graph.values():
        for b in children:
            indegree[b] += 1
    ready = deque(n for n in graph if not indegree[n])
    rank = {}
    while ready:
        n = ready.popleft()
        rank[n] = len(rank)
        for b in graph[n]:
            indegree[b] -= 1
            if indegree[b] == 0:
                ready.append(b)
    assert len(rank) == len(graph)
    retained = set()
    for a, children in graph.items():
        ordered = sorted(children, key=rank.__getitem__)
        covered = set()
        for i, b in enumerate(ordered):
            if b in covered:
                continue
            retained.add((a, b))
            if i + 1 == len(ordered):
                continue
            pending = [b]
            while pending:
                n = pending.pop()
                if n not in covered:
                    covered.add(n)
                    pending.extend(graph[n])
    return retained


def step(a, b, line, kind):
    return {"from": a, "to": b, "line": line, "relation": kind}


def source_graph(rows, groups, allowed):
    graph = defaultdict(list)
    for r in rows:
        a, b, kind, line = (r[k] for k in ("a", "b", "kind", "line"))
        if kind == "equal":
            graph[a].append(step(a, b, line, kind))
            graph[b].append(step(b, a, line, kind))
        elif kind == "before" and (groups[a], groups[b]) in allowed:
            graph[a].append(step(a, b, line, kind))
    return graph


def shortest(graph, start, end):
    # In each adjacency list the source CSV line order breaks equal-length ties.
    seen = {start: None}
    queue = deque([start])
    while queue:
        at = queue.popleft()
        if at == end:
            path = []
            while at != start:
                edge = seen[at]
                path.append(edge)
                at = edge["from"]
            return path[::-1]
        for edge in graph[at]:
            nxt = edge["to"]
            if nxt not in seen:
                seen[nxt] = edge
                queue.append(nxt)
    raise AssertionError(f"missing evidence path {start!r} to {end!r}")


def analyze(data):
    rows = read_rows(data)
    nodes = sorted({n for r in rows for n in (r["a"], r["b"]) if n})
    sets = Groups(nodes)
    for r in rows:
        if r["kind"] == "equal":
            sets.join(r["a"], r["b"])
    groups = {n: sets.find(n) for n in nodes}
    members = defaultdict(list)
    for n in nodes:
        members[groups[n]].append(n)
    support = defaultdict(list)
    for r in rows:
        if r["kind"] == "before":
            support[(groups[r["a"]], groups[r["b"]])].append(r)
    graph = {g: [] for g in members}
    for a, b in sorted(support):
        graph[a].append(b)
    components = sorted(c for c in strongly_connected(graph) if len(c) > 1 or (c[0], c[0]) in support)
    disputed = {g for c in components for g in c}
    safe = {a: [b for b in graph[a] if b not in disputed] for a in graph if a not in disputed}
    retained = reduce_dag(safe)
    original = source_graph(rows, groups, support)
    reduced = source_graph(rows, groups, retained)
    conflict_index = {g: i for i, c in enumerate(components) for g in c}
    conflicts = [{"groups": c, "witnesses": []} for c in components]
    edges = []
    for (a, b), claims in sorted(support.items()):
        edge = {"earlier": a, "later": b, "lines": [r["line"] for r in claims]}
        if a in disputed and conflict_index[a] == conflict_index.get(b):
            edge["status"] = "disputed"
            witnesses = conflicts[conflict_index[a]]["witnesses"]
            for r in claims:
                arc = step(r["a"], r["b"], r["line"], "before")
                trail = [arc] + shortest(original, r["b"], r["a"])
                witnesses.append({"line": r["line"], "steps": trail})
        elif a in disputed or b in disputed:
            edge["status"] = "withheld"
        elif (a, b) in retained:
            edge["status"] = "kept"
        else:
            edge["status"] = "redundant"
            edge["alternatives"] = [
                {"line": r["line"], "steps": shortest(reduced, r["a"], r["b"])} for r in claims
            ]
        edges.append(edge)
    return {"format": "strata-witness/1", "snapshot_sha256": hashlib.sha256(data).hexdigest(),
            "rows": rows, "groups": dict(members), "conflicts": conflicts, "edges": edges,
            "matrix_groups": sorted(safe)}


def to_dot(report):
    quote = lambda s: json.dumps(s, ensure_ascii=False)
    lines = ['digraph matrix {', '  rankdir=BT;', '  node [shape=box];',
             '  labelloc="t";', '  label="Earlier below · retained sequence";']
    for g in report["matrix_groups"]:
        label = " = ".join(report["groups"][g])
        lines.append(f"  {quote(g)} [label={quote(label)}];")
    for edge in report["edges"]:
        if edge["status"] == "kept":
            lines.append(f'  {quote(edge["earlier"])} -> {quote(edge["later"])};')
    return "\n".join(lines + ["}", ""])


def to_text(report):
    rows = {r["line"]: r for r in report["rows"]}
    result = [f"STRATA WITNESS   source SHA-256 {report['snapshot_sha256']}",
              f"{len(rows)} observations | {len(report['groups'])} groups | "
              f"{len(report['conflicts'])} conflicting components",
              "Arrows run earlier -> later. Equal joins explicitly recorded portions of one unit."]

    def trail(title, witness):
        result.append(f"  {title} L{witness['line']}")
        for s in witness["steps"]:
            rec = rows[s["line"]]
            result.append(f"    {s['from']} {s['relation']} {s['to']}   "
                          f"L{s['line']} [{rec['fields']['source']}]")

    for c in report["conflicts"]:
        result.append("\nCONFLICT   " + ", ".join(c["groups"]))
        for w in c["witnesses"]:
            trail("closed witness for", w)
    for e in report["edges"]:
        result.append(f"\n{e['status'].upper()}   {e['earlier']} -> {e['later']}  "
                      + ", ".join(f"L{n}" for n in e["lines"]))
        for w in e.get("alternatives", []):
            trail("replacement for", w)
    result.append("\nMATRIX GROUPS")
    result.extend("  " + " = ".join(report["groups"][g]) for g in report["matrix_groups"])
    return "\n".join(result) + "\n"


def publish(data, report, out):
    if os.path.lexists(out):
        raise ValueError(f"destination already exists: {out}; choose a new directory")
    with TemporaryDirectory(dir=out.parent, prefix=".strata-") as tmp:
        work = Path(tmp) / "bundle"
        work.mkdir()
        (work / "input.csv").write_bytes(data)
        for name, content in (("audit.json", json.dumps(report, ensure_ascii=False, indent=2) + "\n"),
                              ("matrix.dot", to_dot(report)), ("review.txt", to_text(report))):
            (work / name).write_bytes(content.encode())
        work.rename(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="UTF-8 register with source references")
    parser.add_argument("--out", required=True, type=Path, help="new bundle directory")
    args = parser.parse_args()
    try:
        data = args.csv.read_bytes()
        report = analyze(data)
        publish(data, report, args.out)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"strata: {exc}", file=sys.stderr)
        return 2
    print(to_text(report), end="")
    print(f"\nSaved input.csv, audit.json, review.txt, matrix.dot in {args.out}")
    return 1 if report["conflicts"] else 0


if __name__ == "__main__":
    sys.exit(main())
