"""Algebraic oracle. Finite cells encode Boolean reachability and minimum length."""
from functools import cache
from math import inf


def distances(graph, tree):
    ids = sorted(graph.nodes)
    index = {key: i for i, key in enumerate(ids)}
    n = len(ids)
    def empty():
        return [[inf] * n for _ in ids]

    def compose(left, right):
        out = empty()
        for i, row in enumerate(left):
            for k, cost in enumerate(row):
                if cost != inf:
                    for j, other in enumerate(right[k]):
                        out[i][j] = min(out[i][j], cost + other)
        return out

    def evaluate(t):
        op, *parts = t
        if op == "label":
            out = empty()
            for edge in graph.edges.values():
                if edge["label"] == parts[0]:
                    out[index[edge["from"]]][index[edge["to"]]] = 1
            return out
        out = evaluate(parts[0])
        if op == "inv":
            return [list(column) for column in zip(*out)]
        if op in {"seq", "alt"}:
            for part in parts[1:]:
                other = evaluate(part)
                if op == "seq":
                    out = compose(out, other)
                else:
                    out = [[min(a, b) for a, b in zip(r, s)] for r, s in zip(out, other)]
            return out
        if op == "+":
            once = [row.copy() for row in out]
        for i in range(n):
            out[i][i] = 0
        if op in {"*", "+"}:
            for k in range(n):
                for i in range(n):
                    if out[i][k] != inf:
                        for j in range(n):
                            out[i][j] = min(out[i][j], out[i][k] + out[k][j])
        return compose(once, out) if op == "+" else out

    matrix = evaluate(tree)
    return {a: {b: d for b, d in zip(ids, row) if d != inf}
            for a, row in zip(ids, matrix)}


def accepts(tree, word):
    """Interpret the AST over positions in a single signed word; no graph search."""
    @cache
    def ends(t, start, backward):
        op, *parts = t
        if op == "label":
            pos = start - 1 if backward else start
            sign = "-" if backward else "+"
            if 0 <= pos < len(word) and word[pos] == (parts[0], sign):
                return frozenset([start - 1 if backward else start + 1])
            return frozenset()
        if op == "inv":
            # Reversing a sublanguage reverses its symbols and flips their signs.
            # Match from each possible far endpoint back to the given boundary.
            candidates = range(start + 1) if backward else range(start, len(word) + 1)
            return frozenset(end for end in candidates if start in ends(parts[0], end, not backward))
        if op == "alt":
            return frozenset().union(*(ends(part, start, backward) for part in parts))
        if op == "seq":
            positions = {start}
            for part in parts:
                positions = {end for pos in positions for end in ends(part, pos, backward)}
            return frozenset(positions)
        first = ends(parts[0], start, backward)
        if op == "?":
            return first | {start}
        reached = set(first)
        if op == "*":
            reached.add(start)
        todo = list(first)
        while todo:
            new = ends(parts[0], todo.pop(), backward) - reached
            todo.extend(new)
            reached.update(new)
        return frozenset(reached)

    return len(word) in ends(tree, 0, False)


def reachable(graph, tree):
    """Boolean relation matrix, encoded as one bit mask per row."""
    ids = sorted(graph.nodes)
    index = {node: i for i, node in enumerate(ids)}

    def multiply(left, right):
        out = []
        for row in left:
            product = 0
            while row:
                bit = row & -row
                product |= right[bit.bit_length() - 1]
                row ^= bit
            out.append(product)
        return out

    def evaluate(t):
        op, *parts = t
        if op == "label":
            rows = [0] * len(ids)
            for edge in graph.edges.values():
                if edge["label"] == parts[0]:
                    rows[index[edge["from"]]] |= 1 << index[edge["to"]]
            return rows
        rows = evaluate(parts[0])
        if op == "inv":
            cols = [0] * len(ids)
            for i, row in enumerate(rows):
                for j in range(len(ids)):
                    if row & (1 << j):
                        cols[j] |= 1 << i
            return cols
        if op in {"seq", "alt"}:
            for part in parts[1:]:
                rhs = evaluate(part)
                rows = multiply(rows, rhs) if op == "seq" else [x | y for x, y in zip(rows, rhs)]
            return rows
        once = rows.copy()
        for i in range(len(ids)):
            rows[i] |= 1 << i
        if op in {"*", "+"}:
            for k, row in enumerate(rows):
                for i in range(len(ids)):
                    if rows[i] & (1 << k):
                        rows[i] |= row
        return multiply(once, rows) if op == "+" else rows

    return {node: {dst for j, dst in enumerate(ids) if row & (1 << j)}
            for node, row in zip(ids, evaluate(tree))}
