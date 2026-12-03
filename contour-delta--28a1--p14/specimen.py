"""Draw the input point polygons and reconstructed point polygons in shared coordinates."""
from fractions import Fraction
from html import escape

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
    pieces = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 624" width="1120" height="624" role="img" aria-labelledby="title desc">',
              f'<title id="title">{escape(specimen_name)} · 位移叠印样张</title>',
              '<desc id="desc">左侧叠印原坐标、目标与当前还原。右侧以相同比例绘制最少锚点解。坐标按点序直线连接。</desc>',
              f'<rect width="1120" height="624" fill="{PAPER}"/>',
              label(38, 38, '轮 廓 校 样   /   G V A R', 14, MUTED, 600),
              label(38, 94, short_name, 40, INK, 700, 'serif'),
              label(834, 40, f'逐点欧氏容差  {report["tolerance"]}', 15),
              label(834, 68, f'{len(curves)} 条轮廓   /   {sum(len(c["points"]) for c in curves)} 个点', 15),
              f'<path d="M38 113H1082" stroke="{INK}" stroke-width="2"/>']
    tolerance = Fraction(report['tolerance'])
    for side, offset in enumerate((38, 576)):
        included = complete if side else curves
        actual = TEAL if side else ORANGE
        pieces.append(label(offset, 152, '最少锚点还原' if side else '当前保留点还原', 22, INK, 600))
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
            if not side and c['first_failure'] is not None:
                i = c['first_failure']
                x, y = observed[i]
                tx, ty = targets[i]
                pieces.append(f'<path d="M{x:.2f},{y:.2f}L{tx:.2f},{ty:.2f}" stroke="{ORANGE}" stroke-dasharray="3 2"/>')
                pieces.append(label(round(x+6), round(y-6), f"{c['index']}.{i}", 13, ORANGE, 700))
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
    pieces.extend([f'<path d="M38 552H1082" stroke="#b7c0bb"/>'])
    for x, title, col, dash in [(38,'原坐标',OLD,'4 3'),(215,'目标',INK,''),(365,'当前还原',ORANGE,''),(560,'最少点解',TEAL,'')]:
        pieces.extend([f'<path d="M{x} 585h28" stroke="{col}" stroke-width="2.5" stroke-dasharray="{dash}"/>',label(x+38,591,title,16,MUTED)])
    pieces.extend([label(808, 591, '● 显式点     ○ 推断点', 16, MUTED), '</svg>'])
    return '\n'.join(pieces)+'\n'
