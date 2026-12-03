"""Print a walking score with timed route and cue sheets when needed."""
import argparse
from functools import lru_cache
from pathlib import Path
import shutil
import subprocess
import tempfile
import unicodedata

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager, pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.textpath import TextToPath
from fontTools.ttLib import TTFont
import numpy as np

from render import load_scores, posts, SCORES, VOICES


PAPER, INK, RED, BLUE = "#fcf8ed", "#171f23", "#ae411e", "#245975"
PAGE = (11.69, 8.27)
PAGE_WIDTH = 72 * PAGE[0]
SANS = ["DejaVu Sans"]
AVAILABLE = {f.name for f in font_manager.fontManager.ttflist}
CJK_FONT = next((name for name in ("Noto Sans CJK SC", "Noto Sans CJK JP", "Microsoft YaHei", "PingFang SC") if name in AVAILABLE), None)
if CJK_FONT:
    SANS.append(CJK_FONT)
SERIF = ["DejaVu Serif", *SANS[1:]]
MONO = "DejaVu Sans Mono"
MEASURE = TextToPath()
ROUTE_ROWS = 20
CUE_LINES = 22


def printed_number(value):
    """Keep hundredths in the published edition and finer values in edited scores."""
    fixed = f"{value:.2f}"
    if len(fixed) <= 12 and float(fixed) == value:
        return fixed
    return str(value)


@lru_cache(maxsize=4096)
def width(text, size, mono=False):
    prop = font_manager.FontProperties(family=MONO if mono else SANS, size=size)
    return MEASURE.get_text_width_height_descent(text, prop, ismath=False)[0]


def wrap(text, limit, size):
    """Wrap in print points, carrying unspaced text across lines and pages."""
    lines = []
    for paragraph in text.expandtabs().split("\n"):
        current = ""
        for word in paragraph.split():
            candidate = current + " " + word if current else word
            if width(candidate, size) <= limit:
                current = candidate
                continue
            if current:
                lines.append(current)
            # Long words and unspaced scripts may occupy more than one line.
            while width(word, size) > limit:
                low, high = 1, len(word)
                while low < high:
                    mid = (low + high + 1) // 2
                    if width(word[:mid], size) <= limit:
                        low = mid
                    else:
                        high = mid - 1
                lines.append(word[:low])
                word = word[low:]
            current = word
        lines.append(current)
    return lines


def text(fig, x, y, words, **style):
    style.setdefault("family", SANS)
    return fig.text(x, y, words, color=INK, parse_math=False, **style)


def new_page(number, total, duration):
    fig = plt.figure(figsize=PAGE, facecolor=PAPER)
    text(fig, .08, .94, "THE SINGING FENCE     /     WALKING SCORE", size=9, weight="bold")
    text(fig, .92, .94, f"{duration:g} s     /     SHEET {number} OF {total}", size=9, ha="right")
    return fig


def finish(pdf, fig):
    try:
        pdf.savefig(fig, facecolor=PAPER)
    finally:
        plt.close(fig)


def plan(fig, p, full_width):
    route = np.asarray(p["path"])
    row = np.asarray(posts(p))
    ax = fig.add_axes([.085, .49, .82 if full_width else .54, .205], facecolor=PAPER)
    ax.scatter(*row.T, s=55, marker="|", lw=1.2, color=INK)
    for i, color, marker in [(1, RED, "^"), (3, BLUE, "o")]:
        points = route[:, i:i+2]
        ax.plot(*points.T, "-", lw=1.4, color=color)
        marked = points if len(points) <= 30 else points[[0, -1]]
        ax.scatter(*marked.T, s=32, facecolors=PAPER if i == 3 else color,
                   edgecolors=color, marker=marker, zorder=3)
        segments = np.flatnonzero(np.any(np.diff(points, axis=0), axis=1))
        if len(segments) > 12:
            segments = segments[np.linspace(0, len(segments)-1, 12, dtype=int)]
        for k in segments:
            start = points[k]
            delta = points[k+1] - start
            ax.annotate("", start+.58*delta, start+.40*delta,
                        arrowprops=dict(arrowstyle="->", color=color, lw=1.2))
    xs = np.concatenate([row[:, 0], route[:, 1], route[:, 3]])
    ys = np.concatenate([row[:, 1], route[:, 2], route[:, 4]])
    padx = max(1, .025 * np.ptp(xs))
    ax.set_xlim(xs.min()-padx, xs.max()+padx)
    if ys.min() == 0 and ys.max() <= 4.4:
        ax.set_ylim(-1, 5.4)
        ax.set_yticks([0, 2, 4])
    else:
        pady = max(.5, .10 * np.ptp(ys))
        ax.set_ylim(ys.min()-pady, ys.max()+pady)
        ax.locator_params(axis="y", nbins=4)
    ax.set_aspect("equal", adjustable="box")
    ax.grid(axis="x", color="#d5d0c4", lw=.55)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(labelsize=8, length=2)
    return ax


def percussion(fig, p):
    text(fig, .08, .447, "PERCUSSION   /   SECONDS", size=9, weight="bold")
    text(fig, .92, .447, "One mark per strike. Size follows strength.", size=9, ha="right")
    ax = fig.add_axes([.145, .257, .763, .147], facecolor=PAPER)
    for n, voice in enumerate(VOICES):
        ax.axhline(n, color="#c7c1b4", lw=.65)
        hits = [(t, a) for t, v, a in p["hits"] if v == voice]
        ax.scatter([t for t, _ in hits], [n]*len(hits), s=[15+48*a*a for _, a in hits],
                   color=RED if n % 2 == 0 else INK, zorder=3)
    dur = p["duration"]
    ax.set(xlim=(0, dur), ylim=(-.6, 3.6), yticks=range(4), yticklabels=VOICES)
    step = max(5, 5 * np.ceil(dur/50))
    ticks = [x for x in np.arange(0, dur, step) if x == 0 or dur-x > .035*dur] + [dur]
    ax.set_xticks(ticks, [f"{t:g}" for t in ticks])
    ax.spines[["top", "left", "right"]].set_visible(False)
    ax.tick_params(axis="y", length=0, labelsize=9, pad=9)
    ax.tick_params(axis="x", length=3, labelsize=8)


def inline_rows(frames):
    if len(frames) > 6:
        return []
    rows = []
    for t, sx, sy, lx, ly in frames:
        rows.append(f"{t:>5}   ({sx},{sy})   ({lx},{ly})")
    return rows if all(width(s, 8, mono=True) <= PAGE_WIDTH*.275 for s in rows) else []


def sheet_ref(first, count):
    return f"sheet {first}" if count == 1 else f"sheets {first}–{first+count-1}"


def cue_lines(guide, column):
    result = []
    for t, cue in guide:
        stamp = printed_number(t) + " s"
        for line_no, line in enumerate(wrap(cue, PAGE_WIDTH*(.91-column), 10.3)):
            result.append((stamp, line_no, line))
    return result


def show_cues(fig, lines, column, y, line_height):
    for i, (stamp, line_no, line) in enumerate(lines):
        if line_no == 0 or i == 0:
            text(fig, .08, y, stamp, size=9, family=MONO)
            if line_no and i == 0:
                text(fig, .08, y-.017, "continued", size=7.5)
        text(fig, column, y, line, size=10.3)
        y -= line_height


def overview(pdf, p, total, short_rows, route_pages, lines, cue_pages, cue_column):
    fig = new_page(1, total, p["duration"])
    text(fig, .08, .844, p["title"], size=41, family=SERIF)
    text(fig, .08, .795, p["subtitle"], size=15, style="italic", family=SERIF)
    label = "PLAN   /   METRES"
    if route_pages:
        label += f"     ·     {len(p['path'])} timed positions on {sheet_ref(2, route_pages)}"
    text(fig, .08, .728, label, size=9, weight="bold")
    text(fig, .92, .728, "▲  striker       ○  listener       |  post", ha="right", size=9)
    plan(fig, p, full_width=bool(route_pages))
    if short_rows:
        text(fig, .65, .685, "WALKING KEYFRAMES", size=9, weight="bold")
        text(fig, .65, .658, "time (s)    striker (x,y)    listener (x,y)", size=8)
        for i, row in enumerate(short_rows):
            text(fig, .65, .63-i*.025, row, size=8, family=MONO)
    percussion(fig, p)
    text(fig, .08, .181, "PERFORMANCE CUES", size=9, weight="bold")
    if cue_pages:
        count = len(p["guide"])
        noun = "cue" if count == 1 else "cues"
        label = f"{count} timed {noun} on {sheet_ref(2+route_pages, cue_pages)}."
        text(fig, .08, .144, label, size=11)
    else:
        show_cues(fig, lines, cue_column, .145, .033)
    finish(pdf, fig)


def route_sheets(frames):
    """A regular position occupies one line; exceptionally long cells can wrap."""
    # Five equal numeric columns leave 0.05 of the sheet for the row number.
    available = .152*PAGE_WIDTH
    pages = []
    rows = []
    used = 0
    for index, frame in enumerate(frames, 1):
        # Preserve exported decimal precision, including sub-centisecond nodes.
        cells = []
        for value in frame:
            ideal = 10*available/width(value, 10, mono=True)
            size = min(10, max(8.5, ideal))
            chars = max(1, round(available/width("0", size, mono=True)))
            chunks = [value[n:n+chars] for n in range(0, len(value), chars)]
            cells.append((chunks, size))
        height = max(len(chunks) for chunks, _ in cells)
        if rows and used+height > ROUTE_ROWS:
            pages.append(rows)
            rows = []
            used = 0
        rows.append((index, cells, height))
        used += height
    if rows:
        pages.append(rows)
    return pages


def route_sheet(pdf, p, total, sheet, rows):
    fig = new_page(sheet, total, p["duration"])
    text(fig, .08, .848, "Walking keyframes", size=29, family=SERIF)
    text(fig, .08, .803, f"{p['title']}   /   positions {rows[0][0]}–{rows[-1][0]} of {len(p['path'])}", size=12)
    columns = [.08, .136, .293, .450, .607, .764]
    for x, label in zip(columns, ["#", "TIME (s)", "STRIKER x (m)", "STRIKER y (m)", "LISTENER x (m)", "LISTENER y (m)"]):
        text(fig, x, .735, label, size=9, weight="bold")
    y = .694
    for index, cells, height in rows:
        text(fig, columns[0], y, str(index), size=10, family=MONO)
        for x, (chunks, size) in zip(columns[1:], cells):
            for i, value in enumerate(chunks):
                text(fig, x, y-i*.031, value, size=size, family=MONO)
        y -= height*.031
    finish(pdf, fig)


def print_pages(files, dest):
    with matplotlib.rc_context({"pdf.fonttype": 42}), PdfPages(
        dest, metadata={"Title": "The Singing Fence | walking score", "Author": "The Singing Fence", "CreationDate": None}
    ) as pdf:
        for p in files:
            frames = [[printed_number(v) for v in row] for row in p["path"]]
            short = inline_rows(frames)
            pages = [] if short else route_sheets(frames)
            nr = len(pages)
            stamp_width = max(width(printed_number(t)+" s", 9, mono=True) for t, _ in p["guide"])
            cue_column = max(.19, .1+stamp_width/PAGE_WIDTH)
            lines = cue_lines(p["guide"], cue_column)
            nc = 0 if len(lines) <= 3 else (len(lines)+CUE_LINES-1)//CUE_LINES
            total = 1+nr+nc
            overview(pdf, p, total, short, nr, lines, nc, cue_column)
            for i, rows in enumerate(pages):
                route_sheet(pdf, p, total, 2+i, rows)
            for i in range(nc):
                fig = new_page(2+nr+i, total, p["duration"])
                text(fig, .08, .848, "Performance cues", size=29, family=SERIF)
                text(fig, .08, .803, p["title"], size=12)
                show_cues(fig, lines[i*CUE_LINES:(i+1)*CUE_LINES], cue_column, .738, .0305)
                finish(pdf, fig)


def write_score(files, dest):
    # CJK OpenType collections use CFF outlines. Cairo embeds their correct PDF
    # font type, keeping both visible glyphs and selectable Unicode in readers.
    contains_cjk = any(unicodedata.east_asian_width(ch) in {"W", "F"}
                       for p in files for line in [p["title"], p["subtitle"], *(c for _, c in p["guide"])]
                       for ch in line)
    if not contains_cjk:
        print_pages(files, dest)
        return
    if not CJK_FONT:
        raise ValueError("install a CJK font such as Noto Sans CJK before printing this score")
    with TTFont(font_manager.findfont(CJK_FONT), fontNumber=0, lazy=True) as font:
        has_cff = "CFF " in font or "CFF2" in font
    if not has_cff:
        print_pages(files, dest)
        return
    if not shutil.which("pdftocairo"):
        raise ValueError("this CJK OpenType font requires Poppler's pdftocairo for PDF embedding")
    with tempfile.TemporaryDirectory(dir=Path(dest).parent) as tmp:
        raw = Path(tmp)/"score.pdf"
        clean = Path(tmp)/"embedded.pdf"
        print_pages(files, raw)
        subprocess.run(["pdftocairo", "-pdf", str(raw), str(clean)], check=True,
                       capture_output=True)
        clean.replace(dest)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--score", type=Path, default=SCORES)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    try:
        write_score(load_scores(args.score), args.out)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        cli.exit(2, f"score: {exc}\n")
