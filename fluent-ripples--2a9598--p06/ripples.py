"""Compare Fluent patterns, retain reference sites and recover impact witnesses offline."""
from __future__ import annotations

import argparse
import bisect
from collections import defaultdict, deque
import hashlib
import json
import os
from itertools import islice
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))
from fluent.syntax import FluentParser, ast

FORMAT = "fluent-ripples/1"
SIDES = ("old", "new")


class InputError(ValueError):
    pass


def location_text(site):
    return f"{site['file']}:{site['line']}:{site['column']}"


class Source:
    def __init__(self, path, text):
        self.path = path
        self.text = text
        self.starts = [0] + [i + 1 for i, char in enumerate(text) if char == "\n"]

    def locate(self, offset):
        index = bisect.bisect_right(self.starts, offset) - 1
        return {"file": self.path, "line": index + 1, "column": offset - self.starts[index] + 1}


def bundle_files(root):
    if root.is_file() and root.suffix == ".ftl":
        return [(root.name, root)]
    if not root.is_dir():
        raise InputError(f"expected an FTL file or directory: {root}")

    def fail(error):
        raise error

    files = []
    for directory, _, names in os.walk(root, onerror=fail):
        for name in names:
            if name.endswith(".ftl"):
                path = Path(directory, name)
                files.append((path.relative_to(root).as_posix(), path))
    return sorted(files)


def compact_json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(compact_json(value).encode()).hexdigest()


def read_pattern(source, symbol, pattern, edges):
    """Project each variant into its own scope. Select headers remain in their parent."""
    scopes = {}

    def project_scope(pattern, scope):
        select_number = 0

        def project(node):
            nonlocal select_number
            if isinstance(node, list):
                return [project(item) for item in node]
            if not isinstance(node, ast.BaseNode):
                return node
            if isinstance(node, (ast.MessageReference, ast.TermReference)):
                target = ("-" if isinstance(node, ast.TermReference) else "") + node.id.name
                if node.attribute:
                    target += "." + node.attribute.name
                edges.append({"from": symbol, "to": target, "scope": scope,
                              "site": source.locate(node.span.start)})
            if isinstance(node, ast.SelectExpression):
                select_number += 1
                prefix = f"{scope}/s{select_number}"
                selector = project(node.selector)
                variants = []
                seen = set()
                for variant in node.variants:
                    key = variant.key
                    label = key.name if isinstance(key, ast.Identifier) else key.value
                    if label in seen:
                        raise InputError(f"{location_text(source.locate(key.span.start))}: duplicate variant [{label}]")
                    seen.add(label)
                    variants.append((label, variant.default))
                    project_scope(variant.value, f"{prefix}[{label}]")
                return {"type": "SelectExpression", "selector": selector, "variants": variants}
            result = {"type": type(node).__name__}
            result.update((name, project(value)) for name, value in vars(node).items() if name != "span")
            return result

        fingerprint = digest(project(pattern))
        excerpt = source.text[pattern.span.start:pattern.span.end]
        scopes[scope] = {"fingerprint": fingerprint, "site": source.locate(pattern.span.start),
                         "excerpt": excerpt if len(excerpt) <= 160 else excerpt[:159] + "…"}

    project_scope(pattern, "value")
    return scopes


def load_bundle(root, side=None):
    files = bundle_files(Path(root))
    parser = FluentParser(with_spans=True)
    entries, defs, scopes, edges = {}, {}, {}, []
    for relative, path in files:
        # Decode before dropping the BOM so diagnostic offsets address the original file.
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as error:
            label = f"{side} bundle " if side else ""
            raise UnicodeError(f"{label}{relative}: invalid UTF-8 at byte {error.start} (0-based): {error.reason}") from error
        text = text.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
        source = Source(relative, text)
        for entry in parser.parse(source.text).body:
            if isinstance(entry, ast.Junk):
                ann = entry.annotations[0]
                raise InputError(f"{location_text(source.locate(ann.span.start))}: {ann.code} {ann.message}")
            if not isinstance(entry, (ast.Term, ast.Message)):
                continue
            key = ("-" if isinstance(entry, ast.Term) else "") + entry.id.name
            site = source.locate(entry.id.span.start)
            if key in entries:
                raise InputError(f"{location_text(site)}: duplicate {key} (first at {location_text(entries[key])})")
            entries[key] = site
            fields = [(key, entry.id, entry.value)] if entry.value else []
            fields.extend((key + "." + attr.id.name, attr.id, attr.value) for attr in entry.attributes)
            for symbol, ident, pattern in fields:
                location = source.locate(ident.span.start)
                if symbol in defs:
                    raise InputError(f"{location_text(location)}: duplicate {symbol}")
                defs[symbol] = location
                scopes[symbol] = read_pattern(source, symbol, pattern, edges)

    edges.sort(key=lambda e: (e["from"], e["to"], e["site"]["file"], e["site"]["line"], e["site"]["column"]))
    data = {"files": [relative for relative, _ in files], "definitions": defs, "edges": edges,
            "unresolved": [i for i, edge in enumerate(edges) if edge["to"] not in defs]}
    return scopes, data


COUNT_LIMIT = 10**18


def reverse_edges(graph):
    reverse = defaultdict(list)
    for i, edge in enumerate(graph["edges"]):
        reverse[edge["to"]].append(i)
    return reverse


def shortest(graph, reverse, seed, *, alternatives=False):
    """BFS layers supply both the canonical witness and optional shortest-path DAG."""
    first = {seed: None}
    depth = {seed: 0}
    choices = {seed: []} if alternatives else {}
    counts = {seed: 1} if alternatives else {}
    queue = deque([seed])
    while queue:
        target = queue.popleft()
        step = depth[target] + 1
        for index in reverse[target]:
            caller = graph["edges"][index]["from"]
            if caller not in first:
                first[caller] = index
                depth[caller] = step
                queue.append(caller)
                if alternatives:
                    choices[caller] = []
                    counts[caller] = 0
            if alternatives and depth[caller] == step:
                choices[caller].append(index)
                counts[caller] = min(COUNT_LIMIT + 1, counts[caller] + counts[target])
    return first, choices, counts


def routes(graph, seeds):
    reverse = reverse_edges(graph)
    return {seed: shortest(graph, reverse, seed)[0] for seed in seeds if seed in graph["definitions"]}


def witnesses(edges, choices, start, seed):
    """Lazily enumerate edge-index paths. Each step moves one layer towards the source."""
    if start == seed:
        yield ()
        return
    path = []
    stack = [iter(choices[start])]
    while stack:
        index = next(stack[-1], None)
        if index is None:
            stack.pop()
            if path:
                path.pop()
            continue
        path.append(index)
        target = edges[index]["to"]
        if target == seed:
            yield tuple(path)
            path.pop()
        else:
            stack.append(iter(choices[target]))


def chain_text(graph, indices):
    steps = []
    for index in indices:
        edge = graph["edges"][index]
        steps.append(f" --[{edge['scope']} @ {location_text(edge['site'])}]--> {edge['to']}")
    return "".join(steps)


def primary_witness(graph, tree, field, seed):
    while field != seed:
        index = tree[field]
        yield index
        field = graph["edges"][index]["to"]


def compare(before, after):
    old, old_graph = load_bundle(before, "old")
    new, new_graph = load_bundle(after, "new")
    changes = {}
    for key in sorted(old.keys() | new.keys()):
        a, b = old.get(key, {}), new.get(key, {})
        changed_scopes = []
        for scope in sorted(a.keys() | b.keys()):
            x, y = a.get(scope), b.get(scope)
            if x and y and x["fingerprint"] == y["fingerprint"]:
                continue
            changed_scopes.append({"scope": scope, "old": x, "new": y})
        if changed_scopes:
            kind = "added" if key not in old else "removed" if key not in new else "modified"
            changes[key] = {"kind": kind, "scopes": changed_scopes}
    graphs = {"old": old_graph, "new": new_graph}
    return {"format": FORMAT, "changes": changes, "graphs": graphs,
            "routes": {side: routes(graph, changes) for side, graph in graphs.items()}}


def save_report(path, report):
    path = Path(path)
    if path.suffix.lower() != ".json":
        raise InputError("saved reports require a .json filename")
    package = {"sha256": digest(report), "report": report}
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as tmp:
            temp_name = tmp.name
            json.dump(package, tmp, ensure_ascii=False, indent=2)
            tmp.write("\n")
        os.replace(temp_name, path)
    finally:
        if temp_name is not None:
            Path(temp_name).unlink(missing_ok=True)


def open_report(path):
    obj = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(obj, dict) or not isinstance(obj.get("report"), dict):
        raise InputError("expected a saved Fluent Ripples report")
    report = obj["report"]
    if report.get("format") != FORMAT:
        raise InputError("unsupported report format")
    if obj.get("sha256") != digest(report):
        raise InputError("report checksum mismatch")
    if not all(isinstance(report.get(k), dict) for k in ("graphs", "changes", "routes")):
        raise InputError("incomplete report")
    return report


def display(report, *, source=None, message=None, side=None, paths=None):
    changes = report["changes"]
    sides = (side,) if side else SIDES
    if source and source not in changes:
        raise InputError(f"no changed source named {source}")
    if message and not any(message in report["graphs"][s]["definitions"] for s in SIDES):
        raise InputError(f"unknown message field {message}")
    if message and message.startswith("-"):
        raise InputError("--message expects a public message or attribute")
    lines = [f"Fluent Ripples | {len(changes)} changed field(s)"]
    for name in sides:
        graph = report["graphs"][name]
        lines.append(f"{name}: {len(graph['files'])} FTL, {len(graph['definitions'])} fields, {len(graph['edges'])} refs")
        for index in graph["unresolved"]:
            edge = graph["edges"][index]
            lines.append(f"  ! unresolved {edge['to']} in {edge['from']} @ {location_text(edge['site'])}")
    reverse = {s: reverse_edges(report["graphs"][s]) for s in sides} if paths else {}
    matches = 0
    for seed in sorted(changes):
        if source and seed != source:
            continue
        change = changes[seed]
        section = []
        for name in sides:
            graph = report["graphs"][name]
            tree = report["routes"][name].get(seed)
            if tree is None or (message and message not in tree):
                continue
            public = sorted(key for key in tree if not key.startswith("-") and (not message or key == message))
            section.append(f"  {name} | {len(public)} public field(s)")
            if paths:
                _, choices, counts = shortest(graph, reverse[name], seed, alternatives=True)
            for key in public:
                definition = location_text(graph["definitions"][key])
                header = f"    {key} @ {definition}"
                if paths is None:
                    indices = primary_witness(graph, tree, key, seed)
                    section.append(header + chain_text(graph, indices))
                    continue
                count = counts[key]
                total = f">{COUNT_LIMIT}" if count > COUNT_LIMIT else str(count)
                section.append(f"{header} | {total} shortest site path(s) | showing {min(paths, count)}")
                for n, indices in enumerate(islice(witnesses(graph["edges"], choices, key, seed), paths), 1):
                    section.append(f"      #{n} {key}" + chain_text(graph, indices))
        if not section:
            continue
        matches += 1
        lines.append(f"\n{change['kind']} {seed}")
        for delta in change["scopes"]:
            for name in sides:
                item = delta[name]
                if item:
                    excerpt = json.dumps(item["excerpt"], ensure_ascii=False)
                    lines.append(f"  {name} {delta['scope']} @ {location_text(item['site'])} {excerpt}")
        lines.extend(section)
    if not matches:
        lines.append("No matching changed source.")
    return "\n".join(lines)


def path_limit(value):
    limit = int(value)
    if not 1 <= limit <= 50:
        raise argparse.ArgumentTypeError("expected a path limit from 1 to 50")
    return limit


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    compare_cmd = commands.add_parser("compare", help="compare two FTL bundles (files or directories)")
    compare_cmd.add_argument("before")
    compare_cmd.add_argument("after")
    compare_cmd.add_argument("--save", metavar="REPORT.json", help="atomically save the full comparison")
    show_cmd = commands.add_parser("show", help="reopen a saved report without its source files")
    show_cmd.add_argument("report")
    for cmd in (compare_cmd, show_cmd):
        cmd.add_argument("--paths", type=path_limit, metavar="K",
                         help="count shortest paths by reference site and show up to K per field (1-50)")
        cmd.add_argument("--side", choices=SIDES)
        cmd.add_argument("--source", help="changed field, e.g. --source=-brand")
        cmd.add_argument("--message", help="affected public message field, e.g. panel.title")
    args = parser.parse_args(argv)
    try:
        report = compare(args.before, args.after) if args.cmd == "compare" else open_report(args.report)
        output = display(report, source=args.source, message=args.message, side=args.side, paths=args.paths)
        if args.cmd == "compare" and args.save:
            save_report(args.save, report)
        print(output)
    except (InputError, OSError, UnicodeError, json.JSONDecodeError, RecursionError) as error:
        parser.exit(2, f"ripples: {error}\n")


if __name__ == "__main__":
    main()
