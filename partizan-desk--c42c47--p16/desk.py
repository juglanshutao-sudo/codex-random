#!/usr/bin/env python3
"""左右棋值册 · Partizan Desk"""
import argparse
import json
from pathlib import Path
import sys

from game import Arena, Budget, CLASS_NAMES, Limit
from notation import Book, Invalid, MAX_INPUT


def description(a, g):
    normal = a.canonical(g)
    outcome = a.outcome(g)
    return dict(form=a.label(g), canonical=a.label(normal), outcome=outcome,
                left_starts='左' if outcome in ('L','N') else '右',
                right_starts='右' if outcome in ('R','N') else '左')


def readable_step(a, step):
    row = dict(rule=step['rule'], side=step['side'])
    for key in ('before','option','witness','common','after'):
        if key in step:
            row[key] = a.label(step[key])
    if 'inserted' in step:
        row['inserted'] = [a.label(x) for x in step['inserted']]
    return row


def collect_dag(a):
    # Only expand abbreviated labels, recursively. The resulting named definitions
    # can be copied back to a workbook after removing the display sigil.
    defs = {}
    for g, (left, right) in enumerate(a.nodes):
        key = a.label(g)
        if key.startswith('@'):
            defs[key] = '{' + ','.join(a.label(x) for x in left) + '|' + ','.join(a.label(x) for x in right) + '}'
    return defs


def query(args):
    a = Arena(Budget(args.budget))
    source = ''
    if args.book:
        with args.book.open(encoding='utf-8') as file:
            source = file.read(MAX_INPUT+1)
    book = Book(source, a)
    g = book.read(args.game)
    result = {'status':'ok', 'games':{'G':description(a, g)}}
    if args.action == 'compare':
        h = book.read(args.other)
        result['games']['H'] = description(a, h)
        result['relation'] = a.compare(g, h)
        result['leq'] = {'G ≤ H':a.leq(g, h), 'H ≤ G':a.leq(h, g)}
        if args.context is not None:
            c = book.read(args.context)
            result['context'] = a.label(c)
            for key, board in (('G+C',g),('H+C',h)):
                result['games'][key] = description(a, a.add(board,c))
    result['steps'] = [readable_step(a, step) for step in a.trace]
    result['dag'] = collect_dag(a)
    result['usage'] = {'nodes':len(a.nodes),'states':a.budget.used,'limit':a.budget.limit}
    return result


def report(data):
    out = ['左右棋值册  /  常规制','']
    for key, row in data['games'].items():
        out.extend([f"{key}    {row['form']}  →  {row['canonical']}",
                    f"     {CLASS_NAMES[row['outcome']]} ({row['outcome']})    左先：{row['left_starts']}胜   右先：{row['right_starts']}胜"])
    if 'relation' in data:
        names = {'<':'严格小于','>':'严格大于','=':'等价，可在任意独立和中互换','||':'不可比'}
        out.extend(['',f"比较   G {data['relation']} H    {names[data['relation']]}",
                    '       '+'    '.join(f"{key}：{'是' if val else '否'}" for key,val in data['leq'].items())])
    if 'context' in data:
        out.append('共同子局 C = '+data['context'])
    out.extend(['','化简记录（共享子局只列一次）'])
    if not data['steps']:
        out.append('  已是规范形，无需化简。')
    for n, s in enumerate(data['steps'], 1):
        left = s['side']=='L'
        who = '左' if left else '右'
        opt, witness = s['option'], s['witness']
        if s['rule']=='equivalent':
            why = f"合并等价项 {opt} 与 {witness}，共同规范形 {s['common']}"
        elif s['rule']=='dominated':
            cmp = '≤' if left else '≥'
            why = f'支配：删 {opt}，同侧有 {witness}，且 {opt} {cmp} {witness}'
        else:
            cmp = '≤' if left else '≥'
            insert = '、'.join(s['inserted']) or '∅'
            why = f"可逆：走 {opt} 后对方可答 {witness}，且 {witness} {cmp} 当前局。移除 {opt}，引入 {insert}"
        out.append(f"  {n}. 在 {s['before']} 的{who}项：{why}")
        if 'after' in s:
            out.append('     得 '+s['after'])
    if data['dag']:
        out.extend(['', '共享子局索引']+[f'  {k} = {v}' for k,v in data['dag'].items()])
    u=data['usage']
    out.extend(['',f"结构局面 {u['nodes']}   已用状态 {u['states']} / {u['limit']}"])
    return '\n'.join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description='左右棋值册 · 输入有限无环局面，检查取代规则')
    parser.add_argument('--book', type=Path, help='UTF-8 命名棋谱')
    parser.add_argument('--budget', type=int, default=50000, help='每次查询的状态上限')
    parser.add_argument('--json', action='store_true', help='输出结构化报告')
    parser.add_argument('--output', type=Path, help='写入新报告文件，已有文件会保留')
    actions = parser.add_subparsers(dest='action', required=True)
    inspect = actions.add_parser('inspect', help='规范化并查看胜负、证据')
    inspect.add_argument('game')
    compare = actions.add_parser('compare', help='比较棋值，可指定共同子局')
    compare.add_argument('game')
    compare.add_argument('other')
    compare.add_argument('--context', help='共同子局 C，用于对照 G+C 和 H+C')
    args = parser.parse_args(argv)
    try:
        if args.budget <= 0:
            raise Invalid('状态预算须为正整数')
        data = query(args)
        payload = json.dumps(data, ensure_ascii=False, indent=2) if args.json else report(data)
        if args.output:
            with args.output.open('x', encoding='utf-8') as f:
                f.write(payload+'\n')
        else:
            print(payload)
        return 0
    except (OSError, UnicodeError, Invalid, Limit, RecursionError) as err:
        limited = isinstance(err, (Limit, RecursionError))
        detail = '递归深度已达运行上限' if isinstance(err, RecursionError) else str(err)
        status = 'resource_limit' if limited else 'input_error'
        print(json.dumps({'status':status, 'message':detail}, ensure_ascii=False)
              if args.json else f'{status}  {detail}', file=sys.stderr)
        return 3 if limited else 2


if __name__ == '__main__':
    sys.exit(main())
