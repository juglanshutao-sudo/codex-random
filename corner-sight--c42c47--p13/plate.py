"""Self-contained SVG evidence plate with a true per-origin floor visibility field."""
from fractions import Fraction
from html import escape
from unicodedata import east_asian_width

from field import compare
from verdict import describe


def short_lines(value, columns):
    line = ''
    used = 0
    for ch in value:
        width = 2 if east_asian_width(ch) in ('F', 'W') else 1
        if used + width > columns:
            yield line
            line, used = '', 0
        line += ch
        used += width
    if line:
        yield line


def render(grid, query, result, policy, step):
    start, end = tuple(query['from']), tuple(query['to'])
    layers = compare(grid, start)['rows']
    n, m = len(grid[0]), len(grid)
    tile = max(29, min(58, 472 // n, 365 // m))
    gx, gy = 64, 164
    split = max(567, gx + tile * n + 48)
    width = split + 363
    rail = split + 30
    e = result['events'][step]
    first = result['outcomes'][policy]['first']
    coords = lambda ps: '   '.join(f'({p[0]}, {p[1]})' for p in ps) or '—'
    actual, expected, status, why = describe(result, policy)
    first_text = (f"t = {first['t']}   " + coords(first['cells'])) if first else '无'
    fields = [('设计预期 / 断言', f'{expected}  /  {status}'), ('判定原因', why), ('断言名称', query['id']), ('观察格 → 目标格', coords([start]) + '  →  ' + coords([end])),
              (f'事件 {step} / {len(result["events"]) - 1}', 't = ' + e['t'] + '     P = ' + coords([e['point']])),
              ('本刻进入', coords([e['entered']])), ('仅触顶点', coords(e['grazed'])),
              ('本刻挡墙', coords(e['blockers'][policy])),
              ('全段首挡', first_text)]
    line_sets = [(label, list(short_lines(value, 32))) for label, value in fields]
    rail_bottom = 194 + sum(49 + 22 * (len(lines) - 1) for _, lines in line_sets)
    legend_y = max(gy + m * tile + 42, rail_bottom + 2)
    height = legend_y + 68
    ink, dim, paper = '#172d31', '#435c5c', '#fcfaf3'
    mint, base, wall = '#b6dfc9', '#e6e4d9', '#294349'
    orange, sea = '#b3401e', '#08665a'
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
           '<title id="title">墙角那一格 · 视线见证</title>',
           f'<desc id="desc">{escape(query["id"])}，{policy}，{actual}，设计预期 {expected}，断言{status}，原因 {why}。事件 {step}，t={e["t"]}，本刻挡墙 {coords(e["blockers"][policy])}，全段首挡 {first_text}</desc>',
           '<defs><pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="#993d26"/><path d="M-2,2 l4,-4 M0,8 l8,-8 M6,10 l4,-4" stroke="#f9bc8c" stroke-width="2"/></pattern></defs>']

    def rect(x, y, w, h, fill, extra=''):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" {extra}/>')

    def line(x1, y1, x2, y2, color, sw=1, extra=''):
        out.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{color}" stroke-width="{sw}" {extra}/>')

    def text(x, y, content, size=15, color=ink, extra=''):
        out.append(f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" font-size="{size}" {extra}>{escape(content)}</text>')

    def circle(x, y, r, fill, stroke, sw):
        out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def center(p):
        return (gx + (p[0] + .5) * tile, gy + (p[1] + .5) * tile)

    rect(0, 0, width, height, paper)
    out.append('<g font-family="Noto Sans CJK SC, DejaVu Sans, sans-serif">')
    rect(0, 0, width, 7, sea)
    text(40, 50, 'CORNER SIGHT', 17, sea, 'font-weight="bold" letter-spacing="2.5"')
    text(38, 102, '墙角那一格', 42, ink, 'font-weight="bold"')
    text(width - 40, 58, '开方格  /  擦角通行' if policy == 'open' else '闭方格  /  擦角受阻',
         18, ink, 'text-anchor="end" font-weight="bold"')
    text(width - 40, 90, f'{n} × {m} 格    ·    地板中心视线', 15, dim, 'text-anchor="end"')
    line(40, 122, width - 40, 122, '#bdc9bf')
    for x in range(n):
        text(gx + (x + .5) * tile, gy - 10, str(x), 14, dim, 'text-anchor="middle"')
    for y, row in enumerate(grid):
        text(gx - 14, gy + (y + .5) * tile + 5, str(y), 14, dim, 'text-anchor="end"')
        for x, c in enumerate(row):
            p = x, y
            if first and list(p) in first['cells']:
                fill = 'url(#hatch)'
            elif c == '#':
                fill = wall
            else:
                visible = layers[y][x] == '+' or (policy == 'open' and layers[y][x] == '!')
                fill = mint if visible else base
            rect(gx + x * tile, gy + y * tile, tile, tile, fill, 'stroke="#fbfaf1" stroke-width="1"')
    x1, y1 = center(start)
    x2, y2 = center(end)
    t = float(Fraction(first['t'])) if first else 1.0
    hx, hy = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
    line(x1, y1, hx, hy, paper, 6)
    line(x1, y1, hx, hy, sea, 3)
    if first:
        line(hx, hy, x2, y2, orange, 3, 'stroke-dasharray="5 4"')
    ex, ey = [float(Fraction(p)) for p in e['point']]
    circle(gx + ex * tile, gy + ey * tile, 9, 'none', paper, 5)
    circle(gx + ex * tile, gy + ey * tile, 9, 'none', orange, 2)
    if start == end:
        circle(x1, y1, 7, sea, paper, 2)
        circle(x1, y1, 3, paper, paper, 1)
    else:
        circle(x1, y1, 7, sea, paper, 2)
        rect(x2 - 5, y2 - 5, 10, 10, paper, f'stroke="{ink}" stroke-width="2"')
    line(split, 146, split, rail_bottom - 6, '#bdc9bf')
    text(rail, 169, actual, 25,
         orange if first else sea, 'font-weight="bold"')
    top = 197
    for label, values in line_sets:
        text(rail, top, label, 13, dim)
        for i, value in enumerate(values):
            text(rail, top + 23 + i * 22, value, 16, ink)
        top += 49 + (len(values) - 1) * 22
    line(40, legend_y, width - 40, legend_y, '#bdc9bf')
    ly = legend_y + 28
    legend = [(mint, '可见地板'), (base, '遮挡地板'), (wall, '墙'), ('url(#hatch)', '首挡墙')]
    lx = 42
    for fill, label in legend:
        rect(lx, ly - 10, 14, 14, fill)
        text(lx + 21, ly + 3, label, 13)
        lx += 84 if len(label) > 1 else 56
    circle(lx + 7, ly - 3, 6, sea, paper, 1)
    text(lx + 21, ly + 3, '观察格', 13)
    rect(lx + 87, ly - 8, 10, 10, paper, f'stroke="{ink}" stroke-width="2"')
    text(lx + 106, ly + 3, '目标格', 13)
    circle(lx + 182, ly - 3, 7, 'none', orange, 2)
    text(lx + 197, ly + 3, '所选事件', 13)
    out.append('</g></svg>')
    return '\n'.join(out) + '\n'
