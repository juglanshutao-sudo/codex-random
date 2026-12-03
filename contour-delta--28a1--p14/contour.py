"""Review one gvar tuple represented as independent contours of integer points."""
import argparse
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import json
from math import sqrt
from pathlib import Path
import sys

from iup import distance2, infer, optimize


class InputError(ValueError):
    pass


def tolerance_value(value):
    if isinstance(value, bool) or not isinstance(value, (str, Decimal, int)):
        raise InputError('容差须为非负数')
    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise InputError('容差须为非负数') from exc
    if not number.is_finite() or not 0 <= number <= 65535 or number.as_tuple().exponent < -6:
        raise InputError('容差范围为 0 至 65535，最多六位小数')
    return Fraction(number) if number else Fraction(0)


def vectors(value, name, n=None, partial=False):
    if not isinstance(value, list) or (n is not None and len(value) != n):
        raise InputError(f'{name} 长度必须与点数相同')
    result = []
    for i, v in enumerate(value):
        if partial and v is None:
            result.append(None)
        elif (isinstance(v, list) and len(v) == 2 and
              all(type(x) is int and -32768 <= x <= 32767 for x in v)):
            result.append(tuple(v))
        else:
            raise InputError(f'{name}[{i}] 需要两个 16 位有符号整数' + ('或 null' if partial else ''))
    return result


def name_of(value, default):
    if value is None:
        return default
    if not isinstance(value, str) or len(value) > 100 or any(ord(ch) < 32 or 0xD800 <= ord(ch) <= 0xDFFF or ord(ch) in (0xFFFE,0xFFFF) for ch in value):
        raise InputError('名称需要不超过 100 字的单行文本')
    return value


def mask(target, indices):
    kept = set(indices)
    return [v if i in kept else None for i, v in enumerate(target)]


def exact(x):
    return int(x) if int(x) == x else str(x)


def rule_text(rule, axis_id, point, trace, given):
    fixed = {'explicit': '显式', 'no_anchor': '无锚点，取 0', 'single_anchor': '单锚点，整轮廓平移',
             'same_coord_same_delta': '同坐标同位移，沿用', 'same_coord_conflict': '同坐标异位移，取 0',
             'clamp_low': '钳在低坐标端', 'clamp_high': '钳在高坐标端'}
    if rule != 'interpolate':
        return fixed[rule]
    a, b = point['neighbors']
    c, low, high = (trace[i]['coord'][axis_id] for i in (point['point'], a, b))
    da, db = given[a][axis_id], given[b][axis_id]
    return f'{da} + ({db} − {da}) × ({c} − {low}) / ({high} − {low})'


def analyze_contour(source, index, tolerance, removals):
    if not isinstance(source, dict):
        raise InputError('每条轮廓应是对象')
    coords = vectors(source.get('coords'), 'coords')
    n = len(coords)
    if not 1 <= n <= 64:
        raise InputError('每条轮廓支持 1 至 64 点')
    given = vectors(source.get('deltas'), 'deltas', n, partial=True)
    target = None
    if 'target' in source:
        target = vectors(source['target'], 'target', n)
        if any(d is not None and d != t for d, t in zip(given, target)):
            raise InputError('显式位移与对应的完整目标不一致')
    elif all(d is not None for d in given):
        target = given.copy()
    for i in removals:
        if not 0 <= i < n:
            raise InputError(f'轮廓 {index} 缺少点 {i}')
        given[i] = None
    retained = [i for i, d in enumerate(given) if d is not None]
    trace = infer(coords, given)
    rows = []
    for row in trace:
        i = row['point']
        expressions = [rule_text(rule, k, row, trace, given) for k, rule in enumerate(row['rules'])]
        err2 = None if target is None else distance2(row['delta'], target[i])
        rows.append(dict(index=i, coord=coords[i], delta=list(map(exact, row['delta'])), target=target[i] if target else None,
                         neighbors=row['neighbors'], rules=row['rules'], derivation=expressions,
                         error_squared=exact(err2) if err2 is not None else None))
    name = name_of(source.get('name'), f'轮廓 {index}')
    report = dict(name=name, index=index, retained=retained, points=rows, first_failure=None,
                  max_error=None, max_error_squared=None, optimal=None, deletion_only=None)
    if target is not None:
        errs = [distance2(row['delta'], t) for row, t in zip(trace, target)]
        report['max_error_squared'] = exact(max(errs))
        report['max_error'] = sqrt(max(errs))
        report['first_failure'] = next((i for i, e in enumerate(errs) if e > tolerance ** 2), None)
        opt = optimize(coords, target, tolerance)
        opt['removable_from_full'] = n - len(opt['anchors'])
        opt_trace = infer(coords, mask(target, opt['anchors']))
        opt['deltas'] = [[exact(v) for v in r['delta']] for r in opt_trace]
        opt['max_error_squared'] = exact(max(distance2(r['delta'], t) for r, t in zip(opt_trace, target)))
        report['optimal'] = opt
        if len(retained) == n:
            restricted = {k: opt[k] for k in ('anchors', 'solutions', 'mandatory')}
        else:
            restricted = optimize(coords, target, tolerance, retained)
        if restricted is not None:
            restricted['further_removable'] = len(retained) - len(restricted['anchors'])
        report['deletion_only'] = restricted
    return report


def analyze(source, override=None, drops=()):
    if not isinstance(source, dict) or not isinstance(source.get('contours'), list) or not 1 <= len(source['contours']) <= 16:
        raise InputError('输入需含 1 至 16 条 contours')
    tolerance = tolerance_value(source.get('tolerance', 0) if override is None else override)
    removals = [[] for _ in source['contours']]
    for token in drops:
        try:
            c, i = (int(s) for s in token.split(':'))
        except ValueError as exc:
            raise InputError('--drop 的格式为 轮廓号:点号') from exc
        if not 0 <= c < len(removals):
            raise InputError(f'缺少轮廓 {c}')
        removals[c].append(i)
    return dict(title=name_of(source.get('title'), '轮廓位移'), tolerance=exact(tolerance),
                contours=[analyze_contour(c, j, tolerance, removals[j]) for j, c in enumerate(source['contours'])])


def summary(report):
    lines = [f"{report['title']}  |  逐点欧氏容差 {report['tolerance']}"]
    for c in report['contours']:
        lines.append(f"\n[{c['index']}] {c['name']} · 当前锚点 {c['retained']}")
        if c['optimal'] is None:
            lines.append('只有部分位移，目标误差与最优点数未知。')
        else:
            opt = c['optimal']
            fail = c['first_failure']
            lines.append(f"最大误差 {c['max_error']:.6g}，首个超差点 {fail if fail is not None else '无'}")
            lines.append(f"全量最优保留 {opt['anchors']}，可省 {opt['removable_from_full']} 点；"
                         f"共 {opt['solutions']} 个最优解，共同必留点 {opt['mandatory']}")
            restricted = c['deletion_only']
            lines.append('从当前显式点继续删除无法达标。' if restricted is None else
                         f"只从当前锚点中挑选，可再删 {restricted['further_removable']} 点，保留 {restricted['anchors']}")
        for p in c['points']:
            steps = [f"{axis} {exp} → {value}" for axis, exp, value in zip('XY', p['derivation'], p['delta'])]
            lines.append(f"  p{p['index']:02} {p['coord']}  邻点 {p['neighbors']}  " + '  /  '.join(steps) +
                         ('' if p['error_squared'] is None else f"  |  误差² {p['error_squared']}"))
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--tolerance', help='覆盖逐点欧氏容差')
    parser.add_argument('--drop', action='append', default=[], metavar='C:P', help='去掉一个显式点，可重复')
    parser.add_argument('--json', type=Path, help='写详细 JSON 报告')
    parser.add_argument('--svg', type=Path, help='写叠印样张')
    args = parser.parse_args()
    try:
        source = json.loads(args.input.read_text(encoding='utf8'), parse_float=Decimal)
        report = analyze(source, args.tolerance, args.drop)
        if args.json:
            args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
        if args.svg:
            from specimen import render
            args.svg.write_text(render(report), encoding='utf8')
        print(summary(report))
    except (OSError, ValueError) as err:
        print(f'输入或输出错误：{err}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
