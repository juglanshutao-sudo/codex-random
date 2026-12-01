"""Functional dependency analysis, with a replayable, column-scoped chase."""
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
import json


@dataclass
class Problem:
    attrs: list
    fds: list
    parts: list
    queries: list

    @property
    def universe(self):
        return (1 << len(self.attrs)) - 1

    def names(self, mask):
        return [a for i, a in enumerate(self.attrs) if mask & (1 << i)]

    def indices(self, mask):
        return [i for i in range(len(self.attrs)) if mask & (1 << i)]


def array(value, label, low, high):
    if not isinstance(value, list) or not low <= len(value) <= high:
        raise ValueError(f"{label} 必须为长度 {low} 至 {high} 的数组")
    return value


def parse(data):
    if not isinstance(data, dict) or set(data) - {"attributes", "fds", "parts", "queries"}:
        raise ValueError("输入必须为对象，字段为 attributes、fds、parts 和可选 queries")
    attrs = array(data.get("attributes"), "attributes", 1, 12)
    if any(not isinstance(a, str) or not a.isprintable() or not a.strip() or a != a.strip()
           or len(a) > 64 for a in attrs) or len(set(attrs)) != len(attrs):
        raise ValueError("属性名须为 1–64 字符可打印非空字符串，首尾无空格且互异")
    lookup = {a: 1 << i for i, a in enumerate(attrs)}

    def mask(value, label, low=0):
        array(value, label, low, len(attrs))
        result = 0
        for a in value:
            if not isinstance(a, str) or a not in lookup or result & lookup[a]:
                raise ValueError(f"{label} 有未知或重复属性 {a!r}")
            result |= lookup[a]
        return result

    fds = []
    for i, fd in enumerate(array(data.get("fds"), "fds", 0, 48), 1):
        if not isinstance(fd, dict) or set(fd) != {"lhs", "rhs"}:
            raise ValueError(f"FD {i} 必须含 lhs 与 rhs")
        fds.append((mask(fd["lhs"], f"FD {i} lhs"), mask(fd["rhs"], f"FD {i} rhs", 1)))
    parts = [mask(p, "parts 子表", 1) for p in array(data.get("parts"), "parts", 1, 12)]
    covered = 0
    for part in parts:
        covered |= part
    if len(set(parts)) != len(parts) or covered != (1 << len(attrs)) - 1:
        raise ValueError("子表须互异且联合覆盖全部属性")
    qs = [mask(q, "queries 查询") for q in array(data.get("queries", []), "queries", 0, 32)]
    return Problem(attrs, fds, parts, qs)


def closure(problem, seed, trace=None):
    known = seed
    while True:
        start = known
        for i, (lhs, rhs) in enumerate(problem.fds, 1):
            added = rhs & ~known
            if lhs & known == lhs and added:
                known |= added
                if trace is not None:
                    trace.append(dict(fd=i, added=problem.names(added)))
        if known == start:
            return known


def global_analysis(p):
    @lru_cache(maxsize=None)
    def close(seed):
        return closure(p, seed)

    # Any attribute absent from every RHS must be in each key.
    required = p.universe
    for _, rhs in p.fds:
        required &= ~rhs
    optional = sorted((m for m in range(1 << len(p.attrs)) if not m & required),
                      key=int.bit_count)
    keys = []
    for subset in optional:
        candidate = required | subset
        if any(key & candidate == key for key in keys):
            continue
        if close(candidate) == p.universe:
            keys.append(candidate)
    queries = []
    for seed in p.queries:
        steps = []
        result = closure(p, seed, steps)
        queries.append(dict(seed=p.names(seed), result=p.names(result), steps=steps))

    checks = []
    for fd, (lhs, rhs) in enumerate(p.fds, 1):
        known = lhs
        steps = []
        while True:
            before = known
            for part_number, part in enumerate(p.parts, 1):
                local = known & part
                added = close(local) & part & ~known
                if added:
                    derivation = []
                    closure(p, local, derivation)
                    steps.append(dict(part=part_number, seed=p.names(local),
                                      added=p.names(added), derivation=derivation))
                    known |= added
            if before == known:
                break
        ok = known & rhs == rhs
        # These two tuples agree precisely on the projected closure. Each
        # agreeing local determinant has its local dependent in 'known'.
        witness = None if ok else [[0] * len(p.attrs),
                                   [int(not known & (1 << i)) for i in range(len(p.attrs))]]
        checks.append(dict(fd=fd, ok=ok, reached=p.names(known), missing=p.names(rhs & ~known),
                           steps=steps, witness=witness))
    return dict(keys=[p.names(k) for k in keys], closures=queries,
                preservation=dict(preserved=all(c["ok"] for c in checks), checks=checks))


def initial(p):
    # Values in different columns belong to different domains. 0 is
    # distinguished, and positive row numbers name other values in each column.
    return [[0 if part & (1 << i) else row for i in range(len(p.attrs))]
            for row, part in enumerate(p.parts, 1)]


def available(p, table):
    for fd, (lhs, rhs) in enumerate(p.fds, 1):
        left_cols, right_cols = p.indices(lhs), p.indices(rhs)
        for r, s in combinations(range(len(table)), 2):
            if all(table[r][i] == table[s][i] for i in left_cols):
                for col in right_cols:
                    a, b = table[r][col], table[s][col]
                    if a != b:
                        yield fd, r, s, col, max(a, b), min(a, b)


def replace(table, col, old, new):
    for row in table:
        if row[col] == old:
            row[col] = new


def conclusion(table, initial_table, steps):
    extra = [0] * len(table[0])
    w = next((r for r, row in enumerate(table, 1) if row == extra), None)
    # Every part has a row agreeing with 'extra' on its columns. No all-zero
    # row at saturation means this actual FD-legal relation gains a tuple.
    counterexample = None if w is not None else dict(rows=[list(t) for t in dict.fromkeys(
        tuple(row) for row in table)], extra=extra)
    return dict(initial=initial_table, steps=steps, final=table, lossless=w is not None,
                witness_row=w, counterexample=counterexample)


def chase(p):
    start = initial(p)
    table = [r.copy() for r in start]
    steps = []
    while True:
        changed = False
        # Earlier global substitutions do not invalidate agreement on a LHS.
        for fd, r, s, col, old, new in available(p, table):
            steps.append(dict(fd=fd, rows=[r + 1, s + 1], column=p.attrs[col], old=old, new=new))
            replace(table, col, old, new)
            changed = True
        if not changed:
            return conclusion(table, start, steps)


def analyze(spec):
    p = parse(spec)
    return dict(version=1, attributes=p.attrs, **global_analysis(p), chase=chase(p))


def identical(left, right):
    # Strict JSON comparison keeps True distinct from 1 and 1.0.
    return json.dumps(left, sort_keys=True, ensure_ascii=False) == json.dumps(
        right, sort_keys=True, ensure_ascii=False)


def replay(spec, report):
    """Verify an arbitrary legal ordering of merges, then check every reported claim."""
    p = parse(spec)
    if not isinstance(report, dict) or not isinstance(report.get("chase"), dict):
        raise ValueError("报告缺少 chase")
    cert = report["chase"]
    start = initial(p)
    table = [row.copy() for row in start]
    steps = array(cert.get("steps"), "chase.steps", 0, len(p.attrs) * len(p.parts))
    for n, step in enumerate(steps, 1):
        if not isinstance(step, dict) or set(step) != {"fd", "rows", "column", "old", "new"}:
            raise ValueError(f"合并 {n} 字段不符")
        fd, pair = step["fd"], step["rows"]
        if type(fd) is not int or not 1 <= fd <= len(p.fds):
            raise ValueError(f"合并 {n} 依赖编号无效")
        if (not isinstance(pair, list) or len(pair) != 2 or
                any(type(v) is not int or not 1 <= v <= len(table) for v in pair) or pair[0] == pair[1]):
            raise ValueError(f"合并 {n} 行号无效")
        if step["column"] not in p.attrs:
            raise ValueError(f"合并 {n} 列名无效")
        r, s = [table[k-1] for k in pair]
        col = p.attrs.index(step["column"])
        lhs, rhs = p.fds[fd-1]
        if not rhs & (1 << col) or any(r[i] != s[i] for i in p.indices(lhs)):
            raise ValueError(f"合并 {n} 未满足依赖条件")
        old, new = step["old"], step["new"]
        if (type(old) is not int or type(new) is not int or old == new or old == 0 or
                {r[col], s[col]} != {old, new}):
            raise ValueError(f"合并 {n} 替换值无效")
        replace(table, col, old, new)
    if next(available(p, table), None) is not None:
        raise ValueError("证书提前结束，表仍未饱和")
    expected = dict(version=1, attributes=p.attrs, **global_analysis(p),
                    chase=conclusion(table, start, steps))
    if not identical(report, expected):
        raise ValueError("报告与重放结果不一致")
    return True
