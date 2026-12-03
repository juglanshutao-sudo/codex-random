"""Word-addressed copying heap. A Ref carries a tag distinct from a scalar."""
from collections import deque
from dataclasses import dataclass
import re


class Fault(ValueError):
    """A program-level error with a readable diagnostic."""


@dataclass(frozen=True)
class Ref:
    at: int


@dataclass(frozen=True)
class Header:
    fields: int


@dataclass(frozen=True)
class Forward:
    to: Ref


def show(value):
    return f"@{value.at}" if isinstance(value, Ref) else value


def name(token):
    if not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", token):
        raise Fault(f"invalid root name {token!r}")
    return token


def index(token):
    if not re.fullmatch(r"[0-9]+", token):
        raise Fault(f"expected a non-negative field index, got {token!r}")
    return int(token)


class Heap:
    def __init__(self, capacity):
        if type(capacity) is not int or capacity < 1:
            raise Fault("capacity must be a positive number of words")
        self.capacity = capacity
        self.arena = [None] * (2 * capacity)
        self.base = self.free = 0
        self.roots = {}
        self.collections = []

    def fields(self, value):
        if not isinstance(value, Ref):
            raise Fault("field access requires a reference")
        addr = value.at
        if not self.base <= addr < self.free or not isinstance(self.arena[addr], Header):
            raise AssertionError(f"invalid active-space reference @{addr}")
        return self.arena[addr].fields

    def slot(self, obj, i):
        n = self.fields(obj)
        if i >= n:
            raise Fault(f"field {i} outside object of length {n}")
        return obj.at + 1 + i

    def value(self, expr):
        if re.fullmatch(r"-?[0-9]+", expr):
            return int(expr)
        path = expr.split(".")
        if not path[0].startswith("$"):
            raise Fault(f"expected an integer or $root.field, got {expr!r}")
        key = name(path[0][1:])
        if key not in self.roots:
            raise Fault(f"unknown root {key}")
        v = self.roots[key]
        for part in path[1:]:
            v = self.arena[self.slot(v, index(part))]
        return v

    def collect(self, pending=(), reason="explicit"):
        """Evacuate roots and pending arguments, then chase tagged fields linearly."""
        old_base, old_free = self.base, self.free
        new_base = self.capacity - old_base
        scan = free = new_base
        events, moves = [], []

        def record(kind, **details):
            events.append(dict(kind=kind, scan=scan, free=free, **details))

        def forward(value, source):
            nonlocal free
            if not isinstance(value, Ref):
                return value
            old = value.at
            head = self.arena[old]
            if isinstance(head, Forward):
                record("reuse", source=source, old=old, new=head.to.at)
                return head.to
            assert old_base <= old < old_free and isinstance(head, Header)
            width = head.fields + 1
            dest = Ref(free)
            assert free + width <= new_base + self.capacity
            self.arena[free:free + width] = self.arena[old:old + width]
            self.arena[old] = Forward(dest)
            free += width
            moves.append(dict(old=old, new=dest.at, words=width))
            record("copy", source=source, old=old, new=dest.at, words=width)
            return dest

        record("start")
        for key in sorted(self.roots):
            self.roots[key] = forward(self.roots[key], f"root {key}")
        args = [forward(v, f"argument {i}") for i, v in enumerate(pending)]
        while scan < free:
            head = self.arena[scan]
            assert isinstance(head, Header)
            start = scan
            for i in range(head.fields):
                slot = scan + 1 + i
                self.arena[slot] = forward(self.arena[slot], f"@{scan}.{i}")
            scan += head.fields + 1
            record("scanned", object=start)
        self.free, self.base = free, new_base
        self.collections.append(dict(reason=reason, old_base=old_base, new_base=new_base,
                                     used_before=old_free - old_base, live=free - new_base,
                                     moves=moves, events=events))
        return args

    def allocate(self, dest, exprs):
        name(dest)
        words = len(exprs) + 1
        if words > self.capacity:
            raise Fault(f"heap full: object requires {words} words, capacity {self.capacity}")
        args, consumed = [], {}
        for i, expr in enumerate(exprs):
            if expr.startswith("!"):
                key = name(expr[1:])
                consumed[key] = i
                args.append(self.value("$" + key))
            else:
                args.append(self.value(expr))
        for key in consumed:
            del self.roots[key]
        if self.free + words > self.base + self.capacity:
            args = self.collect(args, "allocation")
        available = self.base + self.capacity - self.free
        if words > available:
            for key, i in consumed.items():
                self.roots[key] = args[i]
            raise Fault(f"heap full: requested {words} words, live {self.free - self.base}, "
                        f"available {available}, capacity {self.capacity}")
        obj = Ref(self.free)
        self.arena[self.free:self.free + words] = [Header(len(args)), *args]
        self.free += words
        self.roots[dest] = obj
        return show(obj)

    def graph(self, with_addresses=False):
        """Address-free graph. Labels use first encounter from sorted root names."""
        labels, objects = {}, []
        queue = deque()

        def encode(v):
            if not isinstance(v, Ref):
                return {"int": v}
            if v not in labels:
                labels[v] = len(labels)
                queue.append(v)
            return {"ref": labels[v]}

        roots = {k: encode(self.roots[k]) for k in sorted(self.roots)}
        while queue:
            obj = queue.popleft()
            objects.append([encode(self.arena[self.slot(obj, i)]) for i in range(self.fields(obj))])
        graph = dict(roots=roots, objects=objects)
        if with_addresses:
            return graph, [ref.at for ref in labels]
        return graph

    def run(self, tokens):
        op, *args = tokens
        if op == "alloc" and args:
            return self.allocate(args[0], args[1:])
        if op == "bind" and len(args) == 2:
            key = name(args[0])
            ref = self.value(args[1])
            if not isinstance(ref, Ref):
                raise Fault("bind requires a reference")
            self.roots[key] = ref
            return show(ref)
        if op == "drop" and len(args) == 1:
            key = name(args[0])
            if key not in self.roots:
                raise Fault(f"unknown root {key}")
            del self.roots[key]
            return
        if op == "write" and len(args) == 3:
            at = self.slot(self.value(args[0]), index(args[1]))
            self.arena[at] = self.value(args[2])
            return
        if op == "read" and len(args) == 1:
            return show(self.value(args[0]))
        if op == "alias" and len(args) == 2:
            a, b = map(self.value, args)
            if not isinstance(a, Ref) or not isinstance(b, Ref):
                raise Fault("alias requires two references")
            return a == b
        if op == "gc" and not args:
            self.collect()
            return
        if op == "graph" and not args:
            return self.graph()
        raise Fault(f"unknown instruction or operand count: {' '.join(tokens)}")
