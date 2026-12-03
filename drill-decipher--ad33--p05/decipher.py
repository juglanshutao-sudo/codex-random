#!/usr/bin/env python3
"""Compare legacy Excellon coordinate interpretations against independent evidence."""
import argparse
import csv
from dataclasses import dataclass, field
from decimal import Decimal, getcontext, localcontext
from itertools import combinations, product
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

# Inputs have at most 18 digits on either side of the decimal point; 96 digits
# suffice for subtracting, squaring and adding their exact millimetre coordinates.
getcontext().prec = 96
D = Decimal
NUMBER = r'[+-]?(?:[0-9]{1,18}(?:\.[0-9]{0,18})?|\.[0-9]{1,18})'
AXES = re.compile(rf'(?:X({NUMBER}))?(?:Y({NUMBER}))?')
UNITS = {'METRIC': 'mm', 'INCH': 'inch', 'M71': 'mm', 'M72': 'inch'}


class InputError(ValueError):
    pass


def decimal_text(value):
    text = format(value, 'f')
    return (text.rstrip('0').rstrip('.') if '.' in text else text) if value else '0'


@dataclass
class Drill:
    holes: list = field(default_factory=list)
    tools: dict = field(default_factory=dict)
    declarations: list = field(default_factory=list)
    settings: dict = field(default_factory=dict)

    def declare(self, key, value, line, command):
        if key in self.settings and self.settings[key] != value:
            raise InputError(f'行 {line} 的 {key} 与前一声明冲突：{command}')
        self.settings[key] = value
        self.declarations.append(dict(line=line, key=key, value=value, command=command))


def read_drill(data):
    drill = Drill()
    active = None
    header = False
    for line, raw in enumerate(data.splitlines(), 1):
        raw = raw.strip().upper()
        def fail(reason):
            raise InputError(f'行 {line}：{reason} [{raw}]')

        def declare(key, value):
            drill.declare(key, value, line, raw)

        if raw.startswith(';FILE_FORMAT'):
            m = re.fullmatch(r';FILE_FORMAT\s*=\s*([1-9]):([0-9])', raw)
            if not m:
                fail('无法读取 FILE_FORMAT')
            declare('format', list(map(int, m.groups())))
            continue
        if raw.startswith(';FORMAT='):
            m = re.fullmatch(r';FORMAT=\{\s*(-|[1-9]):(-|[0-9])\s*/\s*(ABSOLUTE|INCREMENTAL)\s*/\s*(METRIC|MM|INCH)\s*/\s*([^}]+?)\s*\}', raw)
            if not m:
                fail('无法读取 FORMAT')
            i, f, mode, unit, zeros = m.groups()
            if mode != 'ABSOLUTE':
                fail('增量坐标超出范围')
            declare('unit', 'inch' if unit == 'INCH' else 'mm')
            if i != '-' and f != '-':
                declare('format', [int(i), int(f)])
            elif i != f:
                fail('不完整位数声明')
            if zeros == 'DECIMAL':
                declare('decimal', True)
            elif zeros in {'SUPPRESS LEADING ZEROS','SUPPRESS TRAILING ZEROS','KEEP ZEROS'}:
                declare('pad', {'SUPPRESS LEADING ZEROS':'left', 'SUPPRESS TRAILING ZEROS':'right', 'KEEP ZEROS':'none'}[zeros])
            else:
                fail('无法读取省零声明')
            continue
        cmd = raw.partition(';')[0].strip()
        if not cmd:
            continue
        if cmd == 'M48':
            header = True
            continue
        if cmd in {'%', 'M95'}:
            header = False
            continue
        if cmd == 'M30':
            break
        if cmd in {'G90', 'G05', 'G5', 'FMAT,2', 'ICI,OFF'}:
            continue
        if cmd.split(',')[0] in UNITS:
            parts = cmd.split(',')
            declare('unit', UNITS[parts[0]])
            for part in parts[1:]:
                if part in {'LZ','TZ'}:
                    declare('zero_tag', part)
                elif re.fullmatch(r'0{1,9}\.0{1,9}', part):
                    declare('format', [len(s) for s in part.split('.')])
                else:
                    fail('未支持的单位头参数')
            continue
        tool_def = re.fullmatch(rf'T([0-9]{{1,3}})C({NUMBER})', cmd)
        if tool_def:
            tool, size = int(tool_def[1]), D(tool_def[2])
            if tool == 0 or size <= 0 or (tool in drill.tools and drill.tools[tool] != size):
                fail('工具直径或编号无效、或定义冲突')
            drill.tools[tool] = size
            continue
        select = re.fullmatch(r'T([0-9]{1,3})', cmd)
        if select and not header:
            active = int(select[1])
            if active and active not in drill.tools:
                fail('未定义工具')
            continue
        axes = AXES.fullmatch(cmd)
        if axes and not header:
            if not active:
                fail('孔缺少有效工具')
            if not drill.holes and None in axes.groups():
                fail('首孔缺少起始轴位置')
            drill.holes.append((line, active, *axes.groups()))
            continue
        fail('超出绝对坐标圆孔子集或语法有误，停止核算')
    if not drill.holes:
        raise InputError('文件中无可核算圆孔')
    return drill


@dataclass(frozen=True)
class JsonDecimal:
    # Preserve the original token until the fixed-point field is validated.
    token: str


def exact(value, label):
    if isinstance(value, JsonDecimal):
        value = value.token
    if not re.fullmatch(NUMBER, str(value)):
        raise InputError(f'{label} 须为非负有限定点数，整数和小数各至多 18 位')
    result = D(str(value))
    if result < 0:
        raise InputError(f'{label} 须非负')
    return result


def check_settings(cfg, lines):
    if not isinstance(cfg, dict) or set(cfg) - {'units','formats','pads','header_zero_means','references'}:
        raise InputError('配置应为对象且只含文档支持的字段')
    units, formats, pads = (cfg.get(k) for k in ('units','formats','pads'))
    if not all(isinstance(s,list) and s for s in (units, formats, pads)):
        raise InputError('units、formats、pads 必须是非空数组')
    if any(u not in ('mm','inch') for u in units) or any(p not in ('left','right','none') for p in pads):
        raise InputError('单位或补零端未知')
    if any(not isinstance(f,list) or len(f)!=2 or not all(type(v) is int for v in f)
           or not (1<=f[0]<=9 and 0<=f[1]<=9) for f in formats):
        raise InputError('formats 内应为 [整数位 1..9, 小数位 0..9]')
    dialect = cfg.get('header_zero_means','retained')
    if dialect not in ('retained','omitted'):
        raise InputError('header_zero_means 应为 retained 或 omitted')
    refs = cfg.get('references', [])
    if not isinstance(refs,list):
        raise InputError('references 必须是数组')
    checked = []
    for i, r in enumerate(refs, 1):
        if not isinstance(r,dict) or r.get('kind') not in ('distance','span_x','span_y'):
            raise InputError(f'参照 {i} 的 kind 未知')
        if set(r) - {'kind','lines','mm','tolerance_mm','source'}:
            raise InputError(f'参照 {i} 含未知字段')
        if not isinstance(r.get('source'),str) or not r['source'].strip():
            raise InputError(f'参照 {i} 须填写独立来源 source')
        if r['kind'] == 'distance':
            pair = r.get('lines')
            if not (isinstance(pair,list) and len(pair)==2 and all(type(n) is int and n in lines for n in pair) and pair[0]!=pair[1]):
                raise InputError(f'参照 {i} 须指向两个不同的原文件孔行')
        elif 'lines' in r:
            raise InputError(f'跨度参照 {i} 适用于全部孔心，应省去 lines')
        checked.append({**r, 'mm':exact(r.get('mm'), 'mm'), 'tolerance_mm':exact(r.get('tolerance_mm'),'tolerance_mm')})
    specs = list(dict.fromkeys(product(units, map(tuple,formats), pads)))
    return specs, dialect, checked


def number(token, fmt, pad, decimal_mode):
    if '.' in token or decimal_mode:
        return D(token)
    digits = token.lstrip('+-')
    width = sum(fmt)
    if len(digits) > width or (pad == 'none' and len(digits) != width):
        raise InputError(f'{token} 与 {fmt[0]}.{fmt[1]} 格式、{pad} 补零不符')
    padded = digits.ljust(width, '0') if pad == 'right' else digits.zfill(width)
    return D(('-' if token.startswith('-') else '') + padded).scaleb(-fmt[1])


def decode(drill, spec, dialect):
    unit, fmt, pad = spec
    s = drill.settings
    if s.get('unit', unit) != unit:
        raise InputError('与单位声明不符')
    dec = s.get('decimal',False)
    implicit = not dec and any('.' not in t for _,_,x,y in drill.holes for t in (x,y) if t is not None)
    if implicit:
        if 'format' in s and tuple(s['format']) != fmt:
            raise InputError('与位数声明不符')
        if 'pad' in s and s['pad'] != pad:
            raise InputError('与省零声明不符')
        if 'zero_tag' in s:
            is_left = (s['zero_tag'] == 'TZ') == (dialect == 'retained')
            expected = 'left' if is_left else 'right'
            if pad != expected:
                raise InputError(f"{s['zero_tag']} 按 {dialect} 方言要求 {expected} 补零")
    scale = D('25.4') if unit=='inch' else D(1)
    x = y = None
    holes = []
    for line, tool, tx, ty in drill.holes:
        try:
            if tx is not None:
                x = number(tx, fmt, pad, dec)*scale
            if ty is not None:
                y = number(ty, fmt, pad, dec)*scale
        except InputError as e:
            raise InputError(f'行 {line}：{e}') from e
        holes.append((line, tool, x, y, drill.tools[tool]*scale))
    return tuple(holes)


def compare(holes, ref):
    target, tol = ref['mm'],ref['tolerance_mm']
    low, high = max(D(0),target-tol),target+tol
    if ref['kind']=='distance':
        data = {line:(x,y) for line,_,x,y,_ in holes}
        (ax,ay),(bx,by) = (data[n] for n in ref['lines'])
        squared = (ax-bx)**2 + (ay-by)**2
        passed = low**2 <= squared <= high**2
        actual = squared.sqrt()
    else:
        coords = [h[2 if ref['kind']=='span_x' else 3] for h in holes]
        actual = max(coords) - min(coords)
        passed = low <= actual <= high
    return {**ref,'mm':decimal_text(target), 'tolerance_mm':decimal_text(tol),
            'actual_mm':decimal_text(actual),'error_mm':decimal_text(abs(actual-target)), 'passed':passed}


def analyze(drill, cfg):
    specs, dialect, refs = check_settings(cfg, {h[0] for h in drill.holes})
    candidates, groups, by_geometry = [],{},{}
    for i, spec in enumerate(specs,1):
        unit, fmt, pad = spec
        item = dict(id=f'C{i:03}', unit=unit, format=list(fmt), pad=pad, group=None, passed=False, reasons=[])
        candidates.append(item)
        try:
            holes = decode(drill,spec,dialect)
        except InputError as e:
            item['reasons'].append(str(e))
            continue
        if holes not in by_geometry:
            gid = f'G{len(groups)+1:03}'
            by_geometry[holes] = gid
            checks = [compare(holes,r) for r in refs]
            groups[gid] = dict(holes=holes, checks=checks, candidates=[], passed=all(c['passed'] for c in checks))
        gid = by_geometry[holes]
        group = groups[gid]
        group['candidates'].append(item['id'])
        item.update(group=gid,passed=group['passed'])
        item['reasons'] = [f"参照 {n}：{c['actual_mm']} mm，偏差 {c['error_mm']} mm 超公差 {c['tolerance_mm']} mm"
                           for n,c in enumerate(group['checks'],1) if not c['passed']]
    survivors = [gid for gid,g in groups.items() if g['passed']]
    if not survivors:
        status='inconsistent'
    elif not refs:
        status='unverified'
    else:
        status='unique_geometry' if len(survivors)==1 else 'ambiguous'
    return dict(status=status, header_zero_means=dialect, declarations=drill.declarations, survivors=survivors,
                candidates=candidates, references=[{**r,'mm':decimal_text(r['mm']),'tolerance_mm':decimal_text(r['tolerance_mm'])} for r in refs], groups=groups)


def strictly_apart(smaller, larger, band_width):
    """Compare sqrt(larger) - sqrt(smaller) > band_width without rounded roots."""
    leftover = larger - smaller - band_width**2
    return leftover > 0 and leftover**2 > 4 * smaller * band_width**2


def probe_score(ordered, tolerance):
    # Closed intervals about sorted distances overlap when their extreme
    # centres differ by at most twice the symmetric instrument uncertainty.
    left = 0
    worst = separated = 0
    for right, (squared, _) in enumerate(ordered):
        while strictly_apart(ordered[left][0], squared, 2*tolerance):
            left += 1
        separated += left
        worst = max(worst, right-left+1)
    spread = ordered[-1][0].sqrt() - ordered[0][0].sqrt()
    return (-worst, separated, spread)


def plan_probe(result, drill_lines, tolerance, subset):
    """Choose a same-file pair by the worst remaining geometry count."""
    if subset is None:
        lines = sorted(drill_lines)
    else:
        lines = sorted(set(subset))
        if len(lines)<2 or not set(lines).issubset(drill_lines):
            raise InputError('--probe-lines 须含至少两个不同的有效钻孔原行号')
    survivors = result['survivors']
    pairs = len(lines)*(len(lines)-1)//2
    n = len(survivors)
    plan = dict(tolerance_mm=decimal_text(tolerance), geometry_count=n, line_count=len(lines),
                line_scope='all' if subset is None else lines, possible_pairs=pairs, examined_pairs=0)
    if n<2:
        plan.update(status='no_geometry' if n==0 else 'single_geometry')
        return plan
    if pairs==0:
        plan.update(status='insufficient_holes')
        return plan
    if n*pairs>200000:
        plan.update(status='scope_required', prediction_limit=200000)
        return plan

    selected = set(lines)
    coords = {gid:{line:(x,y) for line,_,x,y,_ in result['groups'][gid]['holes'] if line in selected}
              for gid in survivors}
    top = None
    with localcontext() as ctx:
        # Input bounds allow up to ~80 significant digits for a squared
        # distance in mm. The radical-free interval check squares it again.
        ctx.prec = 192
        for a,b in combinations(lines,2):
            ordered = []
            for gid in survivors:
                (ax,ay),(bx,by) = coords[gid][a],coords[gid][b]
                ordered.append(((bx-ax)**2+(by-ay)**2,gid))
            ordered.sort()
            score = probe_score(ordered,tolerance)
            if top is None or score>top:
                top, best_lines, best_values = score, [a,b], ordered
        worst = -top[0]
        annotation = dict(worst_remaining=worst, separated_geometry_pairs=top[1],
                          total_geometry_pairs=n*(n-1)//2)
        plan.update(examined_pairs=pairs, **annotation)
        if top[2]==0:
            plan.update(status='identical_distances')
            return plan
        if top[1]==0:
            state='overlapping_intervals'
        elif worst==1:
            state='fully_separating'
        else:
            state='partially_separating'
        predictions = []
        for squared,gid in best_values:
            distance = squared.sqrt()
            predictions.append(dict(geometry=gid, squared_mm2=decimal_text(squared),
                                    distance_mm=decimal_text(distance),
                                    low_mm=decimal_text(max(D(0),distance-tolerance)),
                                    high_mm=decimal_text(distance+tolerance)))
        plan.update(status=state, lines=best_lines, predictions=predictions)
    return plan


def write_csv(path, columns, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(columns)
        writer.writerows(rows)


def draw(path, gid, holes, refs):
    """Equal-scale XY drawing; labels use source lines, even with modal axes."""
    ns = 'http://www.w3.org/2000/svg'
    ET.register_namespace('',ns)
    svg = ET.Element(f'{{{ns}}}svg', viewBox='0 0 800 550', role='img')
    def put(tag, **attrs):
        return ET.SubElement(svg, f'{{{ns}}}{tag}', {k:str(v) for k,v in attrs.items()})
    def label(x,y,value,size,color='#17384a'):
        put('text', x=x,y=y,fill=color,**{'font-family':'sans-serif','font-size':size}).text=value
    put('title').text=f'{gid} 钻孔中心与定位参照'
    put('rect', x=0,y=0,width=800,height=550,fill='#faf8f2')
    label(35,37,f'{gid}  /  孔心坐标',24)
    label(35,61,'等比例毫米图 · 橙色标记为距离参照孔 · L 为原文件行号',14)
    xmin = min(x-d/2 for _,_,x,_,d in holes)
    xmax = max(x+d/2 for _,_,x,_,d in holes)
    ymin = min(y-d/2 for _,_,_,y,d in holes)
    ymax = max(y+d/2 for _,_,_,y,d in holes)
    scale = min(D(640)/(xmax-xmin),D(345)/(ymax-ymin))
    def project(x,y):
        return float(400+(x-(xmin+xmax)/2)*scale),float(282-(y-(ymin+ymax)/2)*scale)
    put('rect', x=35,y=82,width=730,height=400,fill='white',stroke='#b5c4c5')
    points = {n:project(x,y) for n,_,x,y,_ in holes}
    anchors = set()
    for r in refs:
        if r['kind']=='distance':
            a,b = r['lines']
            anchors.update([a,b])
            (ax,ay),(bx,by) = points[a],points[b]
            put('line', x1=ax,y1=ay,x2=bx,y2=by,stroke='#a94914',**{'stroke-dasharray':'5 4'})
    for n,tool,x,y,d in holes:
        px,py = points[n]
        color = '#a94914' if n in anchors else '#126a70'
        circle = put('circle',cx=px,cy=py,r=float(d/2*scale),stroke=color,fill=color,**{'fill-opacity':'0.16'})
        ET.SubElement(circle,f'{{{ns}}}title').text=f'L{n} T{tool} ({decimal_text(x)}, {decimal_text(y)}) mm'
        put('circle',cx=px,cy=py,r=2,fill=color)
        if n in anchors or len(holes)<=24:
            label(px+6,py-6,f'L{n}',13,color)
    label(35,514,f'{len(holes)} 个孔   /   X →   Y ↑   /   孔径按同一比例绘制',15)
    path.write_bytes(ET.tostring(svg,encoding='utf-8',xml_declaration=True))


def export_report(result, out):
    rows = ((c['id'],c['unit'],'.'.join(map(str,c['format'])),c['pad'],c['group'] or '',
             c['passed'],' | '.join(c['reasons'])) for c in result['candidates'])
    write_csv(out/'candidates.csv',['id','unit','format','pad','geometry','compatible','exclusion'],rows)
    for gid,g in result['groups'].items():
        holes = g.pop('holes')
        table = f'{gid}-holes.csv'
        drawing = f'{gid}.svg'
        write_csv(out/table,['source_line','tool','x_mm','y_mm','diameter_mm'],
                  ((n,f'T{t:02}',decimal_text(x),decimal_text(y),decimal_text(d)) for n,t,x,y,d in holes))
        draw(out/drawing,gid,holes,result['references'])
        g.update(hole_count=len(holes),coords=table,svg=drawing)
    (out/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def run(argv=None):
    p=argparse.ArgumentParser(description='用独立尺寸参照比较旧 Excellon 钻孔释义')
    p.add_argument('drill',type=Path,help='Excellon 文件')
    p.add_argument('config',type=Path,help='候选与物理参照 JSON')
    p.add_argument('--out',type=Path,required=True,help='新的结果目录')
    p.add_argument('--probe-tolerance-mm', metavar='MM', help='预测下一次孔心距测量，输入检具双侧公差（毫米）')
    p.add_argument('--probe-lines', nargs='+', type=int, metavar='N', help='只比较这些可测原文件孔行')
    a=p.parse_args(argv)
    if a.probe_lines and a.probe_tolerance_mm is None:
        p.error('--probe-lines 需同时给出 --probe-tolerance-mm')
    if a.out.exists() or a.out.is_symlink():
        p.exit(2,f'输出目录已存在：{a.out}\n')
    try:
        a.out.parent.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(dir=a.out.parent) as tmp:
            stage=Path(tmp)/'result'
            stage.mkdir()
            try:
                drill=read_drill(a.drill.read_text(encoding='utf-8-sig'))
                cfg=json.loads(a.config.read_text(encoding='utf-8-sig'),parse_float=JsonDecimal)
                result=analyze(drill,cfg)
                if a.probe_tolerance_mm is not None:
                    tolerance=exact(a.probe_tolerance_mm,'--probe-tolerance-mm')
                    result['next_measurement']=plan_probe(result,{h[0] for h in drill.holes},
                                                          tolerance,a.probe_lines)
            except (InputError, UnicodeError, json.JSONDecodeError) as e:
                error={'status':'input_error','message':str(e)}
                (stage/'report.json').write_text(json.dumps(error,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                stage.rename(a.out)
                print(error['message'],file=sys.stderr)
                return 2
            export_report(result,stage)
            stage.rename(a.out)
    except OSError as e:
        print(e,file=sys.stderr)
        return 2
    print(f"{result['status']} | {len(result['survivors'])} 组相容几何 | {a.out/'report.json'}")
    if 'next_measurement' in result:
        plan=result['next_measurement']
        print(f"next_measurement: {plan['status']} | 已比较 {plan['examined_pairs']} 对孔")
        messages={
            'fully_separating': '在给定公差内，一次孔心距测量可区分所有相容几何。',
            'partially_separating': '可区分部分几何，测得数值后重新核算。',
            'overlapping_intervals': '各候选测量区间存在共同读数，单次测量不能保证消歧。',
            'identical_distances': '所选孔对在各组中的中心距全相同。可核对绝对基准位置、直径或文件声明。',
            'insufficient_holes': '钻带中不足两个圆孔，无法比较孔心距。',
            'scope_required': '候选孔对超过枚举范围。请用 --probe-lines 指定可实际定位的孔行。',
            'single_geometry': '仅余一组孔几何，无组间距离可比较。',
            'no_geometry': '所有几何都已排除，请先核对参照、单位和许可格式。'
        }
        print(messages[plan['status']])
        if 'lines' in plan:
            a_line,b_line=plan['lines']
            print(f"比较 L{a_line} / L{b_line} 孔心距，最坏保留 {plan['worst_remaining']} 组")
            for item in plan['predictions']:
                print(f"  {item['geometry']}  {D(item['distance_mm']):.8g} mm"
                      f"  预计读数范围约 [{D(item['low_mm']):.8g}, {D(item['high_mm']):.8g}] mm")
    return 0


if __name__=='__main__':
    sys.exit(run())
