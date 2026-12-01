"""Finite set-relational oracle with explicit equality and bounded joins."""
from desk import array, parse


def inspect_instance(spec, raw_rows):
    p = parse(spec)
    rows = []
    for n, row in enumerate(array(raw_rows, "rows", 0, 256), 1):
        array(row, f"row {n}", len(p.attrs), len(p.attrs))
        if any(type(v) not in (str, int) for v in row):
            raise ValueError(f"row {n} 值须为字符串或整数")
        rows.append(tuple(row))
    rows = list(dict.fromkeys(rows))
    violations = []
    for fd, (lhs, rhs) in enumerate(p.fds, 1):
        left, right = p.indices(lhs), p.indices(rhs)
        seen = {}
        for i, row in enumerate(rows):
            key = tuple(row[c] for c in left)
            value = tuple(row[c] for c in right)
            if key in seen and seen[key][0] != value:
                violations.append(dict(fd=fd, rows=[list(rows[seen[key][1]]), list(row)]))
                break
            seen.setdefault(key, (value, i))

    # None is an internal "unfilled" marker; accepted data contains no null.
    joined = [tuple(None for _ in p.attrs)]
    covered = 0
    projection_sizes = []
    for part in p.parts:
        cols = p.indices(part)
        common = p.indices(covered & part)
        projections = dict.fromkeys(tuple(row[i] for i in cols) for row in rows)
        projection_sizes.append(len(projections))
        by_key = {}
        for values in projections:
            key = tuple(values[cols.index(i)] for i in common)
            by_key.setdefault(key, []).append(values)
        combined = []
        for left in joined:
            for right in by_key.get(tuple(left[i] for i in common), []):
                next_row = list(left)
                for i, value in zip(cols, right):
                    next_row[i] = value
                combined.append(tuple(next_row))
                if len(combined) > 10_000:
                    raise ValueError("自然连接中间结果超过 10000 行，请缩小实例")
        joined = combined
        covered |= part
    original = set(rows)
    return dict(legal=not violations, violations=violations, distinct_rows=len(rows),
                projection_sizes=projection_sizes, joined_rows=len(joined),
                extra=[list(row) for row in joined if row not in original])
