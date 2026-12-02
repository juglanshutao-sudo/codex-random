"""Iterative reader for one UTF-8 Newick tree with unique leaf labels."""
from collections import deque
from dataclasses import dataclass, field
import re

from splits import canonical

LENGTH = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
PUNCT = "(),:;"
SPECIAL = PUNCT + "[]'"


class InputError(ValueError):
    pass


class Scanner:
    def __init__(self, text, source):
        self.text = text
        self.source = source
        self.pos = 0
        self.comments = 0
        self.token = self.next()

    def error(self, message, at=None):
        pos = self.token[2] if at is None else at
        line = 1 + self.text.count("\n", 0, pos)
        col = pos - self.text.rfind("\n", 0, pos)
        return InputError(f"{self.source}:{line}:{col}: {message}")

    def next(self):
        text = self.text
        while self.pos < len(text):
            start = self.pos
            char = text[start]
            self.pos += 1
            if char.isspace():
                continue
            if char == "[":
                level = 1
                while self.pos < len(text) and level:
                    c = text[self.pos]
                    level += (c == "[") - (c == "]")
                    self.pos += 1
                if level:
                    raise self.error("unterminated comment", start)
                self.comments += 1
                continue
            if char == "]":
                raise self.error("unexpected comment terminator", start)
            if char in PUNCT:
                return (char, char, start)
            if char == "'":
                value = []
                while self.pos < len(text):
                    c = text[self.pos]
                    self.pos += 1
                    if c == "'":
                        if self.pos == len(text) or text[self.pos] != "'":
                            return ("quoted", "".join(value), start)
                        self.pos += 1
                    value.append(c)
                raise self.error("unterminated quoted label", start)
            while self.pos < len(text) and not text[self.pos].isspace() and text[self.pos] not in SPECIAL:
                self.pos += 1
            return ("label", text[start:self.pos], start)
        return ("end", "", self.pos)

    def take(self):
        result = self.token
        self.token = self.next()
        return result


@dataclass
class Tree:
    # Every child precedes its parent. Entries store child indices, leaves have none.
    children: list = field(default_factory=list)
    leaves: dict = field(default_factory=dict)
    stats: dict = field(default_factory=lambda: dict(quoted_leaves=0, internal_labels=0,
               branch_lengths=0, comments=0, unary_nodes=0, root_degree=0))

    def encode(self, labels):
        index = {name: i for i, name in enumerate(labels)}
        universe = (1 << len(labels)) - 1
        masks = [0] * len(self.children)
        for name, node in self.leaves.items():
            masks[node] = 1 << index[name]
        splits = set()
        for node, children in enumerate(self.children):
            for child in children:
                masks[node] |= masks[child]
            count = masks[node].bit_count()
            if 1 < count < len(labels) - 1:
                splits.add(canonical(masks[node], universe))

        # Ignore a unary wrapper when locating the syntactic root on the unrooted tree.
        root = len(self.children) - 1
        while len(self.children[root]) == 1:
            root = self.children[root][0]
        root_parts = frozenset(masks[child] for child in self.children[root])
        return splits, root_parts

    def adjacency(self):
        graph = [[] for _ in self.children]
        for parent, children in enumerate(self.children):
            for child in children:
                graph[parent].append(child)
                graph[child].append(parent)
        return graph

    def quartet(self, graph, four):
        """Independent four-point test, using unit-length edges in the original graph."""
        a, b, c, d = four
        ids = [self.leaves[x] for x in four]
        distances = []
        for start in ids[:3]:
            dist = [-1] * len(graph)
            dist[start] = 0
            queue = deque([start])
            while queue:
                v = queue.popleft()
                for w in graph[v]:
                    if dist[w] == -1:
                        dist[w] = dist[v] + 1
                        queue.append(w)
            distances.append([dist[i] for i in ids])
        ab = distances[0][1] + distances[2][3]
        ac = distances[0][2] + distances[1][3]
        ad = distances[0][3] + distances[1][2]
        sums = [ab, ac, ad]
        pairings = [[[a, b], [c, d]], [[a, c], [b, d]], [[a, d], [b, c]]]
        best = min(sums)
        return pairings[sums.index(best)] if sums.count(best) == 1 else None


def parse(text, source="<tree>"):
    scanner = Scanner(text, source)
    tree = Tree()
    stack = []
    expect_child = True
    while True:
        kind = scanner.token[0]
        if expect_child:
            if kind == "(":
                scanner.take()
                stack.append([])
                continue
            if kind not in ("label", "quoted") or not scanner.token[1]:
                raise scanner.error("expected a nonempty leaf label or '('")
            _, name, at = scanner.take()
            if name in tree.leaves:
                raise scanner.error(f"duplicate leaf label {name!r}", at)
            tree.leaves[name] = len(tree.children)
            tree.stats["quoted_leaves"] += (kind == "quoted")
            tree.children.append([])
        else:
            if kind == "," and stack:
                scanner.take()
                expect_child = True
                continue
            if kind == ";" and not stack:
                scanner.take()
                if scanner.token[0] != "end":
                    raise scanner.error("expected exactly one tree")
                break
            if kind != ")" or not stack:
                raise scanner.error("expected ',' or ')'" if stack else "expected ';' after tree")
            scanner.take()
            children = stack.pop()
            tree.children.append(children)
            tree.stats["unary_nodes"] += (len(children) == 1)
            if scanner.token[0] in ("label", "quoted"):
                scanner.take()
                tree.stats["internal_labels"] += 1
        if scanner.token[0] == ":":
            scanner.take()
            if scanner.token[0] != "label" or not LENGTH.fullmatch(scanner.token[1]):
                raise scanner.error("expected a numeric branch length")
            scanner.take()
            tree.stats["branch_lengths"] += 1
        if stack:
            stack[-1].append(len(tree.children) - 1)
        expect_child = False

    tree.stats["comments"] = scanner.comments
    tree.stats["root_degree"] = len(tree.children[-1])
    return tree
