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


def csv_records(data, required):
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    headers = next(reader, [])
    if len(headers) != len(set(headers)) or "" in headers or not required <= set(headers):
        raise ValueError("header needs unique named columns including " + ", ".join(sorted(required)))
    while True:
        start = reader.line_num + 1
        cells = next(reader, None)
        if cells is None:
            break
        if not cells:
            continue
        if len(cells) != len(headers):
            raise ValueError(f"line {start}: expected {len(headers)} fields, got {len(cells)}")
        yield start, reader.line_num, dict(zip(headers, cells))


def check_id(name, line):
    if any(ord(c) < 32 or ord(c) == 127 for c in name):
        raise ValueError(f"line {line}: control character in context identifier")


def read_rows(data, allow_empty=False):
    rows = []
    for start, end, fields in csv_records(data, REQUIRED):
        a, b, source = (fields[k].strip() for k in ("left", "right", "source"))
        term = " ".join(fields["relation"].lower().split())
        kind = VOCAB.get(term)
        if not kind:
            raise ValueError(f"line {start}: unknown relation {term!r}")
        if not a or not source or (kind == "context") != (b == ""):
            raise ValueError(f"line {start}: left and source required; only context has blank right")
        check_id(a + b, start)
        if kind == "after":
            a, b, kind = b, a, "before"
        rows.append(dict(line=start, end_line=end, fields=fields, kind=kind, a=a, b=b))
    if not rows and not allow_empty:
        raise ValueError("no observations")
    return rows


def read_register(data):
    records = {}
    for start, end, fields in csv_records(data, {"context", "source"}):
        name = fields["context"].strip()
        if not name or not fields["source"].strip():
            raise ValueError(f"line {start}: context and source required")
        check_id(name, start)
        if name in records:
            first = records[name]["line"]
            raise ValueError(f"line {start}: duplicate context {name!r}; first appears on line {first}")
        records[name] = {"line": start, "end_line": end, "fields": fields}
    if not records:
        raise ValueError("no contexts in register")
    return records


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


def analyze(data, register=None):
    rows = read_rows(data, allow_empty=register is not None)
    observed = {n for r in rows for n in (r["a"], r["b"]) if n}
    inventory = None
    nodes = sorted(observed)
    if register is not None:
        try:
            inventory = read_register(register)
        except (ValueError, csv.Error) as exc:
            raise ValueError(f"register: {exc}") from exc
        if not observed <= inventory.keys():
            missing = [(r["line"], n) for r in rows for n in (r["a"], r["b"])
                       if n and n not in inventory]
            details = ", ".join(f"L{line} {name!r}" for line, name in missing)
            raise ValueError(f"unknown contexts in relationship CSV (check register): {details}")
        nodes = sorted(inventory)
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
    report = {"format": "strata-witness/1", "snapshot_sha256": hashlib.sha256(data).hexdigest(),
            "rows": rows, "groups": dict(members), "conflicts": conflicts, "edges": edges,
            "matrix_groups": sorted(safe)}
    if inventory is not None:
        report["register"] = {"sha256": hashlib.sha256(register).hexdigest(),
                              "contexts": inventory,
                              "register_only": sorted(inventory.keys() - observed)}
    return report


def display_id(name):
    if all(c.isalnum() or c in "._-" for c in name):
        return name
    return json.dumps(name, ensure_ascii=False)


def group_label(names):
    return " = ".join(display_id(name) for name in names)


def to_dot(report):
    quote = lambda s: json.dumps(s, ensure_ascii=False)
    lines = ['digraph matrix {', '  rankdir=BT;', '  node [shape=box];',
             '  labelloc="t";', '  label="Earlier below · retained sequence";']
    for g in report["matrix_groups"]:
        label = group_label(report["groups"][g])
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

    if "register" in report:
        register = report["register"]
        result.append(f"Register SHA-256 {register['sha256']} | {len(register['contexts'])} contexts")
        for name in register["register_only"]:
            record = register["contexts"][name]
            result.append(f"REGISTER ONLY   {display_id(name)}   "
                          f"register L{record['line']} [{record['fields']['source']}]")

    def trail(title, witness):
        result.append(f"  {title} L{witness['line']}")
        for s in witness["steps"]:
            rec = rows[s["line"]]
            result.append(f"    {display_id(s['from'])} {s['relation']} {display_id(s['to'])}   "
                          f"L{s['line']} [{rec['fields']['source']}]")

    for c in report["conflicts"]:
        result.append("\nCONFLICT   " + ", ".join(map(display_id, c["groups"])))
        for w in c["witnesses"]:
            trail("closed witness for", w)
    for e in report["edges"]:
        result.append(f"\n{e['status'].upper()}   {display_id(e['earlier'])} -> {display_id(e['later'])}  "
                      + ", ".join(f"L{n}" for n in e["lines"]))
        for w in e.get("alternatives", []):
            trail("replacement for", w)
    result.append("\nMATRIX GROUPS")
    result.extend("  " + group_label(report["groups"][g]) for g in report["matrix_groups"])
    return "\n".join(result) + "\n"


def publish(data, report, out, register=None):
    if os.path.lexists(out):
        raise ValueError(f"destination already exists: {out}; choose a new directory")
    with TemporaryDirectory(dir=out.parent, prefix=".strata-") as tmp:
        work = Path(tmp) / "bundle"
        work.mkdir()
        (work / "input.csv").write_bytes(data)
        if register is not None:
            (work / "register.csv").write_bytes(register)
        for name, content in (("audit.json", json.dumps(report, ensure_ascii=False, indent=2) + "\n"),
                              ("matrix.dot", to_dot(report)), ("review.txt", to_text(report))):
            (work / name).write_bytes(content.encode())
        work.rename(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="UTF-8 register with source references")
    parser.add_argument("--out", required=True, type=Path, help="new bundle directory")
    parser.add_argument("--register", type=Path, help="complete context inventory CSV (context,source)")
    args = parser.parse_args()
    try:
        data = args.csv.read_bytes()
        register = args.register.read_bytes() if args.register else None
        report = analyze(data, register)
        publish(data, report, args.out, register)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"strata: {exc}", file=sys.stderr)
        return 2
    print(to_text(report), end="")
    extra = ", register.csv" if register is not None else ""
    print(f"\nSaved input.csv{extra}, audit.json, review.txt, matrix.dot in {args.out}")
    return 1 if report["conflicts"] else 0


if __name__ == "__main__":
    sys.exit(main())
