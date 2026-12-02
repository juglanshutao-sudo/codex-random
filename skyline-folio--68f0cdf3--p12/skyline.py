"""Skyline puzzle generator and bounded finite-domain enumerator."""
from functools import lru_cache
from itertools import permutations
from random import Random

SIDES = ('north', 'east', 'south', 'west')
SIZES = (3, 4, 5)


def visible(line):
    high = total = 0
    for height in line:
        if height > high:
            total += 1
            high = height
    return total


def observed(grid):
    columns = list(zip(*grid))
    return dict(north=[visible(col) for col in columns],
                east=[visible(reversed(row)) for row in grid],
                south=[visible(reversed(col)) for col in columns],
                west=[visible(row) for row in grid])


def check_clues(clues):
    if not isinstance(clues, dict) or set(clues) != set(SIDES):
        raise ValueError('线索必须含 north、east、south、west 四边')
    if not isinstance(clues['north'], list):
        raise ValueError('每一边须为数字列表')
    n = len(clues['north'])
    if n not in SIZES:
        raise ValueError('支持 3、4、5 阶')
    for side in SIDES:
        values = clues[side]
        if not isinstance(values, list) or len(values) != n or any(
                type(v) is not int or v < 0 or v > n for v in values):
            raise ValueError(f'{side} 边应有 {n} 个 0 到 {n} 的整数')
    return n


@lru_cache(None)
def candidates(n, start, end):
    return tuple(row for row in permutations(range(1, n + 1))
                 if (not start or visible(row) == start)
                 and (not end or visible(reversed(row)) == end))


@lru_cache(None)
def column_masks(n):
    """At row r, mask[r][height] selects compatible full permutations."""
    result = [[0] * (n + 1) for _ in range(n)]
    for index, col in enumerate(candidates(n, 0, 0)):
        for r, value in enumerate(col):
            result[r][value] |= 1 << index
    return result


@lru_cache(None)
def domain_mask(n, start, end):
    domain = set(candidates(n, start, end))
    return sum(1 << i for i, p in enumerate(candidates(n, 0, 0)) if p in domain)


def enumerate_solutions(clues, limit=2):
    n = check_clues(clues)
    if limit is not None and (type(limit) is not int or limit < 1):
        raise ValueError('搜索上限应是正整数或 None')
    rows = [candidates(n, l, r) for l, r in zip(clues['west'], clues['east'])]
    columns = [domain_mask(n, t, b) for t, b in zip(clues['north'], clues['south'])]
    masks = column_masks(n)
    grids = []
    visited = [0] * (n + 1)

    def visit(path, domains):
        r = len(path)
        visited[r] += 1
        if r == n:
            grids.append(path)
            return
        for row in rows[r]:
            remaining = [d & masks[r][height] for d, height in zip(domains, row)]
            if all(remaining):
                visit(path + (row,), remaining)
                if limit is not None and len(grids) >= limit:
                    return

    visit((), columns)
    return grids, visited


def shuffled_latin(n, rng):
    order = list(range(n))
    rows = rng.sample(order, n)
    cols = rng.sample(order, n)
    symbols = rng.sample(range(1, n + 1), n)
    return tuple(tuple(symbols[(r + c) % n] for c in cols) for r in rows)


def generate(n, seed):
    if type(n) is not int or n not in SIZES or type(seed) is not int or abs(seed) > 999_999_999:
        raise ValueError('阶数须为 3 到 5，种子须为绝对值小于十亿的整数')
    rng = Random(seed)
    for attempt in range(1, 258):
        if attempt < 257:
            grid = shuffled_latin(n, rng)
        else:
            # A cyclic square's west clues force the increasing suffix of every row.
            grid = tuple(tuple((r + c) % n + 1 for c in range(n)) for r in range(n))
        clues = observed(grid)
        if len(enumerate_solutions(clues)[0]) == 1:
            break
    else:
        raise RuntimeError('未找到可由四边确定的盘面')
    positions = [(side, i) for side in SIDES for i in range(n)]
    rng.shuffle(positions)
    for side, i in positions:
        old = clues[side][i]
        clues[side][i] = 0
        if len(enumerate_solutions(clues)[0]) != 1:
            clues[side][i] = old

    solution = list(map(list, grid))
    _, counts = enumerate_solutions(clues)
    essential = []
    for side in SIDES:
        for i, old in enumerate(clues[side]):
            if not old:
                continue
            weaker = {s: v[:] for s, v in clues.items()}
            weaker[side][i] = 0
            grids, _ = enumerate_solutions(weaker)
            alternate = next(g for g in grids if g != grid)
            essential.append(dict(side=side, index=i, alternative=list(map(list, alternate))))
    return (dict(format='skyline-folio/1', size=n, seed=seed, clues=clues),
            dict(solution=solution, surviving_prefixes=counts, essential=essential))
