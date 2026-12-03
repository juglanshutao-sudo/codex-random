import argparse
import json
from pathlib import Path

from blocks import analyze
from market import load_market


def displayed(value):
    return json.dumps(value, ensure_ascii=False)


def summary(model, report):
    rows, cols = report['row_order'], report['column_order']
    if 'matrix_market' in report:
        meta = report['matrix_market']
        print(f"Matrix Market · {meta['field']} {meta['symmetry']} · {meta['policy']} | "
              f"存储记录 {meta['records']} → 展开关联 {meta['expanded_incidence']}")
    rank = report['structural_rank']
    print(f"方程分块  |  {len(rows)} 条方程 × {len(cols)} 个未知量  |  结构秩 {rank}")
    print(f"过定区多 {report['hall_surplus_equations']} 条方程，欠定区多 {report['hall_surplus_unknowns']} 个未知量。")
    print("结构分区和良定方块（按依赖先后）")
    for group in report['blocks']:
        print(f"  {group['id']:4} 方程 {displayed(group['equations'])}")
        print(f"       变量 {displayed(group['unknowns'])}")
    for side, title in [('over', '方程过剩'), ('under', '未知量过剩')]:
        for index, part in enumerate(report['singular_components'][side], start=1):
            print(f"  {title} {index}（差额 {part['deficiency']}）"
                  f" 方程 {displayed(part['equations'])} 变量 {displayed(part['unknowns'])}")
    if report['dependencies']:
        print('跨块关联')
        for d in report['dependencies']:
            r, c = d['incidence'][0]
            print(f"  {d['from']} → {d['to']}    {displayed(r)} 用到 {displayed(c)}（共 {len(d['incidence'])} 项）")
    if len(cols) <= 30 and len(rows) <= 60:
        print('置换后矩阵   ◆ 匹配   × 关联   · 零')
        matches = set(map(tuple, report['matching']))
        edges = set(map(tuple, model['incidence']))
        for r in rows:
            line = ' '.join('◆' if (r,c) in matches else '×' if (r,c) in edges else '·' for c in cols)
            print(f"  {line}    {displayed(r)}")
        print("列序  " + displayed(cols))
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
    ap.add_argument('model', type=Path, help='UTF-8 关联表 JSON 或 .mtx / .mtx.gz 稀疏矩阵')
    ap.add_argument('--json', action='store_true', help='打印完整机器可读证书')
    ap.add_argument('--incidence', choices=('nonzero', 'stored'), help='Matrix Market 的有效非零或存储位置（默认 nonzero）')
    args = ap.parse_args()
    try:
        metadata = None
        if args.model.name.lower().endswith(('.mtx', '.mtx.gz')):
            model, metadata = load_market(args.model, args.incidence or 'nonzero')
        else:
            if args.incidence:
                raise ValueError('--incidence requires an .mtx or .mtx.gz file')
            model = json.loads(args.model.read_text(encoding='utf-8'), object_pairs_hook=unique_fields)
        result = analyze(model)
        if metadata is not None:
            result['matrix_market'] = metadata
    except (ValueError, OSError, EOFError) as e:
        ap.exit(2, f'输入错误：{e}\n')
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        summary(model, result)


if __name__ == '__main__':
    main()
