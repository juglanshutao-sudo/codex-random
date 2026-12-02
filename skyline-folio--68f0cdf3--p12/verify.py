"""Independent certificate checker, using explicit legal column prefixes and DFS."""
import argparse
import json
from itertools import permutations
from pathlib import Path

SIDES = ('north', 'east', 'south', 'west')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_puzzle(data):
    require(isinstance(data, dict) and data.get('format') == 'skyline-folio/1', '未知题目格式')
    n = data.get('size')
    require(type(n) is int and n in (3, 4, 5), '阶数限 3 到 5')
    require(type(data.get('seed')) is int and abs(data['seed']) < 10**9, '种子超出范围')
    clues = data.get('clues')
    require(isinstance(clues, dict) and set(clues) == set(SIDES), '需要四个方向')
    for side in SIDES:
        values = clues[side]
        require(isinstance(values, list) and len(values) == n and
                all(type(x) is int and 0 <= x <= n for x in values), '边线索有误')
    return n, clues


def view(seq):
    return sum(h == max(seq[:i + 1]) for i, h in enumerate(seq))


def fits(seq, left, right):
    return (not left or view(seq) == left) and (not right or view(seq[::-1]) == right)


def valid_grid(grid, n, clues):
    if not isinstance(grid, list) or len(grid) != n:
        return False
    for row in grid:
        if not isinstance(row, list) or len(row) != n or any(type(x) is not int for x in row):
            return False
    symbols = set(range(1, n + 1))
    for i in range(n):
        row, col = grid[i], [grid[r][i] for r in range(n)]
        if set(row) != symbols or set(col) != symbols:
            return False
        if not fits(row, clues['west'][i], clues['east'][i]):
            return False
        if not fits(col, clues['north'][i], clues['south'][i]):
            return False
    return True


def verify(data, cert):
    n, clues = read_puzzle(data)
    require(isinstance(cert, dict) and valid_grid(cert.get('solution'), n, clues), '答案无效')
    perms = list(permutations(range(1, n + 1)))
    possible_columns = []
    for j in range(n):
        allowed = [p for p in perms if fits(p, clues['north'][j], clues['south'][j])]
        possible_columns.append({p[:k] for p in allowed for k in range(1, n + 1)})
    counts = [0] * (n + 1)
    def walk(columns, depth):
        counts[depth] += 1
        if depth == n:
            return
        for p in perms:
            if fits(p, clues['west'][depth], clues['east'][depth]):
                new = [c + (v,) for c, v in zip(columns, p)]
                if all(c in options for c, options in zip(new, possible_columns)):
                    walk(new, depth + 1)

    walk([()] * n, 0)
    require(counts[-1] == 1, '完整穷举未得唯一解')
    claimed = cert.get('surviving_prefixes')
    require(isinstance(claimed, list) and all(type(x) is int for x in claimed)
            and counts == claimed, '搜索层计数不同')
    needed = {(s, i) for s in SIDES for i in range(n) if clues[s][i]}
    items = cert.get('essential')
    require(isinstance(items, list), '缺少逐条见证')
    for item in items:
        require(isinstance(item, dict) and isinstance(item.get('side'), str)
                and type(item.get('index')) is int, '见证坐标有误')
        s, i = item['side'], item['index']
        require((s, i) in needed, '线索错误或见证重复')
        weaker = {key: val[:] for key, val in clues.items()}
        weaker[s][i] = 0
        other = item.get('alternative')
        require(valid_grid(other, n, weaker) and other != cert['solution'], '删除后第二解无效')
        needed.remove((s, i))
    require(not needed, '缺少线索见证')
    return counts, len(items)


def main():
    parser = argparse.ArgumentParser(description='独立复算唯一解及逐条删除见证')
    parser.add_argument('puzzle', type=Path)
    parser.add_argument('proof', type=Path)
    args = parser.parse_args()
    try:
        docs = [json.loads(p.read_text(encoding='utf-8')) for p in (args.puzzle, args.proof)]
        counts, clues = verify(*docs)
    except (OSError, ValueError) as error:
        parser.exit(2, f'核验失败：{error}\n')
    print(f'唯一解。每层存活数 {counts}；{clues} 条线索的第二解见证全部有效。')


if __name__ == '__main__':
    main()
