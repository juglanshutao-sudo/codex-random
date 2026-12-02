"""Incremental sorted DAFSA, trie baseline and shared LXR1 disk format."""
from dataclasses import dataclass, field
from pathlib import Path
import struct


@dataclass(eq=False, slots=True)
class Node:
    final: bool = False
    edges: dict = field(default_factory=dict)


def word_file(path):
    """Read LF-delimited UTF-8 records; permit CRLF without dropping other whitespace."""
    with Path(path).open("rb") as source:
        for number, raw in enumerate(source, 1):
            if raw.endswith(b"\n"):
                raw = raw[:-1].removesuffix(b"\r")
            try:
                raw.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise ValueError(f"line {number}: invalid UTF-8") from exc
            yield raw


def ordered_unique(words):
    previous = None
    for number, word in enumerate(words, 1):
        if previous is not None and word < previous:
            raise ValueError(f"line {number}: words must be sorted by UTF-8 bytes")
        if word != previous:
            yield word
        previous = word


def trie(words):
    root = Node()
    for word in ordered_unique(words):
        node = root
        for label in word:
            if label not in node.edges:
                node.edges[label] = Node()
            node = node.edges[label]
        node.final = True
    return root


def minimal(words):
    root = Node()
    frontier = [root]
    previous = b""
    registry = {}

    def seal(depth):
        # Children of each popped node are already canonical and immutable.
        while len(frontier) > depth + 1:
            child = frontier.pop()
            key = child.final, tuple(sorted(child.edges.items()))
            canonical = registry.setdefault(key, child)
            frontier[-1].edges[previous[len(frontier) - 1]] = canonical

    for word in ordered_unique(words):
        common = 0
        for a, b in zip(previous, word):
            if a != b:
                break
            common += 1
        seal(common)
        for label in word[common:]:
            child = Node()
            frontier[-1].edges[label] = child
            frontier.append(child)
        frontier[-1].final = True
        previous = word
    seal(0)
    return root


HEADER = struct.Struct("<4sII")
STATE = struct.Struct("<BHI")
EDGE = struct.Struct("<BI")


def encode(root):
    """Child-first IDs, ascending labels, root last; IDs independent of object addresses."""
    ids, states, edges = {}, [], []
    todo = [(root, False)]
    while todo:
        node, closing = todo.pop()
        if node in ids:
            continue
        links = sorted(node.edges.items())
        if closing:
            ids[node] = len(states)
            states.append(STATE.pack(node.final, len(links), len(edges)))
            edges.extend(EDGE.pack(label, ids[child]) for label, child in links)
        else:
            todo.append((node, True))
            todo.extend((child, False) for _, child in reversed(links))
    return HEADER.pack(b"LXR1", len(states), len(edges)) + b"".join(states + edges)


class Index:
    def __init__(self, data):
        if len(data) < HEADER.size:
            raise ValueError("incomplete LXR1 header")
        magic, states, edges = HEADER.unpack_from(data)
        edge_start = HEADER.size + states * STATE.size
        if magic != b"LXR1" or not states or len(data) != edge_start + edges * EDGE.size:
            raise ValueError("invalid LXR1 header or file length")
        nodes = []
        used = 0
        for index in range(states):
            final, count, offset = STATE.unpack_from(data, HEADER.size + index * STATE.size)
            if final > 1 or count > 256 or used != offset or used + count > edges:
                raise ValueError("invalid state record")
            if not final and not count and index != states - 1:
                raise ValueError("nonproductive state")
            links = {}
            last = -1
            for arc in range(offset, offset + count):
                label, child = EDGE.unpack_from(data, edge_start + arc * EDGE.size)
                if label <= last or child >= index:
                    raise ValueError("invalid or unordered edge")
                links[label] = child
                last = label
            used += count
            nodes.append((bool(final), links))
        reached = {states - 1}
        for index in range(states - 1, -1, -1):
            if index not in reached:
                raise ValueError("unreachable state")
            reached.update(nodes[index][1].values())
        if used != edges:
            raise ValueError("unclaimed edge records")
        self.nodes = nodes
        self.edge_count = edges
        self.root = states - 1

    def contains(self, word):
        state = self.root
        for label in word:
            state = self.nodes[state][1].get(label)
            if state is None:
                return False
        return self.nodes[state][0]

    def language(self, start=None):
        pending = [(self.root if start is None else start, b"")]
        while pending:
            state, suffix = pending.pop()
            final, links = self.nodes[state]
            if final:
                yield suffix
            for label, child in reversed(links.items()):
                pending.append((child, suffix + bytes((label,))))
