"""Print the actual performance, with the same time axis for hand and grains."""
from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFont
import numpy as np


def movements(score):
    return score.get("movements") or [{"at": 0, "title": "Continuous take"}]


def validate_labels(s):
    if "title" in s and (not isinstance(s["title"], str) or not s["title"].strip()):
        raise ValueError("title must be nonempty text")
    if "movements" not in s:
        return
    rows = s["movements"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("movements must contain at least one chapter")
    prev = -1
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValueError("movement must be an object")
        at, name = row.get("at"), row.get("title")
        if (type(at) not in (int, float) or not math.isfinite(at)
                or not prev < at < s["duration"] or at < 0 or (index == 0 and at != 0)
                or not isinstance(name, str) or not name.strip()):
            raise ValueError("movements need titles and increasing start times beginning at zero")
        prev = at


def font(size, bold=False):
    weight = "Bold" if bold else "Regular"
    choices = [f"/usr/share/fonts/opentype/noto/NotoSansCJK-{weight}.ttc",
               "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"]
    for name in choices:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def wrap(text, face, max_width):
    lines = []
    line = ""
    for c in text:
        if c == "\n" or (line and face.getlength(line+c) > max_width):
            lines.append(line)
            line = ""
        if c != "\n":
            line += c
    return lines + [line]


def draw_score(score, hits, rate, last, path):
    paper, ink, clay, green, guide = "#f3efe3", "#262d28", "#a1452c", "#2a6458", "#cbc6ba"
    duration = score["duration"]
    rows = movements(score)
    heading = font(37, True)
    body = font(21, True)
    title = wrap(score.get("title", "Untitled tilt score"), heading, 1110)
    chapter_text = []
    for i, row in enumerate(rows):
        end = rows[i+1]["at"] if i+1 < len(rows) else duration
        chapter_text.extend(wrap(f'{row["at"]:g}–{end:g} s   {row["title"]}', body, 1100))
    top = 95 + 53*len(title)
    base = top+302
    im = Image.new("RGB", (1220, base + 124 + 36*len(chapter_text)), paper)
    d = ImageDraw.Draw(im)

    def label(x, y, text, size=16, color=ink, bold=False):
        d.text((x,y), text, fill=color, font=font(size,bold))

    def X(t):
        return 100 + t / duration * 1065

    label(36, 14, "RAINSTICK     /     LISTENING SCORE", 16, green, True)
    for i, line in enumerate(title):
        d.text((36, 40+i*53), line, font=heading, fill=ink)
    for row in rows:
        x=X(row["at"])
        d.line((x,top-3,x,base),fill=guide,width=2)
    for dy, lab in [(0,"+90°"),(64,"0°"),(128,"−90°")]:
        label(38,top+dy-11,lab,15)
        d.line((100,top+dy,1165,top+dy),fill=guide)
    d.line([(X(t),top+64-a*64/90) for t,a in score["gesture"]], fill=clay,width=3)
    label(38,top+179,"R cap",15)
    label(38,top+266,"L cap",15)
    for sample, _, station, direction, _ in hits:
        x=X(sample/rate)
        y=top+281-station/last*90
        # Diagonal direction survives monochrome printing.
        d.line((x-1,y+2*direction,x+2,y-2*direction),fill=green if direction>0 else clay)
    d.line((100,base,1165,base), fill=ink)
    rough_step = duration / 8
    decade = 10 ** math.floor(math.log10(rough_step))
    interval = next(v*decade for v in (1,2,2.5,5,10) if v*decade >= rough_step)
    ticks = [t for t in np.arange(0,duration,interval) if duration-t > .045*duration]
    for tick in [*ticks,duration]:
        x=X(tick)
        d.line((x,base,x,base+6),fill=ink)
        label(x-8,base+8,f'{tick:.3g}',14)
    label(1184,base+8,"s",14)
    label(100,base+47,"Line   /   tilt angle",17,clay,True)
    label(410,base+47,"Contact direction",17,ink,True)
    d.line((648,base+70,664,base+52),fill=green,width=3)
    label(675,base+47,"toward R",17,green)
    d.line((850,base+52,866,base+70),fill=clay,width=3)
    label(877,base+47,"toward L",17,clay)
    for i,line in enumerate(chapter_text):
        d.text((100,base+96+i*36),line,font=body,fill=ink)
    im.save(path)
