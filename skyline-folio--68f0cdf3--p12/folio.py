"""Command line edition of Skyline Folio."""
import argparse
import json
from pathlib import Path
from secrets import randbelow
from tempfile import TemporaryDirectory

from hints import steps
from printpage import render
from skyline import SIZES, enumerate_solutions, generate, visible
from verify import read_puzzle


def save_edition(n, seed, out):
    if out.exists():
        raise ValueError(f'输出路径已存在，请指定新目录：{out}')
    puzzle, cert = generate(n, seed)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / 'edition'
        stage.mkdir()
        for filename, content in [('puzzle.json', puzzle), ('proof.json', cert)]:
            (stage / filename).write_text(json.dumps(content, indent=2) + '\n', encoding='utf-8')
        (stage / 'puzzle.svg').write_text(render(puzzle), encoding='utf-8')
        (stage / 'answer.svg').write_text(render(puzzle, cert), encoding='utf-8')
        stage.rename(out)
    print(f'{n} 阶 · 题号 {seed} · 题纸与解答已写入 {out}')


def board_text(clues, rows):
    def mark(num):
        return str(num) if num else ' '
    top = '    ' + ' '.join(map(mark, clues['north']))
    bottom = '    ' + ' '.join(map(mark, clues['south']))
    lines = [top]
    for i, row in enumerate(rows):
        cells = ' '.join(map(str, row)) if row else ' '.join('·' for _ in rows)
        lines.append(f' {mark(clues["west"][i])}  {cells}  {mark(clues["east"][i])}')
    return '\n'.join(lines + [bottom])


def conflict(rows, clues):
    n = len(rows)
    for i, row in enumerate(rows):
        if row is None:
            continue
        if sorted(row) != list(range(1, n+1)):
            return f'第 {i+1} 行须各用一次 1 到 {n}'
        for side, seq in [('west', row), ('east', row[::-1])]:
            if clues[side][i] and visible(seq) != clues[side][i]:
                return f'第 {i+1} 行与{"西" if side == "west" else "东"}侧线索冲突'
    for j in range(n):
        col = [row[j] for row in rows if row is not None]
        if len(set(col)) != len(col):
            return f'第 {j+1} 列的高度重复'
        if len(col) == n:
            for side, seq in [('north', col), ('south', col[::-1])]:
                if clues[side][j] and visible(seq) != clues[side][j]:
                    return f'第 {j+1} 列与{"北" if side == "north" else "南"}侧线索冲突'
    return None


def play(data):
    n, clues = read_puzzle(data)
    rows = [None] * n
    print(f'楼影手册 · {n} 阶 · 题号 {data["seed"]}\n每行、每列各用一次 1 至 {n}。'
          '从边数向内看，较高的楼遮住后方矮楼。')
    print('直接输入一行（例如 231），或输入 行号 楼高；输入 - 行号 清空该行，q 离开。')
    while True:
        print(board_text(clues, rows))
        if all(rows):
            print('完成！四边线索和每行、每列均正确。')
            return
        try:
            parts = input(f'第 {rows.index(None)+1} 行 > ').strip().split()
        except EOFError:
            print('\n已离开。')
            return
        if parts == ['q']:
            return
        if len(parts) == 2 and parts[0] == '-' and parts[1] in map(str, range(1,n+1)):
            rows[int(parts[1])-1] = None
            continue
        index = rows.index(None)
        if len(parts) == 2 and parts[0] in map(str, range(1,n+1)):
            index = int(parts.pop(0))-1
        if len(parts) != 1 or len(parts[0]) != n or any(c not in '12345' for c in parts[0]):
            print(f'请输入 {n} 位楼高，或用“行号 楼高”改行。')
            continue
        candidate = rows[:]
        candidate[index] = list(map(int, parts[0]))
        reason = conflict(candidate, clues)
        if reason:
            print('未填入：' + reason)
        else:
            rows = candidate


def guide(data):
    n, clues = read_puzzle(data)
    filled = 0
    print(f'纸笔推理 · {n} 阶 · 题号 {data["seed"]}。按回车逐步揭晓，输入 q 可随时停下。')
    for i, step in enumerate(steps(clues), 1):
        print(f'\n第 {i} 步　{step.question()}')
        if not advance('回车看这一格的理由 > '):
            return
        print(step.explanation(clues))
        if len(step.after) == 1:
            filled += 1
        if filled < n*n and not advance('回车找下一处 > '):
            return
    if filled == n*n:
        print(f'完成！全部 {filled} 格均由已展示的行列推理确定。')
    else:
        print(f'行列候选已无新删减，确定 {filled}/{n*n} 格。如需全盘搜索，请用 solve。')


def advance(prompt):
    try:
        return input(prompt).strip().lower() != 'q'
    except EOFError:
        return False


def main():
    parser = argparse.ArgumentParser(description='楼影手册 · 可印、可验的天际线谜题')
    sub = parser.add_subparsers(dest='command', required=True)
    make = sub.add_parser('make', help='生成一个新题包')
    make.add_argument('--size', type=int, choices=SIZES, default=4)
    make.add_argument('--seed', type=int, help='整数题号，省略时随机')
    make.add_argument('--out', type=Path, required=True)
    for label, purpose in [('play', '终端解题'), ('guide', '在纸上按需查看逐步推理'), ('solve', '穷举并输出解数类别及见证')]:
        sub.add_parser(label, help=purpose).add_argument('puzzle', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'make':
            seed = randbelow(10**9) if args.seed is None else args.seed
            save_edition(args.size, seed, args.out)
            return
        data = json.loads(args.puzzle.read_text(encoding='utf-8'))
        _, clues = read_puzzle(data)
        if args.command == 'play':
            play(data)
        elif args.command == 'guide':
            guide(data)
        else:
            grids, _ = enumerate_solutions(clues)
            print(['无解', '唯一解', '多解（至少两组，下列为两组见证）'][len(grids)])
            for grid in grids:
                print('\n' + '\n'.join(' '.join(map(str,row)) for row in grid))
    except (OSError, ValueError) as error:
        parser.exit(2, f'错误：{error}\n')


if __name__ == '__main__':
    main()
