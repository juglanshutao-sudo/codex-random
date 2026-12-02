"""Standalone A4 SVG sheets. Coordinates are 3 units per millimeter."""
from html import escape

from hints import opening

INK = '#163b35'
RED = '#9c3c2a'
GRAY = '#4d605b'
PALE = '#d8e6df'
SANS = 'Noto Sans CJK SC,Microsoft YaHei,sans-serif'
SERIF = 'Noto Serif CJK SC,Songti SC,serif'
MONO = 'DejaVu Sans Mono,monospace'
LABEL = dict(north='北', east='东', south='南', west='西')
NAMES = {3: '街角', 4: '里巷', 5: '街区'}


class Sheet:
    def __init__(self, title):
        self.parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" '
                      f'viewBox="0 0 630 891" role="img"><title>{escape(title)}</title>',
                      '<rect width="630" height="891" fill="white"/>']

    def rect(self, x, y, w, h, color):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>')

    def line(self, x1, y1, x2, y2, color=INK, width=1):
        self.parts.append(f'<path d="M{x1} {y1} L{x2} {y2}" fill="none" stroke="{color}" stroke-width="{width}"/>')

    def text(self, x, y, value, size=13, color=INK, face=SANS, align='start', bold=False):
        weight = 'bold' if bold else 'normal'
        self.parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="{face}" '
                          f'font-weight="{weight}" text-anchor="{align}" font-size="{size}">{escape(str(value))}</text>')

    def finish(self):
        return '\n'.join(self.parts + ['</svg>']) + '\n'


def diagram(s, x, y, side, n, grid=None, compared=None):
    d = side / n
    if grid is not None:
        for i, row in enumerate(grid):
            for j, val in enumerate(row):
                if compared is not None and val != compared[i][j]:
                    s.rect(x + j*d, y + i*d, d, d, PALE)
                s.text(x+(j+.5)*d, y+(i+.5)*d+d*.19, val, min(34, d*.57),
                       INK, MONO, 'middle')
    for i in range(n+1):
        stroke = 2 if i in (0,n) else .85
        s.line(x+d*i, y, x+d*i, y+side, INK, stroke)
        s.line(x, y+d*i, x+side, y+d*i, INK, stroke)


def boundary(s, side, cx, cy, num):
    s.text(cx, cy+7, num, 23, RED, MONO, 'middle', True)
    # A short perpendicular tick links each clue to its row/column.
    offsets = dict(north=(0, 16, 0, 20), south=(0, -16, 0, -20),
                   east=(-15, 0, -19, 0), west=(15, 0, 19, 0))
    a, b, c, d = offsets[side]
    s.line(cx+a, cy+b, cx+c, cy+d, RED, 1.5)


def render(puzzle, proof=None):
    n, seed, clues = puzzle['size'], puzzle['seed'], puzzle['clues']
    answer = proof is not None
    edition = '解答' if answer else '题纸'
    s = Sheet(f'楼影手册 · {NAMES[n]} · {edition} · {seed}')
    s.line(42, 44, 588, 44, INK, 2)
    s.text(42, 69, '楼 影 手 册', 15, INK, SERIF, bold=True)
    s.text(588, 68, f'SKYLINE FOLIO   /   {n} × {n}', 12, GRAY, MONO, 'end')
    s.text(40, 133, NAMES[n], 54, INK, SERIF, bold=True)
    s.text(164, 129, edition, 19, RED, SERIF)
    s.text(588, 125, f'{n}  /  {seed}', 18, INK, MONO, 'end')
    s.text(588, 145, '阶数  /  题号', 11, GRAY, align='end')
    if answer:
        s.text(42, 179, f'逐行核对你的楼高。盘外的数字沿该方向读取，始终位于相应的行或列正中。', 13)
        s.text(42, 201, '下方给出唯一解的计数，以及删去一条线索后出现的另一种排法。', 13)
    else:
        s.text(42, 179, f'每格填一栋楼的高度。每行、每列都恰好使用一次 1 到 {n}。', 14)
        s.text(42, 200, '站在边数的位置朝盘内看，数得见的楼。前方较高的楼会挡住后方矮楼。', 13)
        s.text(42, 221, '盘外留白表示该方向没有给线索。', 12, GRAY)
    x, y, width = 165, 294, 300
    diagram(s, x, y, width, n, proof['solution'] if answer else None)
    s.text(315, 242, '北  ·  向下看', 12, GRAY, align='middle')
    s.text(315, 653, '南  ·  向上看', 12, GRAY, align='middle')
    s.text(86, 445, '西', 13, GRAY, align='middle')
    s.text(86, 465, '向右看', 12, GRAY, align='middle')
    s.text(544, 445, '东', 13, GRAY, align='middle')
    s.text(544, 465, '向左看', 12, GRAY, align='middle')
    for i in range(n):
        pos = (i + .5) * width/n
        coords = dict(north=(x + pos, y-29), south=(x + pos, y+width+29),
                      west=(x-28, y+pos), east=(x+width+28, y+pos))
        for side, (cx,cy) in coords.items():
            if clues[side][i]:
                boundary(s, side, cx, cy, clues[side][i])
    s.line(42, 681, 588, 681)
    if answer:
        witness = proof['essential'][0]
        coord = f'{LABEL[witness["side"]]}侧第 {witness["index"] + 1} 个位置'
        s.text(42, 711, '为什么答案只有一个？', 18, INK, SERIF, bold=True)
        counts = ' → '.join(map(str, proof['surviving_prefixes']))
        s.text(42, 738, f'逐行枚举后存活的局部盘面数：{counts}', 12)
        s.text(42, 760, '最后一层只剩上图。撤去下列线索，则右图也合法。', 12)
        s.text(42, 792, coord, 15, RED, bold=True)
        s.text(42, 813, '北、南从左计；西、东从上计。浅色格为改动处。', 11, GRAY)
        diagram(s, 490, 710, 95, n, witness['alternative'], proof['solution'])
    else:
        hint = opening(clues)
        s.text(42, 712, '起手提示', 18, INK, SERIF, bold=True)
        if hint:
            s.text(42, 741, hint.location, 14, RED, bold=True)
            s.text(42, 769, hint.reason, 12)
            s.text(42, 797, hint.conclusion, 13)
        else:
            s.text(42, 750, '四边空白，可以从任何行开始。', 13)
        s.text(398, 705, '遮挡示例', 13, GRAY, bold=True)
        for j, h in enumerate((2,1,3)):
            bx = 398 + 52*j
            s.rect(bx, 791-h*24, 36, h*24, GRAY if j == 1 else INK)
            for k in range(1,h):
                s.line(bx+4, 791-k*24, bx+32, 791-k*24, 'white', .8)
            s.text(bx+18, 811, h, 13, GRAY, MONO, 'middle')
        s.line(387, 792, 553, 792, INK, 1.5)
        s.text(398, 830, "从左见 2 栋，从右见 1 栋。", 11, GRAY)
    s.line(42, 839, 588, 839)
    s.text(42, 859, '楼影手册  /  天际线逻辑题', 11, GRAY)
    s.text(588, 859, f'{edition}   ·   A4', 11, GRAY, align='end')
    return s.finish()
