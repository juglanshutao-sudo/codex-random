"""Audit a self-contained LDraw model against a physical-part catalogue."""
import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass, field
import io
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile


class BillError(ValueError):
    pass


def key(name):
    return name.strip().replace("\\", "/").casefold()


def color_id(raw, inherit=False):
    if re.fullmatch(r"0[xX]2[0-9a-fA-F]{6}", raw):
        return "0x" + raw[2:].upper()
    if re.fullmatch(r"[0-9]+", raw):
        color = str(int(raw))
        if color != "24" and (inherit or color != "16"):
            return color
    raise BillError(f"invalid physical color {raw!r} (16 inherits; 24 is an edge color)")


@dataclass
class Block:
    name: str
    kind: str = ""
    references: list = field(default_factory=list)
    issues: list = field(default_factory=list)


def parse_model(path):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    multi = any(re.match(r"^\s*0\s+(?:FILE|!DATA)(?:\s|$)", line, re.I) for line in lines)
    active = None if multi else Block(path.name)
    blocks = {} if multi else {key(path.name): active}
    names = set()
    for number, line in enumerate(lines, 1):
        header = line.strip().split(maxsplit=2)
        if not header:
            continue
        cmd = header[1].upper() if header[0] == "0" and len(header) > 1 else ""
        if cmd in {"FILE", "!DATA"}:
            if len(header) < 3 or key(header[2]) in names:
                raise BillError(f"line {number}: missing or duplicate {cmd} name")
            names.add(key(header[2]))
            active = None
            if cmd == "FILE":
                active = Block(header[2])
                blocks[key(active.name)] = active
            elif not blocks:
                raise BillError(f"line {number}: the first block is image data; give a model as root")
        elif cmd == "NOFILE":
            active = None
        elif active is None:
            continue
        elif cmd == "!LDRAW_ORG" and len(header) == 3:
            active.kind = header[2].split()[0].casefold().removeprefix("unofficial_")
        elif cmd in {"BUFEXCHG", "!LPUB", "CLEAR"} and (
                cmd != "!LPUB" or re.match(r"(?:PART|PLI|BOM)\s+(?:BEGIN|END)", header[-1], re.I)):
            active.issues.append(f"line {number}: unsupported parts/instruction directive {line.strip()}")
        elif header[0] == "1":
            fields = line.strip().split(maxsplit=14)
            try:
                if len(fields) != 15 or not all(math.isfinite(float(x)) for x in fields[2:14]):
                    raise BillError("expected color, 12 finite transform fields and a filename")
                color = color_id(fields[1], inherit=True)
                active.references.append((number, color, key(fields[14])))
            except ValueError as exc:
                active.issues.append(f"line {number}: invalid type-1 reference: {exc}")
    if not blocks:
        raise BillError("model contains no FILE blocks")
    return blocks


def load_catalog(path):
    if path.is_dir():
        return {key(item.name) for item in path.iterdir() if item.is_file() and item.suffix.lower() == ".dat"}
    return {key(line) for line in path.read_text(encoding="utf-8-sig").splitlines()
            if line.strip() and not line.lstrip().startswith("#")}


def load_stock(path):
    stock = Counter()
    if path:
        with path.open(newline="", encoding="utf-8-sig") as stream:
            reader = csv.DictReader(stream, strict=True)
            if reader.fieldnames != ["part", "color", "quantity"]:
                raise BillError("stock CSV needs the header part,color,quantity")
            for row in reader:
                if (None in row or None in row.values() or not row["part"].strip()
                        or not re.fullmatch(r"[0-9]+", row["quantity"].strip())):
                    raise BillError(f"stock line {reader.line_num}: expected part,color,nonnegative integer")
                stock[key(row["part"]), color_id(row["color"].strip())] += int(row["quantity"])
    return stock


def resolve(name, blocks, catalog):
    block = blocks.get(name)
    if block:
        if block.kind in {"subpart", "primitive", "48_primitive", "8_primitive"}:
            raise BillError(f"geometry component {name!r} is not a physical part")
        if block.kind == "model" or (not name.endswith(".dat") and block.kind not in {"part", "shortcut"}):
            return "assembly"
    if name in catalog:
        return "part"
    if name.endswith(".dat"):
        raise BillError(f"part absent from catalogue: {name}")
    raise BillError(f"missing submodel: {name}")


def location(path):
    return " > ".join(f"{model}:{line}" for model,line in path)


def ordered_graph(blocks, catalog, root):
    """Resolve each reachable FILE once and order parents before their children."""
    if root not in blocks:
        raise BillError(f"unknown root model: {root}")
    if resolve(root, blocks, catalog) != "assembly":
        raise BillError("root must be an assembly model")

    graph = {}
    finished = []
    active = set()
    path = []
    stack = []

    def enter(name):
        block = blocks[name]
        if block.issues:
            raise BillError(f"{location(path) or name}: {block.issues[0]}")
        active.add(name)
        graph[name] = []
        stack.append((name, iter(block.references)))

    enter(root)
    while stack:
        name, refs = stack[-1]
        ref = next(refs, None)
        if ref is None:
            active.remove(name)
            finished.append(name)
            stack.pop()
            if stack:
                path.pop()
            continue
        line, local, child = ref
        try:
            assembly = resolve(child, blocks, catalog) == "assembly"
            if assembly and child in active:
                raise BillError(f"recursive submodel: {child}")
        except BillError as exc:
            raise BillError(f"{location([*path, (name, line)])}: {exc}") from exc
        graph[name].append((line, local, child, assembly))
        if assembly and child not in graph:
            path.append((name, line))
            enter(child)
    return graph, list(reversed(finished))


def weighted_counts(graph, order, root, root_color):
    """Accumulate instance multiplicities by FILE and incoming physical color."""
    weights = defaultdict(Counter)
    weights[root][root_color] = 1
    counts, assemblies = Counter(), Counter()
    uncolored_parent = {}
    for name in order:
        for color, instances in weights[name].items():
            if name != root:
                assemblies[name, color] = instances
            for line, local, child, assembly in graph[name]:
                actual = color if local == "16" else local
                if assembly:
                    weights[child][actual] += instances
                    if actual is None:
                        uncolored_parent.setdefault(child, (name, line))
                elif actual is not None:
                    counts[child, actual] += instances
                else:
                    path = [(name, line)]
                    cursor = name
                    while cursor != root:
                        incoming = uncolored_parent[cursor]
                        path.append(incoming)
                        cursor = incoming[0]
                    raise BillError(f"{location(reversed(path))}: inherited color unresolved; set --root-color")
    return counts, assemblies


def trace_paths(graph, order, root, root_color, watch, limit):
    """Expand only branches containing the target; keep at most limit witnesses."""
    matches = {}
    for name in reversed(order):
        direct, branches = [], []
        for line, local, child, assembly in graph[name]:
            if assembly and matches[child]:
                branches.append((line, local, child))
            elif not assembly and child == watch:
                direct.append((line, local, None))
        matches[name] = direct + branches
    result, path = [], []
    stack = [(root, root_color, iter(matches[root]))]
    while stack and len(result) < limit:
        name, color, refs = stack[-1]
        ref = next(refs, None)
        if ref is None:
            stack.pop()
            if stack:
                path.pop()
            continue
        line, local, branch = ref
        actual = color if local == "16" else local
        if branch is None:
            result.append({"part": watch, "color": actual, "path": [*path, (name, line)]})
        else:
            path.append((name, line))
            stack.append((branch, actual, iter(matches[branch])))
    return result


def report(counts, assemblies, stock, root, paths, watch):
    parts = []
    for (part,color), required in sorted(counts.items()):
        available = stock[part,color]
        parts.append({"part": part, "color": color, "required": required, "on_hand": available,
                      "to_buy": max(0, required-available)})
    models = [{"model": model, "color": color, "instances": number}
              for (model,color),number in sorted(assemblies.items(), key=lambda p:(p[0][0],p[0][1] or ""))]
    result = {"root":root, "total": sum(counts.values()), "parts":parts, "assemblies":models}
    if watch is not None:
        result["occurrences"] = paths
        all_matches = sum(qty for (part, _), qty in counts.items() if part == watch)
        if all_matches > len(paths):
            result["trace"] = {"total_occurrences": all_matches, "shown": len(paths), "truncated": True}
    return result


def encode(result, fmt):
    if fmt == "json":
        return json.dumps(result, ensure_ascii=False, indent=2)+"\n"
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=["part","color","required","on_hand","to_buy"], lineterminator="\n")
    writer.writeheader()
    writer.writerows(result["parts"])
    return stream.getvalue()


def save(text, path):
    if not path:
        sys.stdout.write(text)
        return
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, prefix=".brickbill-", delete=False,
                                     newline="", encoding="utf-8") as stream:
        temporary = stream.name
        try:
            stream.write(text)
            stream.close()
            os.replace(temporary, path)
        finally:
            Path(temporary).unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("--catalog", required=True, type=Path, help="part IDs (one per line) or LDraw parts/ directory")
    parser.add_argument("--stock", type=Path, help="optional on-hand CSV: part,color,quantity")
    parser.add_argument("--root", help="start at a named FILE instead of the first")
    parser.add_argument("--root-color", help="physical color for inherited references at root")
    parser.add_argument("--trace", metavar="PART", help="include paths to this part in JSON")
    parser.add_argument("--trace-limit", type=int, metavar="N", help="maximum paths to show (default 1000)")
    parser.add_argument("--format", choices=("csv","json"), default="json")
    parser.add_argument("-o","--output", type=Path, help="atomically replace output after a successful audit")
    args = parser.parse_args(argv)
    try:
        if args.trace_limit is not None and (not args.trace or args.trace_limit < 0):
            raise BillError("--trace-limit requires --trace and a nonnegative limit")
        if args.trace and args.format != "json":
            raise BillError("--trace requires --format json")
        if args.output and any(p and p.resolve()==args.output.resolve() for p in (args.model,args.stock,args.catalog)):
            raise BillError("output must be different from the inputs")
        blocks = parse_model(args.model)
        if args.output and args.catalog.is_dir():
            destination = args.output.resolve()
            # Directory catalogues treat top-level .dat files as physical inputs.
            if (args.output.parent.resolve() == args.catalog.resolve() and
                    args.output.suffix.lower() == ".dat"):
                raise BillError("output would replace or create a catalogue part")
            if destination.exists() and any(
                part.is_symlink() and part.suffix.lower() == ".dat" and part.resolve() == destination
                for part in args.catalog.iterdir()
            ):
                raise BillError("output would replace a linked catalogue part")
        catalog = load_catalog(args.catalog)
        stock = load_stock(args.stock)
        root = key(args.root) if args.root else next(iter(blocks))
        watch = key(args.trace) if args.trace else None
        root_color = color_id(args.root_color) if args.root_color else None
        graph, order = ordered_graph(blocks, catalog, root)
        counts, models = weighted_counts(graph, order, root, root_color)
        paths = []
        if watch:
            limit = 1000 if args.trace_limit is None else args.trace_limit
            paths = trace_paths(graph, order, root, root_color, watch, limit)
        save(encode(report(counts,models,stock,root,paths,watch), args.format), args.output)
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"brickbill: {exc}\n")


if __name__ == "__main__":
    main()
