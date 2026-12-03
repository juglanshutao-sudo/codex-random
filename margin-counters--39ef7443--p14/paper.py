"""Original A4 workshop sheets. SVG uses system fonts; optional PDF embeds outlines."""
from collections import Counter
from html import escape
import shutil
import subprocess
import tempfile
from pathlib import Path

from board import RuleError, bits

INK = "#233833"
GREEN = "#265c4d"
MUTED = "#486259"
LINE = "#9aaba1"
PALE = "#e5ece2"
CREAM = "#faf8ef"
RUST = "#a34425"
SERIF = "'Noto Serif CJK SC','Songti SC',serif"
SANS = "'Noto Sans CJK SC','Microsoft YaHei',sans-serif"
MONO = "'DejaVu Sans Mono',monospace"


class Sheet:
    def __init__(self):
        self.parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 794 1123">',
                      '<title>棋盘上的乘法 · 可打印操作课卡</title>']
        self.rect(0, 0, 794, 1123, CREAM)

    def rect(self, x, y, w, h, fill, stroke="none", dash=""):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-dasharray="{dash or "none"}"/>')

    def line(self, x1, y1, x2, y2, color=LINE, width=1):
        self.parts.append(f'<path d="M{x1} {y1} L{x2} {y2}" fill="none" stroke="{color}" stroke-width="{width}"/>')

    def text(self, x, y, message, size=17, color=INK, family=SANS, anchor="start", weight=400):
        self.parts.append(f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{escape(str(message))}</text>')

    def base(self, title, subtitle, page, total):
        self.rect(0, 0, 794, 10, GREEN)
        self.text(54, 58, "POSITION ARITHMETIC   /   1617", 14, GREEN, MONO)
        self.text(740, 58, f"数学史活动课   ·   {page}/{total}", 15, GREEN, anchor="end")
        self.line(54, 76, 740, 76, GREEN)
        self.text(51, 142, title, 49, INK, SERIF, weight=700)
        self.text(55, 185, subtitle, 18)
        self.line(54, 1055, 740, 1055)
        self.text(54, 1084, "棋盘上的乘法   /   两人一组", 14, MUTED)
        self.text(740, 1084, "A4 · 单面 · 100% 原尺寸", 14, MUTED, anchor="end")

    def finish(self):
        return "\n".join(self.parts + ["</svg>", ""])


def board_sheet(board, total=2):
    sheet = Sheet()
    n = board.side
    sheet.base("把乘法摆上棋盘", f"{board.a} × {board.b}　 /　 从第 {len(board.steps)} 手的局面出发。按格内枚数放入编号筹。", 1, total)
    size = 576 / n
    x0, y0 = 79, 267
    counts = Counter(board.live.values())
    sheet.text(x0, y0-16, "棋格左上角为格值　·　圆标为本局放置枚数", 15, MUTED)
    for i in range(n):
        for j in range(n):
            x = x0 + (n-1-i)*size
            y = y0 + (n-1-j)*size
            rim = board.rim(i+j) == (i,j)
            sheet.rect(x, y, size, size, PALE if rim else ("#f3f1e8" if (i+j)%2 else "#fffdf6"), LINE)
            sheet.text(x+7, y+20, 1<<(i+j), 15, GREEN, MONO)
            if counts[i,j]:
                cx, cy = x+size/2, y+size/2+5
                r = min(18, size*.21)
                sheet.parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{CREAM}" stroke="{RUST}" stroke-width="2"/>')
                sheet.text(cx, cy+5, counts[i,j], 16, RUST, MONO, "middle", 700)
    endx, endy = x0 + 576, y0 + 576
    sheet.line(x0, y0, x0, endy, GREEN, 4)
    sheet.line(x0, endy, endx, endy, GREEN, 4)
    for index in range(n):
        cx = x0 + (n-1-index+.5)*size
        cy = y0 + (n-1-index+.5)*size
        mark_a, mark_b = index in bits(board.a), index in bits(board.b)
        if mark_a:
            sheet.rect(cx-24, endy+8, 48, 25, GREEN)
        if mark_b:
            sheet.rect(endx+8, cy-13, 48, 25, GREEN)
        sheet.text(cx, endy+27, 1<<index, 16, "white" if mark_a else MUTED, MONO, "middle")
        sheet.text(endx+32, cy+5, 1<<index, 16, "white" if mark_b else MUTED, MONO, "middle")
    sheet.text(79, 912, f"底边 A = {board.a}　　右边 B = {board.b}　　两边深色标记相交处是原棋起点。", 17)
    sheet.line(54, 940, 740, 940)
    if board.state() == "overflow":
        top = (n-1, n-1)
        weight = 1 << sum(top)
        count = counts[top]
        sheet.text(54, 974, "溢出", 23, RUST, SERIF, weight=700)
        sheet.text(135, 973, f"最高格有 {count} 枚，每枚值 {weight}。保留全部筹码。", 17)
        rest = board.value() - weight * count
        sheet.text(135, 1008, f"按枚计值：{count} × {weight} + 其余格 {rest} = {board.value()}。", 17)
    else:
        sheet.text(54, 974, "读边", 23, GREEN, SERIF, weight=700)
        sheet.text(135, 973, "从右下角向左读，再沿左边向上。规范收盘时每位至多一枚。", 17)
        sheet.text(135, 1008, "任何局面都按「每格枚数 × 格值」累加；同格多枚要逐枚计入。", 17)
    return sheet.finish()


def counter_sheet(board, total=2):
    sheet = Sheet()
    sheet.base("剪筹，交换棋谱", "按虚线裁下筹码。左边数字是横坐标 i，右边数字是纵坐标 j。", 2, total)
    sheet.text(54, 226, "坐标从右下角 (0,0) 起算，向左 i 增一，向上 j 增一。", 17)
    ids = sorted(board.live, key=lambda t: (sum(board.live[t]), t))
    w, h = min(85, 576 / board.side - 3), 55
    for k, t in enumerate(ids):
        x, y = 56+(k%8)*85, 254+(k//8)*h
        i, j = board.live[t]
        sheet.rect(x,y,w,h,"#fffdf5",LINE,"4 3")
        sheet.text(x+w/2,y+23,t,17,INK,MONO,"middle",700)
        sheet.text(x+w/2,y+44,f"({i},{j})",14,MUTED,MONO,"middle")
    bottom = 254 + max(1, (len(ids)+7)//8)*h
    if not ids:
        sheet.text(54, bottom-16, "本局为空盘，格值总和为 0。", 17, GREEN)
    y = bottom+43
    sheet.text(54, y, "每手只做一个动作", 23, GREEN, SERIF, weight=700)
    lines = [
        "斜移　将一枚筹沿同值斜线移动一格，保留原编号。",
        "进位　同格两枚换一枚，移到左邻或上邻。把一枚翻面，写 m 编号。",
        f"记谱　本局下一枚进位筹编号 m{len(board.parents)+1}，其后依次加一。记录两枚父筹。",
        "封盘　其余位归并后，最高格若有多枚，保留全部，每枚均计入总值。",
    ]
    for k, line in enumerate(lines):
        sheet.text(54, y+35+31*k, line, 16)
    ledger_y = y+180
    sheet.text(54, ledger_y, "交给搭档", 23, GREEN, SERIF, weight=700)
    sheet.text(188, ledger_y, "用另一种合法顺序接算，比较同值筹的原棋来源。", 16)
    sheet.text(54, ledger_y+38, "手数　　 原棋或父筹　　　　　　　目标 (i,j)　　　 结果编号　　　　　棋值总和", 15, MUTED)
    for line_y in range(ledger_y+48, 1034, 32):
        sheet.line(54, line_y, 740, line_y)
    return sheet.finish()


def provenance_pages(board):
    """Each live merged counter labels its original leaves, continued on long lines."""
    rows = []
    for ident, cell in sorted(board.live.items(), key=lambda item: (sum(item[1]), item[0])):
        if ident not in board.parents:
            continue
        leaves = board.children(ident)
        for offset in range(0, len(leaves), 6):
            rows.append((ident, 1 << sum(cell), leaves[offset:offset+6], offset == 0))
    return [rows[i:i+16] for i in range(0, len(rows), 16)]


def origin_sheet(board, rows, page, total):
    sheet = Sheet()
    sheet.base("查一枚筹的来历", f"{board.a} × {board.b}　 /　 第 {len(board.steps)} 手。到表中找到剪筹上的 m 编号。", page, total)
    sheet.text(54, 239, "原棋 o2.1 表示横边的 4 与纵边的 2 相交，初值 8。", 18)
    sheet.text(54, 275, "每行列出该活筹包含的原棋。尚未归并的 o 编号只含它自己。", 18)
    sheet.rect(54, 317, 686, 47, GREEN)
    for x,label in ((68,"活筹"),(171,"格值"),(274,"原棋编号")):
        sheet.text(x,347,label,17,"white")
    for r,(ident,value,leaves,first) in enumerate(rows):
        y = 364 + 34*r
        if first:
            sheet.line(54, y, 740, y)
        sheet.text(68,y+23,ident,15,GREEN,MONO,weight=700)
        sheet.text(171,y+23,value,15,INK,MONO)
        sheet.text(274,y+23,"  ".join(leaves),15,INK,MONO)
    sheet.line(54, 956, 740, 956)
    sheet.text(54, 999, "核对", 23, GREEN, SERIF, weight=700)
    sheet.text(135, 997, "原棋的初值之和应等于这一枚活筹的格值。", 17)
    return sheet.finish()


def export(board, directory, pdf):
    if board.side > 8:
        raise RuleError("A4 cut-out sheets support board sides 1..8")
    directory.mkdir(parents=True, exist_ok=True)
    ancestors = provenance_pages(board)
    total = 2 + len(ancestors)
    sheets = [("board", board_sheet(board, total)), ("counters", counter_sheet(board, total))]
    for i, rows in enumerate(ancestors, 1):
        sheets.append((f"origins-{i}", origin_sheet(board, rows, i+2, total)))
    pages = []
    for name, drawing in sheets:
        source = directory / (name+".svg")
        source.write_text(drawing, encoding="utf-8")
        pages.append(source)
    if pdf:
        if not all(shutil.which(p) for p in ("inkscape", "pdfunite")):
            raise RuleError("SVG sheets saved; PDF requires inkscape and pdfunite")
        with tempfile.TemporaryDirectory(dir=directory) as temp:
            converted = []
            for src in pages:
                dest = Path(temp) / (src.stem+".pdf")
                subprocess.run(["inkscape", str(src.resolve()), "--export-text-to-path", "-o", str(dest.resolve())], check=True)
                converted.append(dest)
            combined = Path(temp)/"packet.pdf"
            subprocess.run(["pdfunite", *map(str,converted), str(combined)], check=True)
            combined.replace(directory/"packet.pdf")
        print(directory/"packet.pdf")
    else:
        print(*pages, sep="\n")
