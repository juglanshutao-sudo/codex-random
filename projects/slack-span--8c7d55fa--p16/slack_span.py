"""Command-line calculation sheet for the ideal suspended cable."""
import argparse
import csv
from dataclasses import asdict, fields, replace
from decimal import Decimal
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from audit import audit
from catenary import Span, number, output, solve


def unique_fields(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"重复的 JSON 字段 {key}")
        obj[key] = value
    return obj


def read_case(path):
    content = sys.stdin.read() if path == '-' else Path(path).read_text(encoding='utf-8')
    obj = json.loads(content, parse_float=Decimal, object_pairs_hook=unique_fields)
    if not isinstance(obj, dict):
        raise ValueError("输入应为一个 JSON 对象")
    required = {f.name for f in fields(Span)}
    missing = required - obj.keys()
    unknown = obj.keys() - required - {'segments', 'length_uncertainty_m'}
    if missing or unknown:
        raise ValueError(f"缺少字段 {sorted(missing)}，未知字段 {sorted(unknown)}")
    for key, value in obj.items():
        if type(value) not in (int, Decimal):
            raise ValueError(f"{key} 应为有限 JSON 数字")
    return (Span(**{k:obj[k] for k in required}), obj.get('segments', 12),
            obj.get('length_uncertainty_m'))


def summary(curve, marks, supports):
    low, lx, ly = curve.lowest()
    sx, sag = curve.max_sag()
    slack = curve.length-curve.chord
    vertex_dx, vertex_dy = curve.at_parameter(0)
    return dict(
        input={k:output(v) for k,v in zip((f.name for f in fields(Span)), (
            curve.x_left, curve.y_left, curve.x_left+curve.width, curve.y_left+curve.rise,
            curve.length, curve.weight))},
        segments=len(marks)-1, chord_m=output(curve.chord), slack_m=output(slack),
        relative_slack=output(slack/curve.chord), a_m=output(curve.a),
        horizontal_tension_N=output(curve.weight*curve.a), total_weight_N=output(curve.weight*curve.length),
        arc_spacing_m=output(curve.length/(len(marks)-1)),
        extended_vertex=dict(x_m=output(curve.x_left+vertex_dx), y_m=output(curve.y_left+vertex_dy)),
        lowest_on_cable=dict(location=low, x_m=lx, y_m=ly),
        max_vertical_chord_gap=dict(x_m=sx, gap_m=sag),
        max_tension_N=max(s['tension_N'] for s in supports), supports=supports,
        near_taut=slack/curve.chord < 1e-6,
        audit=audit(curve,marks,supports))


def tension_interval(span, curve, uncertainty):
    radius = number(uncertainty)
    if radius < 0:
        raise ValueError("长度误差半宽必须为零或正数")
    lower_length = curve.length-radius
    upper_length = curve.length+radius
    long_curve = solve(replace(span, length_m=upper_length))
    touches = lower_length <= curve.chord
    upper_force = None
    if not touches:
        short_curve = solve(replace(span, length_m=lower_length))
        upper_force = output(short_curve.a*short_curve.weight)
    return dict(radius_m=output(radius), min_N=output(long_curve.a*long_curve.weight),
                max_N=upper_force, touches_chord=bool(touches))


def sheet(result):
    summary_line = (
        f"垂链量尺  |  水平张力 {result['horizontal_tension_N']:.8g} N，"
        f"最大张力 {result['max_tension_N']:.8g} N\n"
        f"相对弦线最大竖距 {result['max_vertical_chord_gap']['gap_m']:.8g} m，"
        f"每段弧长 {result['arc_spacing_m']:.8g} m\n")
    location = {'left':'左端','right':'右端','interior':'跨内'}[result['lowest_on_cable']['location']]
    lines = [summary_line+f"实链最低点位于{location}。支座对链施力，向右、向上为正。"]
    for name, r in zip(('左端', '右端'), result['supports']):
        lines.append(f"{name} Rx {r['rx_N']:+.8g} N，Ry {r['ry_N']:+.8g} N")
    if result['near_taut']:
        lines.append("接近绷直。余长很小，长度末位变化即可显著改变张力。")
    interval = result.get("horizontal_tension_interval")
    if interval:
        upper = ('无有限上界（误差范围触及弦长）' if interval['touches_chord']
                 else f"{interval['max_N']:.8g} N")
        lines.append(f"链长 ±{interval['radius_m']:.6g} m 对应水平张力 "
                     f"{interval['min_N']:.8g} N 至 {upper}")
    lines.append("积分与平衡核对 " + ('通过' if result['audit']['passed'] else '超出容差'))
    return '\n'.join(lines)


def write_table(path, rows):
    with path.open('w', encoding='utf-8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def export(outdir, curve, marks, supports, result):
    from plotting import plot
    if outdir.exists():
        raise ValueError("输出目录已存在，请指定新目录")
    outdir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=outdir.parent, prefix='.slack-span-') as tmp:
        stage = Path(tmp)/'sheet'
        stage.mkdir()
        write_table(stage/'marks.csv', [asdict(m) for m in marks])
        write_table(stage/'supports.csv', supports)
        (stage/'summary.json').write_text(json.dumps(result, ensure_ascii=False,
                                               allow_nan=False, indent=2)+'\n', encoding='utf-8')
        plot(curve, marks, stage/'profile.png')
        stage.rename(outdir)


def main():
    parser = argparse.ArgumentParser(description='从锚点、链长与线重计算均匀自重悬链线')
    parser.add_argument('input', help='工况 JSON 路径，或 - 从标准输入读取')
    parser.add_argument('--out', type=Path, help='把 CSV、图及核对记录写入一个新目录')
    args = parser.parse_args()
    try:
        span, segments, uncertainty = read_case(args.input)
        curve = solve(span)
        marks = list(curve.marks(segments))
        supports = curve.supports()
        result = summary(curve, marks, supports)
        result['input_decimal'] = {key: str(value) for key,value in vars(span).items()}
        if uncertainty is not None:
            result['horizontal_tension_interval'] = tension_interval(span, curve, uncertainty)
            result['input_decimal']['length_uncertainty_m'] = str(uncertainty)
        if not result['audit']['passed']:
            raise ValueError('数值核对超出容差，请检查坐标原点与有效数字。'+str(result['audit']))
        if args.out:
            export(args.out, curve, marks, supports, result)
        print(sheet(result))
        return 0
    except (OSError, ValueError, OverflowError, ImportError) as error:
        print(f"计算未完成：{error}", file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
