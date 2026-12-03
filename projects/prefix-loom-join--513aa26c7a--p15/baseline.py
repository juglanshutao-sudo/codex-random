"""Materializing left-deep hash join used to count intermediate distinct tuples."""
from collections import defaultdict

from engine import check_order


def binary(tables, plan):
    by_name = {t.name: t for t in tables}
    check_order(plan, tuple(by_name), "binary plan")
    first = by_name[plan[0]]
    columns = first.columns
    rows = set(first.rows)
    stages = [{"through": first.name, "columns": columns, "rows": len(rows)}]
    for name in plan[1:]:
        right = by_name[name]
        common = [c for c in columns if c in right.columns]
        left_key = [columns.index(c) for c in common]
        right_key = [right.columns.index(c) for c in common]
        extra = [i for i, c in enumerate(right.columns) if c not in columns]
        buckets = defaultdict(list)
        for row in set(right.rows):
            key = tuple(row[i] for i in right_key)
            buckets[key].append(tuple(row[i] for i in extra))
        joined = set()
        for row in rows:
            key = tuple(row[i] for i in left_key)
            for suffix in buckets.get(key, ()):
                joined.add(row + suffix)
        columns += tuple(right.columns[i] for i in extra)
        rows = joined
        stages.append({"through": name, "columns": columns, "rows": len(rows)})
    return columns, rows, stages
