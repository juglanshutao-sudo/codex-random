"""Exact left-deep plan comparison for a bounded number of in-memory relations."""
from collections import Counter
from itertools import combinations

from engine import execute, variables


def pair_cardinality(left, right):
    """Sum products of key frequencies in two deduplicated input relations."""
    common = [c for c in left.columns if c in right.columns]

    def histogram(table):
        key_indexes = [table.columns.index(c) for c in common]
        return Counter(tuple(r[i] for i in key_indexes) for r in set(table.rows))

    a, b = histogram(left), histogram(right)
    return sum(count * b[key] for key, count in a.items())


def plan(tables):
    """Minimize total nonfinal intermediate rows, without storing joined tuples."""
    if len(tables) > 7:
        raise ValueError("plan supports at most 7 relations (exact subset enumeration)")
    ordered = sorted(tables, key=lambda table: table.name)
    full = frozenset(range(len(ordered)))
    costs = {}
    best = {}
    summary = []

    # All left-deep plans reaching a subset produce exactly the same natural
    # join. Its cardinality is therefore an additive cost independent of history.
    for size in range(1, len(ordered) + 1):
        for members in combinations(range(len(ordered)), size):
            subset = frozenset(members)
            group = [ordered[i] for i in members]
            cost = 0
            if 1 < size < len(ordered):
                if size == 2:
                    cost = pair_cardinality(*group)
                    method = "shared_key_frequencies"
                else:
                    cost = execute(group, variables(group), collect_rows=False)["row_count"]
                    method = "trie_count"
                summary.append({"tables": [t.name for t in group], "rows": cost, "method": method})
            costs[subset] = cost
            if size == 1:
                best[subset] = (0, members)
                continue
            # Compare tuples to break equal-cost plans lexicographically.
            choices = []
            for last in members:
                previous_total, previous_order = best[subset - {last}]
                choices.append((previous_total + cost, (*previous_order, last)))
            best[subset] = min(choices)
    total, indexes = best[full]
    return {"objective": "sum_of_proper_intermediate_rows",
            "plan": [ordered[i].name for i in indexes], "intermediate_total": total,
            "intermediate_rows": [costs[frozenset(indexes[:size])] for size in range(2, len(indexes))],
            "subsets": summary}
