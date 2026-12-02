"""Static exact-membership indexes over Python Unicode code points."""
from dataclasses import dataclass, field


@dataclass(slots=True)
class Node:
    terminal: bool = False
    edges: dict = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Lookup:
    found: bool
    dispatches: int
    label_comparisons: int

    @property
    def inspections(self):
        return self.dispatches + self.label_comparisons


def build(words):
    root = Node()
    for word in words:
        here = root
        for codepoint in word:
            if codepoint not in here.edges:
                here.edges[codepoint] = (codepoint, Node())
            here = here.edges[codepoint][1]
        here.terminal = True
    return root


def compress(root):
    result = Node(root.terminal)
    pending = [(root, result)]
    while pending:
        old, new = pending.pop()
        for first, (label, child) in old.edges.items():
            pieces = [label]
            while not child.terminal and len(child.edges) == 1:
                continuation, child = next(iter(child.edges.values()))
                pieces.append(continuation)
            target = Node(child.terminal)
            new.edges[first] = (''.join(pieces), target)
            pending.append((child, target))
    return result


def node_count(root):
    pending = [root]
    size = 0
    while pending:
        node = pending.pop()
        size += 1
        pending.extend(child for _, child in node.edges.values())
    return size


def lookup(root, query):
    here = root
    at = dispatches = comparisons = 0
    while at < len(query):
        dispatches += 1
        edge = here.edges.get(query[at])
        if edge is None:
            return Lookup(False, dispatches, comparisons)
        label, here = edge
        at += 1
        for i in range(1, len(label)):
            if at == len(query):
                return Lookup(False, dispatches, comparisons)
            comparisons += 1
            if label[i] != query[at]:
                return Lookup(False, dispatches, comparisons)
            at += 1
    return Lookup(here.terminal, dispatches, comparisons)
