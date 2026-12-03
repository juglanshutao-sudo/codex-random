"""Draw the input point polygons and reconstructed point polygons in shared coordinates."""
from fractions import Fraction
from html import escape
from math import sqrt
from unicodedata import east_asian_width

PAPER, INK, MUTED = '#f6f3eb', '#172a34', '#52646a'
TEAL, ORANGE, OLD = '#007970', '#c4481d', '#859295'


def moved(row, delta):
    return tuple(float(Fraction(v) + x) for x, v in zip(row['coord'], delta))


def label(x, y, string, size=16, color=INK, weight=400, family='sans-serif'):
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}">{escape(str(string))}</text>')


def draw_path(points, color, width, fill='none', dash=''):
    coords = ' '.join(f'{x:.2f},{y:.2f}' for x, y in points)
    return (f'<polygon points="{coords}" fill="{fill}" stroke="{color}" stroke-width="{width}" '
            f'stroke-linejoin="round" stroke-dasharray="{dash}"/>')


def compact(text, limit=15):
    return text if len(text) <= limit else text[:limit-1] + '…'


def units(value):
    v = Fraction(value)
    return str(v.numerator) if v.denominator == 1 else f'{float(v):.5g}'


def position(row, delta):
    return '(' + ', '.join(units(Fraction(v) + x) for x, v in zip(row['coord'], delta)) + ')'


def point_names(points):
    return '、'.join(f'p{i}' for i in points) or '无'


def wrap_line(text, max_width=60):
    lines, line, width = [], '', 0
    for char in text:
        advance = 2 if east_asian_width(char) in ('F', 'W') else 1
        if line and width+advance > max_width:
            lines.append(line)
            line, width = '', 0
        line += char
        width += advance
    return lines + [line]


def failure_detail(c):
    index = c['first_failure']
    p = c['points'][index]
    dx, dy = (Fraction(a) - b for a, b in zip(p['delta'], p['target']))
    err = sqrt(Fraction(p['error_squared']))
    return [(f"{compact(c['name'])}（轮廓 {c['index']}） · 首个超差点 p{index}", INK, 600),
            (f"当前位置 {position(p,p['delta'])}    目标位置 {position(p,p['target'])}", INK, 400),
            (f"误差 {err:.6g} 字体单位   ·   X {units(dx)}，Y {units(dy)}", ORANGE, 600)]


def optimal_detail(c):
    opt = c['optimal']
    return [(f"{compact(c['name'])} · {opt['solutions']} 组最优解", INK, 600),
            (f"本图保留 {point_names(opt['anchors'])}    各组必留 {point_names(opt['mandatory'])}", TEAL, 400)]


def failure_marks(index, actual, target, x0):
    x,y = actual
    tx,ty = target
    # Keep leader text in the panel; separate coincident screen rows on tiny errors.
    to_right = max(x,tx) < x0+375
    lx = min(max(x,tx)+34, x0+408) if to_right else max(min(x,tx)-114, x0+6)
    near = lx if to_right else lx+76
    if abs(y-ty) < 30:
        high = min(430,max(210,(y+ty)/2))
        cy, gy = (high+15, high-15) if y >= ty else (high-15,high+15)
    else:
        cy, gy = y,ty
    mark = [f'<path d="M{x:.2f} {y:.2f} L{tx:.2f} {ty:.2f}" stroke="{ORANGE}" stroke-dasharray="3 3"/>']
    for px,py,baseline,col,name in ((tx,ty,gy,INK,'目标'),(x,y,cy,ORANGE,'当前')):
        mark.extend([f'<path d="M{px:.2f} {py:.2f} L{near:.2f} {baseline:.2f}" stroke="{col}"/>',
                     f'<rect x="{lx:.2f}" y="{baseline-10:.2f}" width="76" height="20" rx="3" fill="{PAPER}"/>',
                     label(round(lx+4),round(baseline+5),f'{name} p{index}',13,col,700)])
    mark.extend([f'<path d="M{tx} {ty-4.5}l4.5 4.5 -4.5 4.5 -4.5 -4.5Z" fill="{INK}"/>',
                 f'<circle cx="{x}" cy="{y}" r="4" fill="{PAPER}" stroke="{ORANGE}" stroke-width="2.5"/>'])
    return mark


def render(report):
    curves = report['contours']
    complete = [c for c in curves if c['optimal'] is not None]
    all_points = []
    for c in curves:
        for i, row in enumerate(c['points']):
            all_points.extend((row['coord'], moved(row, row['delta'])))
            if c['optimal'] is not None:
                all_points.extend((moved(row, row['target']), moved(row, c['optimal']['deltas'][i])))
    xs, ys = zip(*all_points)
    xmin, xmax, ymin, ymax = min(xs), max(xs), min(ys), max(ys)
    scale = min(428 / max(1, xmax-xmin), 270 / max(1, ymax-ymin))
    def project(p, offset):
        return (offset + 256 + (p[0] - (xmax+xmin)/2)*scale,
                330 - (p[1] - (ymax+ymin)/2)*scale)

    specimen_name = report['title']
    short_name = specimen_name if len(specimen_name) <= 32 else specimen_name[:31] + '…'
    first = next((c for c in complete if c['first_failure'] is not None), None)
    left_notes = failure_detail(first) if first is not None else [
        ('有目标的轮廓均达标。' if complete else '提供完整目标后可检查误差。', MUTED, 400)]
    right_notes = [line for c in complete for line in optimal_detail(c)]
    notes = [[(line,col,weight) for message,col,weight in column for line in wrap_line(message)]
             for column in (left_notes,right_notes)]
    footer = 580 + 24*max(map(len, notes))
    height = footer + 72
    pieces = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 {height}" width="1120" height="{height}" role="img" aria-labelledby="title desc">',
              f'<title id="title">{escape(specimen_name)} · 位移叠印样张</title>',
              '<desc id="desc">左侧叠印原坐标、目标与当前还原。右侧以相同比例绘制最少锚点解。坐标按点序直线连接。</desc>',
              f'<rect width="1120" height="{height}" fill="{PAPER}"/>',
              label(38, 38, '轮 廓 校 样   /   G V A R', 14, MUTED, 600),
              label(38, 94, compact(short_name, 18), 40, INK, 700, 'serif'),
              label(834, 40, f'容差  {report["tolerance"]} 字体单位', 15),
              label(834, 68, f'{len(curves)} 条轮廓   /   {sum(len(c["points"]) for c in curves)} 个点', 15),
              f'<path d="M38 113H1082" stroke="{INK}" stroke-width="2"/>']
    tolerance = Fraction(report['tolerance'])
    for side, offset in enumerate((38, 576)):
        included = complete if side else curves
        actual = TEAL if side else ORANGE
        pieces.append(label(offset, 152, '一组最少锚点解' if side else '当前保留点还原', 22, INK, 600))
        pieces.append(f'<rect x="{offset}" y="172" width="506" height="316" rx="2" fill="#fbfaf5" stroke="#c6ceca"/>')
        for y in (222, 276, 330, 384, 438):
            pieces.append(f'<path d="M{offset+1} {y}h504" stroke="#e1e4dd" stroke-dasharray="3 6"/>')
        for c in included:
            pts = c['points']
            original = [project(p['coord'], offset) for p in pts]
            deltas = c['optimal']['deltas'] if side else [p['delta'] for p in pts]
            observed = [project(moved(p, d), offset) for p, d in zip(pts, deltas)]
            pieces.append(draw_path(original, OLD, 1.2, dash='4 4'))
            if c['optimal'] is not None:
                targets = [project(moved(p, p['target']), offset) for p in pts]
                pieces.append(draw_path(targets, INK, 5))
            pieces.append(draw_path(observed, actual, 2.1))
            kept = c['optimal']['anchors'] if side else c['retained']
            for i, (x, y) in enumerate(observed):
                r = 4.2 if i in kept else 2.1
                fill = actual if i in kept else PAPER
                pieces.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{fill}" stroke="{actual}" stroke-width="1.4"/>')
            if side:
                for i in c['optimal']['mandatory']:
                    x, y = observed[i]
                    pieces.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="7.2" fill="none" stroke="{TEAL}" stroke-width="1.5"/>')
        if not side and first is not None:
            index = first['first_failure']
            row = first['points'][index]
            pieces.extend(failure_marks(index, project(moved(row,row['delta']),offset),
                                        project(moved(row,row['target']),offset),offset))
        if not included:
            pieces.append(label(offset+150, 326, '需要完整目标位移', 22, MUTED))
        if side and included:
            count = sum(len(c['optimal']['anchors']) for c in included)
            possible = sum(len(c['points']) for c in included)
            detail = f'{count} / {possible} 点保留  ·  可省 {possible-count} 点'
        elif not side:
            failed = sum(Fraction(p['error_squared']) > tolerance**2 for c in complete for p in c['points'])
            detail = f'{sum(len(c["retained"]) for c in curves)} 点显式  ·  已知目标中 {failed} 点超差'
        else:
            detail = '无法核算误差'
        pieces.append(label(offset, 526, detail, 19, actual, 600))
    for x, column in zip((38,576), notes):
        for i,(value,color,weight) in enumerate(column):
            pieces.append(label(x, 568 + 24*i, value, 15, color, weight))
    pieces.append(f'<path d="M38 {footer}H1082" stroke="#b7c0bb"/>')
    for x, title, col, dash in [(38,'原坐标',OLD,'4 3'),(195,'目标',INK,''),(330,'当前还原',ORANGE,''),(495,'最少点解',TEAL,'')]:
        pieces.extend([f'<path d="M{x} {footer+33}h28" stroke="{col}" stroke-width="2.5" stroke-dasharray="{dash}"/>',label(x+38,footer+39,title,16,MUTED)])
    pieces.extend([label(680, footer+39, '● 显式点     ○ 推断点     ◎ 各组必留', 15, MUTED), '</svg>'])
    return '\n'.join(pieces)+'\n'
