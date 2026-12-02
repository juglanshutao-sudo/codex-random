"""Local, explainable pencil-and-paper deductions, independent of the solution."""
from dataclasses import dataclass

from skyline import SIDES, candidates, check_clues

NAMES = dict(north='北', south='南', west='西', east='东')
DIRECTIONS = dict(north='向下', south='向上', west='向右', east='向左')


def digits(values):
    return '、'.join(map(str, values))


@dataclass(frozen=True)
class Opening:
    side: str
    index: int
    clue: int
    row: int
    column: int
    values: tuple
    reason: str

    @property
    def location(self):
        axis = '列' if self.side in ('north', 'south') else '行'
        return f'第 {self.index + 1} {axis}，从{NAMES[self.side]}侧{DIRECTIONS[self.side]}看'

    @property
    def conclusion(self):
        cell = f'第 {self.row+1} 行第 {self.column+1} 列'
        if len(self.values) == 1:
            return f'{cell}只能填 {self.values[0]}。'
        return f'{cell}的候选只剩 {digits(self.values)}。'


def opening(clues):
    n = check_clues(clues)
    options = [(s, i, c) for s in SIDES for i, c in enumerate(clues[s]) if c]
    if not options:
        return None
    # Prefer the one-cell inference, then the strongest bound on the nearest cell.
    side, i, c = min(options, key=lambda triplet: (triplet[2] != 1, -triplet[2]))
    row, col = dict(north=(0,i), south=(n-1,i), east=(i,n-1), west=(i,0))[side]
    if c == 1:
        values = (n,)
        reason = '只见 1 栋，最近的楼须挡住后面所有楼。'
    elif c == n:
        values = (1,)
        reason = f'能看见全部 {n} 栋，楼高须从近到远递增。'
    else:
        values = tuple(range(1, n - c + 2))
        reason = f'要看见 {c} 栋，最近楼之后至少还要有 {c-1} 个更高的数。'
    return Opening(side, i, c, row, col, values, reason)


@dataclass(frozen=True)
class Deduction:
    axis: str
    index: int
    row: int
    column: int
    before: tuple
    after: tuple
    matching: tuple

    @property
    def axis_label(self):
        return '行' if self.axis == 'row' else '列'

    @property
    def cell(self):
        return f'第 {self.row+1} 行第 {self.column+1} 列'

    def question(self):
        return f'先观察第 {self.index+1} {self.axis_label}。{self.cell}还可能有哪些高度？'

    def explanation(self, clues):
        first, last = ('west','east') if self.axis == 'row' else ('north','south')
        ends = '，'.join(f'{NAMES[s]}端 {clues[s][self.index] or "未给"}' for s in (first,last))
        direction = '左到右' if self.axis == 'row' else '上到下'
        domains = ' '.join('['+''.join(map(str,v))+']' for v in self.before)
        count = len(self.matching)
        sample = '、'.join(''.join(map(str,p)) for p in self.matching[:5])
        more = '（只列前五种）' if count > 5 else ''
        return (f'{ends}。从{direction}，各格候选为 {domains}。\n'
                f'各高度恰用一次，同时符合上述候选与两端线索的可行排法有 {count} 种：{sample}{more}。\n'
                f'因此{self.cell}只可能是 {digits(self.after)}。')


def steps(clues):
    """Emit one sound, strictly reducing line-projection deduction at a time."""
    n = check_clues(clues)
    all_values = tuple(range(1, n+1))
    domains = [[all_values for _ in range(n)] for _ in range(n)]
    lines = []
    for axis, first, last in [('row','west','east'),('col','north','south')]:
        for i in range(n):
            coords = [(i,k) if axis == 'row' else (k,i) for k in range(n)]
            lines.append((axis, i, coords, candidates(n, clues[first][i], clues[last][i])))
    while True:
        picks = []
        for axis, i, coords, pool in lines:
            before = tuple(domains[r][c] for r,c in coords)
            matching = tuple(p for p in pool if all(x in d for x,d in zip(p,before)))
            if not matching:
                raise ValueError(f'第 {i+1} {"行" if axis == "row" else "列"}没有任何可行排列')
            for k, (r,c) in enumerate(coords):
                if len(before[k]) == 1:
                    continue
                after = tuple(sorted({p[k] for p in matching}))
                if len(after) < len(before[k]):
                    step = Deduction(axis,i,r,c,before,after,matching)
                    # Prefer a fill, then the fewest arrangements to compare by hand.
                    picks.append(((len(after),len(matching),-len(before[k])), step))
        if not picks:
            return
        _, best = min(picks, key=lambda pair: pair[0])
        domains[best.row][best.column] = best.after
        yield best
