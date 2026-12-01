"""Finite set-relational oracle with explicit equality and bounded joins."""
from desk import array, parse


def typed_row(raw, width, label):
    array(raw, label, width, width)
    if any(type(value) not in (str, int) for value in raw):
        raise ValueError(f"{label} 值须为字符串或整数")
    return tuple(raw)


def read_rows(raw, width):
    return [typed_row(row, width, f"row {n}")
            for n, row in enumerate(array(raw, "rows", 0, 256), 1)]


def fd_violations(p, rows):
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

    return violations


def witness(spec, raw_rows, raw_candidate):
    p = parse(spec)
    rows = read_rows(raw_rows, len(p.attrs))
    candidate = typed_row(raw_candidate, len(p.attrs), "tuple")
    matches = []
    for part in p.parts:
        cols = p.indices(part)
        target = tuple(candidate[c] for c in cols)
        source = next((n for n,row in enumerate(rows, 1)
                       if tuple(row[c] for c in cols) == target), None)
        matches.append(dict(attributes=p.names(part), values=list(target), source_row=source))
    if candidate in rows:
        classification = "original"
    elif all(m["source_row"] is not None for m in matches):
        classification = "spurious"
    else:
        classification = "absent"
    violations = fd_violations(p, rows)
    return dict(classification=classification, legal=not violations, violations=violations,
                lossy_witness=classification == "spurious" and not violations, parts=matches)


def inspect_instance(spec, raw_rows):
    p = parse(spec)
    rows = list(dict.fromkeys(read_rows(raw_rows, len(p.attrs))))
    violations = fd_violations(p, rows)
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
