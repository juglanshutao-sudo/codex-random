#!/usr/bin/env python3
"""Run level-design assertions or replay an exact witness. Python 3.9+."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys

from geometry import first_hit, impact, walk
from verdict import describe

POLICIES = ('open', 'closed')
SCHEMA = 'corner-sight/witness-1'


class InputError(ValueError):
    pass


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        raise InputError(f'{path} 第 {e.lineno} 行第 {e.colno} 列：{e.msg}') from e


def write_new(path, data):
    with Path(path).open('x', encoding='utf-8') as f:
        f.write(data)


def validate_grid(scene):
    if not isinstance(scene, dict):
        raise InputError('场景须为 JSON 对象')
    grid = scene.get('grid')
    if not isinstance(grid, list) or not grid:
        raise InputError('grid 须为含至少一行的 ASCII 地图')
    for y, row in enumerate(grid):
        if not isinstance(row, str) or not row:
            raise InputError(f'grid[{y}] 须为非空字符串')
        if len(row) != len(grid[0]):
            raise InputError(f'grid[{y}] 宽 {len(row)}，第一行宽 {len(grid[0])}')
        for x, tile in enumerate(row):
            if tile not in '.#':
                raise InputError(f'grid[{y}][{x}] 含未知格 {tile!r}，应为 . 或 #')
    return grid


def validate(scene):
    grid = validate_grid(scene)
    queries = scene.get('queries')
    if not isinstance(queries, list) or not queries:
        raise InputError('queries 须含至少一条断言')
    ids = set()
    for i, q in enumerate(queries):
        where = f'queries[{i}]'
        if not isinstance(q, dict):
            raise InputError(f'{where} 须为对象')
        name = q.get('id')
        if not isinstance(name, str) or not name.strip() or not name.isprintable():
            raise InputError(f'{where}.id 须为可打印的非空名称')
        if name in ids:
            raise InputError(f'{where}.id 名称重复 {name!r}')
        ids.add(name)
        for key in ('from', 'to'):
            pos = q.get(key)
            if not isinstance(pos, list) or len(pos) != 2 or any(type(v) is not int for v in pos):
                raise InputError(f'{where}.{key} 须为两个整数 [x,y]')
            x, y = pos
            if not (0 <= x < len(grid[0]) and 0 <= y < len(grid)):
                raise InputError(f'{where}.{key} {pos} 越界，地图宽 {len(grid[0])} 高 {len(grid)}')
            if grid[y][x] == '#':
                raise InputError(f'{where}.{key} {pos} 位于墙格，端点须为地板')
        expect = q.get('expect')
        if not isinstance(expect, dict) or set(expect) != set(POLICIES) or any(type(v) is not bool for v in expect.values()):
            raise InputError(f'{where}.expect 须含 open、closed 两个布尔值')
    return scene


def walls_of(grid):
    return {(x, y) for y, row in enumerate(grid) for x, c in enumerate(row) if c == '#'}


def position(start, end, t):
    return tuple(Fraction(2 * a + 1, 2) + t * (b - a) for a, b in zip(start, end))


def make_report(scene):
    walls = walls_of(scene['grid'])
    results = []
    for q in scene['queries']:
        start, end = tuple(q['from']), tuple(q['to'])
        events = tuple(walk(start, end))
        trace = []
        for e in events:
            trace.append(dict(t=str(e.t), point=[str(r) for r in position(start, end, e.t)],
                              entered=list(e.entered), grazed=[list(p) for p in e.grazed],
                              blockers={k: [list(p) for p in impact(e, walls, k)] for k in POLICIES}))
        outcomes = {}
        for k in POLICIES:
            hit = first_hit(events, walls, k)
            first = None if hit is None else dict(t=str(hit[0]), cells=[list(p) for p in hit[1]])
            visible = hit is None
            outcomes[k] = dict(visible=visible, expected=q['expect'][k],
                               passed=visible == q['expect'][k], first=first)
        results.append(dict(id=q['id'], outcomes=outcomes, events=trace))
    return dict(schema=SCHEMA, scene=scene, results=results)


def checked_report(raw):
    if not isinstance(raw, dict) or raw.get('schema') != SCHEMA:
        raise InputError(f'报告须使用 {SCHEMA}')
    report = make_report(validate(raw.get('scene')))
    # Canonical JSON distinguishes booleans from integers during integrity checks.
    if json.dumps(report, sort_keys=True) != json.dumps(raw, sort_keys=True):
        raise InputError('见证与内嵌地图重算结果不符，请重新导出')
    return report


def coord(cell):
    return '(' + ','.join(map(str, cell)) + ')'


def coords(cells):
    return ' '.join(map(coord, cells)) or '—'


def render_summary(report):
    failures = 0
    for r in report['results']:
        for k, out in r['outcomes'].items():
            word = '可见' if out['visible'] else '遮挡'
            expected = '可见' if out['expected'] else '遮挡'
            first = out['first']
            where = f" t={first['t']} {coords(first['cells'])}" if first else ''
            status = 'PASS' if out['passed'] else 'FAIL'
            failures += not out['passed']
            print(f"{status}  {r['id']} / {k:<6}  {word}{where}  预期 {expected}")
    print(f"共 {len(report['results']) * 2} 条策略断言，{failures} 条失败")
    return int(failures > 0)


def replay(args):
    report = checked_report(read_json(args.report))
    for q, result in zip(report['scene']['queries'], report['results']):
        if q['id'] == args.query:
            break
    else:
        raise InputError(f'无此断言 {args.query!r}')
    events = result['events']
    first = result['outcomes'][args.policy]['first']
    default_t = first['t'] if first else events[-1]['t']
    step = args.step if args.step is not None else next(i for i, e in enumerate(events) if e['t'] == default_t)
    if not 0 <= step < len(events):
        raise InputError(f'--step {step} 越界，可用 0…{len(events)-1}')
    e = events[step]
    print(f"{q['id']} / {args.policy}  事件 {step}/{len(events)-1}  t={e['t']}  点 {coord(e['point'])}")
    actual, expected, status, why = describe(result, args.policy)
    print(f"{actual}  设计预期 {expected}  断言{status}  原因 {why}")
    print(f"进入 {coord(e['entered'])}  擦角 {coords(e['grazed'])}  本刻挡墙 {coords(e['blockers'][args.policy])}")
    print('全段首挡 ' + (f"t={first['t']} {coords(first['cells'])}" if first else '无'))
    if args.svg:
        from plate import render
        write_new(args.svg, render(report['scene']['grid'], q, result, args.policy, step))
    return 0


def main():
    parser = argparse.ArgumentParser(description='检查方格地图的中心视线，导出并回放有理数见证。')
    sub = parser.add_subparsers(dest='cmd', required=True)
    run = sub.add_parser('run', help='运行场景中的全部策略断言')
    run.add_argument('scene')
    run.add_argument('--report', metavar='NEW.json', help='新建自含地图和事件的报告')
    rep = sub.add_parser('replay', help='复查报告并定位单个事件')
    rep.add_argument('report')
    rep.add_argument('--query', required=True, help='断言 id')
    rep.add_argument('--policy', choices=POLICIES, required=True)
    rep.add_argument('--step', type=int, help='从 0 起。默认首挡或末次入格')
    rep.add_argument('--svg', metavar='NEW.svg', help='新建此事件的视野图')
    field = sub.add_parser('compare', help='比较同一观察点两种策略下的全部目标格')
    field.add_argument('scene', help='含 grid 的地图或现有场景')
    field.add_argument('--from', dest='origin', nargs=2, type=int, required=True, metavar=('X','Y'))
    output = field.add_mutually_exclusive_group()
    output.add_argument('--json', metavar='NEW.json', help='每格分类、全部变化目标与首挡')
    output.add_argument('--svg', metavar='NEW.svg', help='带计数和逐格标记的差异图')
    args = parser.parse_args()
    try:
        if args.cmd == 'compare':
            from field import compare
            grid = validate_grid(read_json(args.scene))
            x, y = args.origin
            if not (0 <= y < len(grid) and 0 <= x < len(grid[0])):
                raise InputError(f'--from {args.origin} 越界')
            if grid[y][x] == '#':
                raise InputError(f'--from {args.origin} 位于墙格')
            field = compare(grid, (x, y))
            counts = field['counts']
            print(f"观察格 {coord(args.origin)}  均可见 {counts['both_visible']}  "
                  f"仅开方格可见 {counts['open_only']}  均受阻 {counts['both_blocked']}  墙 {counts['walls']}")
            if args.json:
                write_new(args.json, json.dumps(field, indent=2, ensure_ascii=False) + '\n')
            elif args.svg:
                from field_plate import render
                write_new(args.svg, render(field))
            else:
                for item in field['differences']:
                    first = item['closed_first']
                    print(f"{coord(item['target'])}  闭方格首挡 t={first['t']} {coords(first['cells'])}")
            return 0
        if args.cmd == 'replay':
            return replay(args)
        report = make_report(validate(read_json(args.scene)))
        if args.report:
            write_new(args.report, json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        return render_summary(report)
    except (InputError, OSError, UnicodeError) as e:
        print(f'错误：{e}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
