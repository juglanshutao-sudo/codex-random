import argparse
import json
from pathlib import Path
import sys

from blocks import analyze


def summary(model, report):
    rows, cols = report['row_order'], report['column_order']
    rank = report['structural_rank']
    print(f"方程分块  |  {len(rows)} 条方程 × {len(cols)} 个未知量  |  结构秩 {rank}")
    print(f"过定区多 {report['hall_surplus_equations']} 条方程，欠定区多 {report['hall_surplus_unknowns']} 个未知量。")
    print("结构分区和良定方块（按依赖先后）")
    for group in report['blocks']:
        print(f"  {group['id']:4} 方程 {', '.join(group['equations']) or '∅'}")
        print(f"       变量 {', '.join(group['unknowns']) or '∅'}")
    if report['dependencies']:
        print('跨块关联')
        for d in report['dependencies']:
            r, c = d['incidence'][0]
            print(f"  {d['from']} → {d['to']}    {r} 用到 {c}（共 {len(d['incidence'])} 项）")
    if len(cols) <= 30 and len(rows) <= 60:
        print('置换后矩阵   ◆ 匹配   × 关联   · 零')
        matches = set(map(tuple, report['matching']))
        edges = set(map(tuple, model['incidence']))
        for r in rows:
            line = ' '.join('◆' if (r,c) in matches else '×' if (r,c) in edges else '·' for c in cols)
            print(f"  {line}    {r}")
        print("列序  " + ' / '.join(cols))
    else:
        print('大矩阵的行列次序见 --json 输出。')


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON field: {key}')
        result[key] = value
    return result


def main():
    ap = argparse.ArgumentParser(description='按 Dulmage–Mendelsohn 分解命名方程结构，O 过定、B 良定、U 欠定。')
    ap.add_argument('model', type=Path, help='UTF-8 关联表 JSON')
    ap.add_argument('--json', action='store_true', help='打印完整机器可读证书')
    args = ap.parse_args()
    try:
        model = json.loads(args.model.read_text(encoding='utf-8'), object_pairs_hook=unique_fields)
        result = analyze(model)
    except (ValueError, OSError) as e:
        ap.exit(2, f'输入错误：{e}\n')
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        summary(model, result)


if __name__ == '__main__':
    main()
