"""运行 python cut.py examples/BR.json 查看可走的每条边。"""
import argparse
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from game import Board, Solver, DEFAULT_BUDGET

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def encode(x):
    return json.dumps(x, ensure_ascii=False, indent=2) + '\n'

def write_certificate(path, cert):
    temporary = None
    try:
        with NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(cert, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

def analyze(spec, first, moves, budget):
    board = Board(spec)
    solver = Solver(board, budget)
    state = board.initial
    solver.value(state)
    player = first
    history = []
    for cut in moves:
        row = next((r for r in solver.describe(state)['moves'] if r['cut'] == cut), None)
        if row is None:
            raise ValueError(f'第 {len(history)+1} 步：{cut!r} 不在当前接地局面')
        if player != row['color']:
            raise ValueError(f'第 {len(history)+1} 步：轮到 {player}，不可剪 {row["color"]} 边 {cut!r}')
        history.append(dict(before=state, **row))
        state = row['next']
        player = 'R' if player == 'B' else 'B'
    result = dict(initial=board.initial, initially_fallen=board.ids(board.full ^ board.initial),
                  initial_value=str(solver.value(board.initial)), history=history, turn=player,
                  position=solver.describe(state), visited=len(solver.values), budget=budget)
    return result, solver

def show(result):
    fmt = lambda xs: '、'.join(xs) or '∅'
    p = result['position']
    print(f'开局值 {result["initial_value"]}　初始未接地边 {fmt(result["initially_fallen"])}')
    for row in result['history']:
        print(f'  {row["color"]} 剪 {row["cut"]}　随落 {fmt(row["fallen"])}　余局 {row["value"]}')
    print(f'现存 {fmt(p["live"])}　局值 {p["value"]}　下一手 {result["turn"]}')
    print(f'蓝方最佳选项 {p["bounds"]["B"] or "−∞"}　红方最佳选项 {p["bounds"]["R"] or "+∞"}')
    print(f'蓝先胜者 {p["winner"]["B_first"]}　红先胜者 {p["winner"]["R_first"]}')
    for m in p['moves']:
        mark = ' ★' if m['optimal'] else ''
        print(f'  {m["color"]} 剪 {m["cut"]}　随落 {fmt(m["fallen"])}　余值 {m["value"]}{mark}')
    print(f'★ 为该色最优余值　已访问 {result["visited"]} 个局面，限额 {result["budget"]}')

def main():
    cli = argparse.ArgumentParser(description='红蓝接地图精确局值、最优剪法与回放')
    cli.add_argument('graph', type=Path)
    cli.add_argument('--first', choices=['B','R'], default='B')
    cli.add_argument('--play', action='append', default=[], metavar='ID', help='依次重复此选项进行交替剪边')
    cli.add_argument('--limit', type=int, default=DEFAULT_BUDGET)
    cli.add_argument('--json', action='store_true', help='输出机器可读的局面报告')
    cli.add_argument('--certificate', type=Path, help='写出完整 DAG 和回放信息')
    a = cli.parse_args()
    try:
        if a.certificate and a.certificate.exists() and a.graph.samefile(a.certificate):
            raise ValueError('证书路径与输入图指向同一个文件')
        spec = read(a.graph)
        r, s = analyze(spec, a.first, a.play, a.limit)
        if a.certificate:
            cert = dict(format='ground-cut/1', graph=spec, first=a.first, play=a.play, report=r,
                        states=[s.describe(mask) for mask in sorted(s.values)])
            write_certificate(a.certificate, cert)
        if a.json:
            print(encode(r), end='')
        else:
            show(r)
    except (OSError, ValueError) as err:
        cli.exit(2, f'无法完成：{err}\n')

if __name__ == '__main__':
    main()
