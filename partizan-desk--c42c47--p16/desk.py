#!/usr/bin/env python3
"""左右棋值册 · Partizan Desk"""
import argparse
import json
from pathlib import Path
import sys

from game import Arena, Budget, CLASS_NAMES, Limit
from notation import Book, Invalid, MAX_INPUT


def description(a, g, show):
    normal = a.canonical(g)
    outcome = a.outcome(g)
    return dict(form=show(g), canonical=show(normal), outcome=outcome,
                left_starts='左' if outcome in ('L','N') else '右',
                right_starts='右' if outcome in ('R','N') else '左')


def readable_step(show, step):
    row = dict(rule=step['rule'], side=step['side'])
    for key in ('before','option','witness','common','after'):
        if key in step:
            row[key] = show(step[key])
    if 'inserted' in step:
        row['inserted'] = [show(x) for x in step['inserted']]
    return row


def collect_dag(a, roots):
    pending = list(roots)
    visited = set()
    definitions = {}
    while pending:
        g = pending.pop()
        if g in visited:
            continue
        visited.add(g)
        left, right = a.nodes[g]
        pending.extend(left+right)
        key = a.label(g)
        if key.startswith('pd_'):
            options = [','.join(a.label(x) for x in side) for side in (left, right)]
            definitions[key] = '{'+'|'.join(options)+'}'
    return dict(sorted(definitions.items()))


def workbook(data):
    lines = ['# 左右棋值册 UTF-8 · 可独立重读的子局册']
    lines.extend(f'{key} = {form}' for key, form in data['dag'].items())
    for key, row in data['games'].items():
        name = key.replace('+', '_plus_')
        lines.extend([f'original_{name} = {row["form"]}',
                      f'result_{name} = {row["canonical"]}'])
    if 'context' in data:
        lines.append('context_C = '+data['context'])
    source = '\n'.join(lines)+'\n'
    if len(source) > MAX_INPUT:
        raise Limit(f'独立棋谱超过可重读长度上限 {MAX_INPUT} 字符')
    return source


def query(args):
    a = Arena(Budget(args.budget))
    roots = set()

    def show(g):
        roots.add(g)
        return a.label(g)

    source = ''
    if args.book:
        with args.book.open(encoding='utf-8') as file:
            source = file.read(MAX_INPUT+1)
    book = Book(source, a)
    g = book.read(args.game)
    result = {'status':'ok', 'games':{'G':description(a, g, show)}}
    if args.action == 'compare':
        h = book.read(args.other)
        result['games']['H'] = description(a, h, show)
        result['relation'] = a.compare(g, h)
        result['leq'] = {'G ≤ H':a.leq(g, h), 'H ≤ G':a.leq(h, g)}
        equal = result['relation'] == '='
        if args.context is not None or (not equal and not args.relation_only):
            automatic = args.context is None
            c = a.negative(a.canonical(g)) if automatic else book.read(args.context)
            result['context'] = show(c)
            for key, board in (('G+C',g),('H+C',h)):
                component = a.canonical(board) if automatic else board
                result['games'][key] = description(a, a.add(component,c), show)
            separates = result['games']['G+C']['outcome'] != result['games']['H+C']['outcome']
            result['witness'] = {'source':'negative_G' if automatic else 'provided',
                                 'status':'separated' if separates else
                                 ('equivalent' if equal else 'inconclusive')}
        elif equal:
            result['witness'] = {'source':'order','status':'equivalent'}
    result['steps'] = [readable_step(show, step) for step in a.trace]
    result['dag'] = collect_dag(a, roots)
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
        witness = data['witness']
        label = '自动构造 C = −G = ' if witness['source']=='negative_G' else '指定子局 C = '
        out.append(label+data['context'])
        if witness['status']=='separated':
            first, second = (data['games'][key] for key in ('G+C','H+C'))
            out.append(f"区分见证   G+C 为 {CLASS_NAMES[first['outcome']]}，H+C 为 {CLASS_NAMES[second['outcome']]}。")
        elif witness['status']=='inconclusive':
            out.append('此子局下两盘胜负相同；省略 --context 可自动构造区分见证。')
    if data.get('witness',{}).get('status')=='equivalent':
        out.append('双向偏序成立，任意共同子局都将保留相同胜负。')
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
    destination = parser.add_mutually_exclusive_group()
    destination.add_argument('--export-book', type=Path, help='新建可独立复开的规范棋谱')
    destination.add_argument('--output', type=Path, help='写入新报告文件，已有文件会保留')
    actions = parser.add_subparsers(dest='action', required=True)
    inspect = actions.add_parser('inspect', help='规范化并查看胜负、证据')
    inspect.add_argument('game')
    compare = actions.add_parser('compare', help='比较棋值，可指定共同子局')
    compare.add_argument('game')
    compare.add_argument('other')
    contexts = compare.add_mutually_exclusive_group()
    contexts.add_argument('--relation-only', action='store_true', help='仅判偏序，节省构造见证的状态')
    contexts.add_argument('--context', help='共同子局 C，用于对照 G+C 和 H+C')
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
            if args.export_book:
                content = workbook(data)
                with args.export_book.open('x', encoding='utf-8') as f:
                    f.write(content)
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
