"""Persistent fixed-size integer arrays and version DAG."""
from dataclasses import dataclass


class Error(ValueError):
    pass


class Conflict(Error):
    def __init__(self, spans):
        super().__init__("supply one integer for each conflicting index")
        self.spans = spans


@dataclass(frozen=True, slots=True, eq=False)
class Node:
    value: int | None = None
    left: "Node | None" = None
    right: "Node | None" = None


def build(values, lo, hi):
    if lo == hi:
        return None
    if hi - lo == 1:
        return Node(values[lo])
    mid = (lo + hi) // 2
    return Node(left=build(values, lo, mid), right=build(values, mid, hi))


def replace(node, lo, hi, index, value):
    if hi - lo == 1:
        return node if node.value == value else Node(value)
    mid = (lo + hi) // 2
    left, right = node.left, node.right
    if index < mid:
        left = replace(left, lo, mid, index, value)
    else:
        right = replace(right, mid, hi, index, value)
    if left is node.left and right is node.right:
        return node
    return Node(left=left, right=right)


def flatten(root):
    values = []
    stack = [root] if root is not None else []
    while stack:
        node = stack.pop()
        if node.value is None:
            stack.extend((node.right, node.left))
        else:
            values.append(node.value)
    return values


@dataclass
class Preview:
    root: Node | None
    conflicts: list
    visits: int
    skipped_cells: int


def merge_roots(base, left, right, size, prune=True):
    """On a conflict the transient preview root holds the base value."""
    spans = []
    visits = skipped = 0

    def visit(b, l, r, lo, hi):
        nonlocal visits, skipped
        visits += 1
        if prune:
            if l is r or b is r:
                skipped += hi - lo
                return l
            if b is l:
                skipped += hi - lo
                return r
        if hi - lo == 1:
            if l.value == r.value or b.value == r.value:
                return l
            if b.value == l.value:
                return r
            if not spans or spans[-1]["stop"] != lo:
                spans.append(dict(start=lo, stop=lo, base=[], left=[], right=[]))
            span = spans[-1]
            span["stop"] = hi
            for name, node in (("base", b), ("left", l), ("right", r)):
                span[name].append(node.value)
            return b
        mid = (lo + hi) // 2
        merged_left = visit(b.left, l.left, r.left, lo, mid)
        merged_right = visit(b.right, l.right, r.right, mid, hi)
        for candidate in (l, r, b):
            if candidate.left is merged_left and candidate.right is merged_right:
                return candidate
        return Node(left=merged_left, right=merged_right)

    root = visit(base, left, right, 0, size) if size else None
    return Preview(root, spans, visits, skipped)


def validate_name(value):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise Error("a version name must be a nonempty printable string")
    return value


def validate_changes(changes, size):
    if not isinstance(changes, list):
        raise Error("expected a list of [index, integer] pairs")
    result = {}
    for pair in changes:
        if not isinstance(pair, list) or len(pair) != 2:
            raise Error("each change must be [index, integer]")
        index, value = pair
        if type(index) is not int or not 0 <= index < size:
            raise Error(f"index out of bounds: {index!r}")
        if type(value) is not int:
            raise Error("array values must be integers")
        if index in result:
            raise Error(f"duplicate index: {index}")
        result[index] = value
    return result


class Archive:
    def __init__(self):
        self.roots = {}
        self.parents = {}
        self.size = 0

    def require(self, name):
        validate_name(name)
        if name not in self.roots:
            raise Error(f"unknown version: {name}")
        return self.roots[name]

    def ancestors(self, name):
        self.require(name)
        found = set()
        todo = [name]
        while todo:
            key = todo.pop()
            if key not in found:
                found.add(key)
                todo.extend(self.parents[key])
        return found

    def bases(self, left, right):
        common = self.ancestors(left) & self.ancestors(right)
        # Common ancestry is downward-closed. Every non-maximal member
        # therefore occurs as a direct parent of another common member.
        dominated = {p for name in common for p in self.parents[name]}
        return sorted(common - dominated)

    def preview(self, base, left, right):
        self.require(base)
        candidates = self.bases(left, right)
        if base not in candidates:
            raise Error(f"base must be a best common ancestor; candidates: {candidates!r}")
        return merge_roots(self.roots[base], self.roots[left], self.roots[right], self.size)

    def apply(self, event):
        fields = {"init": {"values"}, "edit": {"parent", "changes"},
                  "merge": {"base", "left", "right", "resolve"}}
        if not isinstance(event, dict) or not isinstance(event.get("op"), str):
            raise Error("expected an event with op")
        op = event["op"]
        if op not in fields or set(event) != fields[op] | {"op", "id"}:
            raise Error(f"unknown operation or incorrect fields: {op!r}")
        key = validate_name(event["id"])
        if key in self.roots:
            raise Error(f"version already exists: {key}")

        if op == "init":
            values = event["values"]
            if self.roots or not isinstance(values, list) or any(type(v) is not int for v in values):
                raise Error("init requires an empty archive and a list of integers")
            root = build(values, 0, len(values))
            self.size = len(values)
            parents = []
        elif op == "edit":
            parent = event["parent"]
            root = self.require(parent)
            for index, val in validate_changes(event["changes"], self.size).items():
                root = replace(root, 0, self.size, index, val)
            parents = [parent]
        else:
            base, left, right = (event[k] for k in ("base", "left", "right"))
            preview = self.preview(base, left, right)
            resolutions = validate_changes(event["resolve"], self.size)
            needed = {i for s in preview.conflicts for i in range(s["start"], s["stop"])}
            if resolutions.keys() - needed:
                raise Error("resolution supplied for a non-conflicting index")
            if needed - resolutions.keys():
                raise Conflict(preview.conflicts)
            root = preview.root
            for index, value in resolutions.items():
                root = replace(root, 0, self.size, index, value)
            parents = list(dict.fromkeys((left, right)))
        self.roots[key] = root
        self.parents[key] = parents
