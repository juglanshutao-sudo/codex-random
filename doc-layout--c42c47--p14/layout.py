"""Source-labelled pretty printing for printable ASCII. Columns in events are 1-based."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Doc:
    op: str
    source: str
    value: str | int
    children: tuple[Doc, ...]
    path: str


def parse(raw: Any) -> Doc:
    """Validate a JSON tree. Missing tags use stable JSON Pointer addresses."""
    seen = set()
    count = 0

    def visit(item, path, depth):
        nonlocal count
        count += 1
        if depth > 150 or count > 50000:
            raise ValueError(f"{path}: document exceeds depth 150 or 50000 nodes")
        if not isinstance(item, dict):
            raise ValueError(f"{path}: expected object")
        op = item.get("op")
        fields = {"text": {"s"}, "concat": {"items"}, "line": set(), "softline": set(),
                  "hardline": set(), "nest": {"by", "doc"}, "group": {"doc"}}
        if not isinstance(op, str) or op not in fields:
            raise ValueError(f"{path}: unknown op")
        keys = set(item) - {"op", "id"}
        if keys != fields[op]:
            raise ValueError(f"{path}: expected fields {sorted(fields[op])} for {op}")
        source = item.get("id", path)
        if not isinstance(source, str) or not source or not source.isprintable() or source in seen:
            raise ValueError(f"{path}: expected unique printable source ID")
        seen.add(source)
        value = ""
        children = ()
        if op == "text":
            value = item["s"]
            if not isinstance(value, str) or any(not 32 <= ord(c) <= 126 for c in value):
                raise ValueError(f"{path}: text must be printable ASCII (32..126)")
        if op in {"nest", "group"}:
            if op == "nest":
                value = item["by"]
                if type(value) is not int or not 0 <= value <= 512:
                    raise ValueError(f"{path}: nest.by must be an integer in 0..512")
            children = (visit(item["doc"], path + "/doc", depth + 1),)
        if op == "concat":
            if not isinstance(item["items"], list):
                raise ValueError(f"{path}: concat.items must be an array")
            children = tuple(visit(child, f"{path}/items/{i}", depth + 1)
                             for i, child in enumerate(item["items"]))
        return Doc(op, source, value, children, path)
    return visit(raw, "#", 0)


def expand(stack, node, indent, flat):
    if node.op == "concat":
        stack.extend((child, indent, flat) for child in reversed(node.children))
    else:
        extra = node.value if node.op == "nest" else 0
        stack.append((node.children[0], indent + extra, flat))


def flat_text(node):
    return node.value if node.op == "text" else " " if node.op == "line" else ""


def probe(body, indent, pending, used, width):
    """Scan a flattened body followed by the still-pending command sequence."""
    if used > width:
        return dict(fits=False, reason="already_overfull", column=used + 1, scope="prefix")
    for scope, roots in (("group", [(body, indent, True)]), ("suffix", reversed(pending))):
        for root in roots:
            scan = [root]
            while scan:
                node, pad, flat = scan.pop()
                if node.op in {"concat", "nest", "group"}:
                    expand(scan, node, pad, flat)
                elif node.op == "hardline" or (not flat and node.op in {"line", "softline"}):
                    forced = node.op == "hardline" and flat
                    return dict(fits=not forced, reason="hardline" if forced else "newline",
                                source=node.source, scope=scope, column=used + 1)
                else:
                    size = len(flat_text(node))
                    if used + size > width:
                        return dict(fits=False, reason="overflow", source=node.source, scope=scope,
                                    column=width + 1, token_offset=width - used, token_start=used + 1)
                    used += size
    return dict(fits=True, reason="end", column=used + 1)


def render(doc: Doc, width: int) -> dict:
    if type(width) is not int or width < 1:
        raise ValueError("width must be a positive integer")
    stack = [(doc, 0, False)]
    parts, groups, spills = [], [], []
    row, used = 1, 0

    def emit(s, node, kind):
        nonlocal used
        end = used + len(s)
        if s and end > width:
            spills.append(dict(source=node.source, kind=kind, line=row, start_column=used + 1,
                               end_column=end, first_over=max(used + 1, width + 1),
                               intrinsic=len(s) > width))
        parts.append(s)
        used = end

    while stack:
        node, indent, flat = stack.pop()
        if node.op == "group":
            witness = None if flat else probe(node.children[0], indent, stack, used, width)
            chosen = flat or witness["fits"]
            groups.append(dict(source=node.source, path=node.path, mode="flat" if chosen else "break",
                               inherited=flat, line=row, column=used + 1, remaining=width - used,
                               witness=witness))
            expand(stack, node, indent, chosen)
        elif node.op in {"concat", "nest"}:
            expand(stack, node, indent, flat)
        elif node.op == "hardline" or (not flat and node.op in {"line", "softline"}):
            parts.append("\n")
            row, used = row + 1, 0
            emit(" " * indent, node, "indent")
        else:
            emit(flat_text(node), node, "atom" if node.op == "text" else "separator")
    return dict(width=width, text="".join(parts), groups=groups, overflows=spills)
