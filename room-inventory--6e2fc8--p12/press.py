"""Two-column A4 print plates. All manuscript text is XML-escaped."""
import os
import shutil
import subprocess
import unicodedata
from pathlib import Path
from xml.sax.saxutils import escape

from loom import ManuscriptError, phase_title, visible


SERIF = "Noto Serif CJK SC, Source Han Serif SC, SimSun, serif"
SANS = "Noto Sans CJK SC, sans-serif"
MONO = "DejaVu Sans Mono, monospace"
INKS = ("#652c1f", "#284c5e")
PAPER = ("#f8eee0", "#e5eae6")


def text(x, y, content, size=17, font=SERIF, ink="#1d211d", weight="normal"):
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" '
            f'font-weight="{weight}" fill="{ink}" xml:space="preserve">{escape(content)}</text>')


def units(ch):
    if unicodedata.category(ch) in {"Mn", "Me", "Cf"}:
        return 0
    return 1.0 if unicodedata.east_asian_width(ch) in "WF" else 0.82


# Simplified Chinese horizontal composition. Pair dashes and ellipses when even.
NO_START = frozenset("，。、；：！？）》】〕〉」』’”）％‰℃°,.!?:;%)]}")
NO_END = frozenset("（《【〔〈「『‘“([{")
PAIRED = frozenset("…—")


def wrap(value, limit):
    """Keep punctuation attached when possible, preserve all input characters."""
    groups = []
    pair_count = 0
    previous = ""
    for char in value:
        join_pair = char in PAIRED and char == previous and pair_count % 2 == 1
        if groups and (char in NO_START or previous in NO_END or units(char) == 0 or join_pair):
            groups[-1].append(char)
        else:
            groups.append([char])
        pair_count = pair_count + 1 if char == previous else 1
        previous = char

    lines, current, used = [], [], 0
    for group in groups:
        width = sum(units(c) for c in group)
        if current and used + width > limit:
            lines.append("".join(current))
            current, used = [], 0
        # A full line of closing marks has no legal break. Prioritize retaining
        # every mark within the sheet; normal groups stay intact.
        for char in group:
            advance = units(char)
            if current and used + advance > limit:
                lines.append("".join(current))
                current, used = [], 0
            current.append(char)
            used += advance
    lines.append("".join(current))
    return lines


def key_engraving(ink, right):
    # A physical object on the first sheet and its carbon impression on the second.
    contour = ('M 28,2 C 13,1 4,8 4,17 C 3,24 8,28 14,29 L 17,45 '
               'L 13,46 L 10,43 L 5,44 L 6,52 L 15,51 L 16,57 L 29,55 '
               'L 24,29 C 33,26 38,21 37,14 C 36,7 32,3 28,2 Z')
    cords = ('M 17,14 C -8,21 -12,2 -21,-2 C -42,-14 -40,13 -60,10 '
             'C -86,7 -83,-16 -102,-10 M -101,-10 l -10,5 M -100,-10 l -10,1')
    return (f'<g transform="translate(490 133) rotate({36 if right else -32})" '
            f'stroke="{ink}" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="{contour}" fill="{ink if not right else "none"}" stroke-width="1.7"/>'
            f'<path d="M15 15 Q20 6 27 11 Q34 18 22 21 Q14 22 15 15Z" '
            f'fill="{PAPER[int(right)]}" stroke="{ink}" stroke-width="1.3"/>'
            f'<path d="{cords}" fill="none" stroke-width="1.1"/>'
            + ('<path d="M17 33l4 -4m-3 10l4 -5m-3 11l4 -6m-4 11l5 -6" '
               f'stroke="{ink}" stroke-width=".75"/>' if right else "") + '</g>')


def paginate(left, right):
    pages, rows, y = [], [], 257
    floor = 813

    def reset():
        nonlocal rows, y
        pages.append(rows)
        rows, y = [], 257

    for i, (a, b) in enumerate(zip(left["stanzas"], right["stanzas"])):
        pairs = []
        for la, lb in zip(a["lines"], b["lines"]):
            aa = wrap(visible(la, left), 26)
            bb = wrap(visible(lb, right), 26)
            for n in range(max(len(aa), len(bb))):
                pairs.append((aa[n] if n < len(aa) else "", bb[n] if n < len(bb) else ""))
        label = f"{i + 1:02}  /  {a['place']}"
        if rows and y + 29 + min(len(pairs), 3) * 25 > floor:
            reset()
        if len(wrap(label, 38)) > 1:
            raise ManuscriptError(f"节名超出印版宽度：{a['place']}")
        for n, (la, lb) in enumerate(pairs):
            if y + (29 if n == 0 else 0) > floor:
                reset()
                if n:
                    rows.append((y, "label", label + " · 续", label + " · 续"))
                    y += 29
            if n == 0:
                rows.append((y, "label", label, label))
                y += 29
            rows.append((y, "line", la, lb))
            y += 25
        y += 22
    if rows:
        pages.append(rows)
    return pages


def plates(left, right):
    pages = paginate(left, right)
    for page, rows in enumerate(pages, 1):
        svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" '
               'viewBox="0 0 1280 905" xml:lang="zh-CN" role="img">',
               f'<title>{escape(left["title"])} · {page}/{len(pages)}</title>']
        for side, book in enumerate([left, right]):
            ink = INKS[side]
            svg += [f'<g transform="translate({side * 640} 0)">',
                    f'<rect width="640" height="905" fill="{PAPER[side]}"/>']
            for word, limit in [(book["title"], 18), (book["imprint"], 18), (phase_title(book), 6)]:
                if len(wrap(word, limit)) > 1:
                    raise ManuscriptError(f"印版标题或刊记过长：{word}")
            svg += [text(45, 55, book["title"], 20, SERIF, ink),
                    text(445, 55, f"FOLIO   {side + 1:02d} / 02", 12, MONO, ink),
                    f'<path d="M45 75 H595" stroke="{ink}" stroke-width="1"/>',
                    text(43, 165, phase_title(book), 59, SERIF, ink, "bold"),
                    key_engraving(ink, bool(side)),
                    f'<path d="M45 207 H595" stroke="{ink}" stroke-width="1.6"/>']
            for y, kind, a, b in rows:
                content = [a, b][side]
                if kind == "label":
                    svg.append(text(47, y, content, 13.5, SANS, ink, "bold"))
                else:
                    svg.append(text(67, y, content, 18.6, SERIF))
            svg += [f'<path d="M45 840 H595" stroke="{ink}" stroke-width="1"/>',
                    text(46, 871, book["imprint"], 13, SANS, ink),
                    text(503, 871, f"{page:02d}  /  {len(pages):02d}", 12, MONO, ink),
                    '</g>']
        svg += ['<path d="M640 0 V905" stroke="#879388" stroke-width="1" stroke-dasharray="3 7"/>',
                '</svg>']
        yield '\n'.join(svg) + '\n'


def print_pdf(files, folder, working):
    if not shutil.which("inkscape") or len(files) > 1 and not shutil.which("pdfunite"):
        raise ManuscriptError("PDF 排版需安装 Inkscape，多页合订另需 Poppler 的 pdfunite")
    pdfs = []
    env = {**os.environ, "INKSCAPE_PROFILE_DIR": str(working / "profile"),
           "XDG_CACHE_HOME": str(working / "cache")}
    for n, svg in enumerate(files):
        pdf = working / f"{n}.pdf"
        proc = subprocess.run(["inkscape", str(svg), f"--export-filename={pdf}"], env=env,
                              capture_output=True, text=True)
        if proc.returncode or not pdf.exists():
            raise ManuscriptError(f"Inkscape 导出失败：{proc.stderr.strip()}")
        pdfs.append(pdf)
    output = folder / "diptych.pdf"
    if len(files) == 1:
        shutil.copyfile(pdfs[0], output)
    else:
        proc = subprocess.run(["pdfunite", *map(str, pdfs), str(output)], capture_output=True, text=True)
        if proc.returncode:
            raise ManuscriptError(f"合订失败：{proc.stderr.strip()}")
