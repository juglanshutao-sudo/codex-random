"""Persistent fixed-size integer arrays and version DAG."""
from dataclasses import dataclass
from weakref import WeakValueDictionary


class Error(ValueError):
    pass


class Conflict(Error):
    def __init__(self, spans):
        super().__init__("supply one integer for each conflicting index")
        self.spans = spans


class WeakReferenceable:
    __slots__ = ("__weakref__",)


@dataclass(frozen=True, slots=True, eq=False)
class Node(WeakReferenceable):
    value: int | None = None
    left: "Node | None" = None
    right: "Node | None" = None


class NodePool:
    """Canonical live nodes for one archive; dictionary equality is exact."""
    def __init__(self):
        self.live = WeakValueDictionary()

    def __call__(self, value=None, left=None, right=None):
        key = value if value is not None else (left, right)
        node = self.live.get(key)
        if node is None:
            node = Node(value, left, right)
            self.live[key] = node
        return node


def build(values, lo, hi, make=Node):
    if lo == hi:
        return None
    if hi - lo == 1:
        return make(values[lo])
    mid = (lo + hi) // 2
    return make(left=build(values, lo, mid, make), right=build(values, mid, hi, make))


def replace(node, lo, hi, index, value, make=Node):
    if hi - lo == 1:
        return node if node.value == value else make(value)
    mid = (lo + hi) // 2
    left, right = node.left, node.right
    if index < mid:
        left = replace(left, lo, mid, index, value, make)
    else:
        right = replace(right, mid, hi, index, value, make)
    if left is node.left and right is node.right:
        return node
    return make(left=left, right=right)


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


def merge_roots(base, left, right, size, prune=True, make=Node):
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
        return make(left=merged_left, right=merged_right)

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
    def __init__(self, canonical=True):
        self.make = NodePool() if canonical else Node
        self.roots = {}
        self.parents = {}
        self.size = 0
        self.merge_inputs = {}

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
        return merge_roots(self.roots[base], self.roots[left], self.roots[right], self.size, make=self.make)

    def diff(self, before, after):
        old, new = self.require(before), self.require(after)
        ranges = []
        visits = shared_cells = 0

        def walk(a, b, lo, hi):
            nonlocal visits, shared_cells
            visits += 1
            if a is b:
                shared_cells += hi - lo
                return
            if hi - lo == 1:
                if a.value != b.value:
                    if not ranges or ranges[-1]["stop"] != lo:
                        ranges.append(dict(start=lo, stop=lo, before=[], after=[]))
                    span = ranges[-1]
                    span["stop"] = hi
                    span["before"].append(a.value)
                    span["after"].append(b.value)
                return
            mid = (lo + hi) // 2
            walk(a.left, b.left, lo, mid)
            walk(a.right, b.right, mid, hi)

        if self.size:
            walk(old, new, 0, self.size)
        return dict(before=before, after=after, ranges=ranges, visits=visits,
                    identity_decided_cells=shared_cells)

    def at(self, version, index):
        node = self.require(version)
        if type(index) is not int or not 0 <= index < self.size:
            raise Error(f"index out of bounds: {index!r}")
        lo, hi = 0, self.size
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if index < mid:
                node, hi = node.left, mid
            else:
                node, lo = node.right, mid
        return node.value

    def explain(self, version, index):
        value = self.at(version, index)
        sources = {}
        if version in self.merge_inputs:
            for role, name in zip(("base", "left", "right"), self.merge_inputs[version]):
                sources[role] = dict(version=name, value=self.at(name, index))
            b, l, r = (sources[k]["value"] for k in ("base", "left", "right"))
            if l == r:
                outcome = "unchanged" if l == b else "both"
            elif l == b:
                outcome = "right-only"
            elif r == b:
                outcome = "left-only"
            else:
                outcome = "resolved"
        elif self.parents[version]:
            parent = self.parents[version][0]
            previous = self.at(parent, index)
            sources["parent"] = dict(version=parent, value=previous)
            outcome = "inherited" if previous == value else "changed"
        else:
            outcome = "initial"
        return dict(version=version, index=index, value=value, outcome=outcome, sources=sources)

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
            root = build(values, 0, len(values), self.make)
            self.size = len(values)
            parents = []
        elif op == "edit":
            parent = event["parent"]
            root = self.require(parent)
            for index, val in validate_changes(event["changes"], self.size).items():
                root = replace(root, 0, self.size, index, val, self.make)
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
                root = replace(root, 0, self.size, index, value, self.make)
            parents = list(dict.fromkeys((left, right)))
            self.merge_inputs[key] = (base, left, right)
        self.roots[key] = root
        self.parents[key] = parents
