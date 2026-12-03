"""A teaching implementation of leapfrog triejoin over finite integer relations."""
from bisect import bisect_left
from dataclasses import dataclass, field


@dataclass
class Relation:
    name: str
    columns: tuple
    rows: tuple


def validate(document):
    if not isinstance(document, dict) or not isinstance(document.get("relations"), list):
        raise ValueError("input needs a list named relations")
    if not document["relations"]:
        raise ValueError("provide at least one relation")
    names = set()
    tables = []
    for item in document["relations"]:
        if not isinstance(item, dict):
            raise ValueError("each relation must be an object")
        name = item.get("name")
        columns = item.get("columns")
        rows = item.get("rows")
        if not isinstance(name, str) or not name.isidentifier() or name in names:
            raise ValueError(f"invalid or duplicate relation name: {name!r}")
        names.add(name)
        if not isinstance(columns, list) or not all(isinstance(c, str) and c.isidentifier() for c in columns):
            raise ValueError(f"{name}: columns must be a list of identifiers")
        if len(set(columns)) != len(columns) or not isinstance(rows, list):
            raise ValueError(f"{name}: duplicate column or invalid rows")
        for index, row in enumerate(rows):
            if not isinstance(row, list) or len(row) != len(columns):
                raise ValueError(f"{name}, row {index}: wrong row width")
            if not all(type(v) is int and -(2**63) <= v < 2**63 for v in row):
                raise ValueError(f"{name}, row {index}: expected signed 64-bit integers")
        tables.append(Relation(name, tuple(columns), tuple(tuple(r) for r in rows)))
    return tables


def variables(tables):
    return tuple(dict.fromkeys(column for table in tables for column in table.columns))


def check_order(order, expected, label):
    if len(order) != len(expected) or set(order) != set(expected):
        raise ValueError(f"{label} must be a permutation of {list(expected)}")


@dataclass
class Node:
    # Sorted input paths create child keys in increasing insertion order.
    children: dict = field(default_factory=dict)
    keys: list = field(default_factory=list)


def build(table, order):
    projected = tuple(c for c in order if c in table.columns)
    indexes = tuple(table.columns.index(c) for c in projected)
    paths = {tuple(row[i] for i in indexes) for row in table.rows}
    root = Node()
    edges = 0
    for path in sorted(paths):
        node = root
        for value in path:
            if value not in node.children:
                node.children[value] = Node()
                node.keys.append(value)
                edges += 1
            node = node.children[value]
    return root, {"relation": table.name, "order": projected, "input_rows": len(table.rows),
                  "sorted_unique_rows": len(paths), "projected_cells": len(table.rows) * len(indexes),
                  "trie_edges": edges}


def leapfrog(cursors, counts, prefix, events, limit):
    """The cyclic order stays sorted from the current cursor to the previous one."""
    counts["opens"] += len(cursors)
    if any(not keys for _, keys in cursors):
        return
    cursors.sort(key=lambda item: item[1][0])
    positions = [0] * len(cursors)
    cursor = 0
    target = cursors[-1][1][0]
    while True:
        name, keys = cursors[cursor]
        pos = positions[cursor]
        if keys[pos] == target:
            counts["hits"] += 1
            yield target
            counts["nexts"] += 1
            pos += 1
        else:
            # This list lags behind the current maximum. Skip the smaller keys at once.
            counts["seeks"] += 1
            new_pos = bisect_left(keys, target, pos + 1)
            counts["keys_skipped"] += new_pos - pos
            if len(events) < limit:
                events.append({"column": counts["column"], "prefix": tuple(prefix), "relation": name,
                               "from": keys[pos], "target": target,
                               "reached": None if new_pos == len(keys) else keys[new_pos],
                               "skipped": new_pos - pos})
            pos = new_pos
        if pos == len(keys):
            return
        positions[cursor] = pos
        target = keys[pos]
        cursor = (cursor + 1) % len(cursors)


def execute(tables, order, trace_limit=0, seek_limit=0, *, collect_rows=True):
    check_order(order, variables(tables), "variable order")
    if min(trace_limit, seek_limit) < 0:
        raise ValueError("trace limit must be nonnegative")
    roots, build_stats = zip(*(build(table, order) for table in tables))
    participants = [[i for i, table in enumerate(tables) if col in table.columns] for col in order]
    levels = [
        {"column": col, "relations": [tables[i].name for i in active],
         "opens": 0, "seeks": 0, "nexts": 0, "keys_skipped": 0, "hits": 0}
        for col, active in zip(order, participants)
    ]
    rows, prefixes, seeks = [], [], []
    row_count = 0
    # A nullary relation has no trie layer on which to enforce its truth value.
    possible = all(t.columns or t.rows for t in tables)
    if possible and not order:
        row_count = 1
        if collect_rows:
            rows.append(())
    elif possible:
        def frame(depth, nodes):
            cursors = [(tables[i].name, nodes[i].keys) for i in participants[depth]]
            # Only the top frame executes. The shared prefix always names that
            # frame and an event copies it before the traversal mutates it.
            return nodes, leapfrog(cursors, levels[depth], prefix, seeks, seek_limit)

        prefix = []
        stack = [frame(0, roots)]
        while stack:
            depth = len(stack) - 1
            nodes, candidates = stack[-1]
            key = next(candidates, None)
            if key is None:
                stack.pop()
                if prefix:
                    prefix.pop()
                continue
            if len(prefixes) < trace_limit:
                prefixes.append((*prefix, key))
            if depth == len(order) - 1:
                row_count += 1
                if collect_rows:
                    rows.append((*prefix, key))
                continue
            # Parent iterators stay on their matched key until this child exhausts.
            # A table omitting this variable retains its previous node.
            children = list(nodes)
            for index in participants[depth]:
                children[index] = nodes[index].children[key]
            prefix.append(key)
            stack.append(frame(depth + 1, children))
    return {"order": tuple(order), "rows": rows, "row_count": row_count, "build": build_stats, "levels": levels,
            "seek_events": seeks, "unrecorded_seeks": sum(s["seeks"] for s in levels) - len(seeks),
            "hit_prefixes": prefixes, "unrecorded_hits": sum(s["hits"] for s in levels) - len(prefixes)}
