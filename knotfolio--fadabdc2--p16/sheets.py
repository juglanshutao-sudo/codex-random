"""A4 sheet layout. All geometry is in a 794 × 1123 viewBox."""
import unicodedata
import xml.etree.ElementTree as ET

PAPER = "#FFFEFA"
DARK = "#26362F"
QUIET = "#475C52"
RULE = "#CED4CA"
RUST = "#91432C"
SERIF = "Liberation Serif, Georgia, serif"
SANS = "DejaVu Sans, Arial, sans-serif"
MONO = "DejaVu Sans Mono, monospace"


def add(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k.replace("_", "-"): str(v) for k, v in attrs.items()})


def text(parent, x, y, value, size=14, color=DARK, family=SANS, **attrs):
    node = add(parent, "text", x=x, y=y, font_size=size, font_family=family, fill=color, **attrs)
    node.text = str(value)
    return node


def line(parent, x1, y1, x2, y2, color=RULE, width=1):
    add(parent, "line", x1=x1, y1=y1, x2=x2, y2=y2, stroke=color, stroke_width=width)


def tag(parent, x, y, value, **attrs):
    text(parent, x, y, value, 12, QUIET, MONO, font_weight="bold", **attrs)


def fit(value, maximum, width, factor=0.82):
    cells = sum(2 if unicodedata.east_asian_width(c) in ("W", "F") else 1 for c in value)
    return round(min(maximum, width / max(1, cells) / factor), 2)


def badges(parent, codes, xs, y, marker, palette):
    for x, code in zip(xs, codes):
        add(parent, "circle", cx=x, cy=y, r=10.3, fill=PAPER, stroke=DARK, stroke_width=1.35)
        line(parent, x - 6, y + 13, x + 6, y + 13, palette[code], 3.6)
        text(parent, x, y + 4.2, code, 13, family=MONO, text_anchor="middle",
             font_weight="bold", **{"class": marker})


def strand(parent, x1, x2, y, code, palette, face=False, height=40):
    mid = y + height / 2
    d = f"M {x1} {y} C {x1} {mid} {x2} {mid} {x2} {y+height}"
    attrs = dict(d=d, fill="none", stroke_linecap="butt")
    if face:
        add(parent, "path", **attrs, stroke=PAPER, stroke_width=14)
    add(parent, "path", **attrs, stroke=DARK, stroke_width=7)
    add(parent, "path", **attrs, stroke=palette[code], stroke_width=4.6)


def render_sheet(score, events, initial, page, pages, direction, total, origins):
    outgoing = events[-1].after if events else initial
    root = ET.Element("svg", {
        "xmlns": "http://www.w3.org/2000/svg", "width": "210mm", "height": "297mm",
        "viewBox": "0 0 794 1123", "role": "img", "aria-labelledby": "title desc",
        "data-in": " ".join(initial), "data-out": " ".join(outgoing)
    })
    name = score["title"]
    returning = direction == "unmake"
    pass_name = "UNMAKE" if returning else "MAKE"
    add(root, "title", id="title").text = f"{name} / {pass_name} / sheet {page} of {pages}"
    add(root, "desc", id="desc").text = (
        "Read down the sheet. An uninterrupted cord passes on top at each crossing. "
        f"Starting order {' '.join(initial)}. Ending order {' '.join(outgoing)}."
    )
    add(root, "rect", width=794, height=1123, fill=PAPER)
    add(root, "rect", x=44, y=40, width=22, height=22, rx=2, fill=DARK)
    for offset in (0, 6):
        d = f"M {48+offset} 56 Q {49+offset} 51 {55+offset} 47"
        add(root, "path", d=d, fill="none", stroke=PAPER, stroke_width=2.3)
    text(root, 76, 56, "KNOTFOLIO", 17, family=MONO, font_weight="bold", letter_spacing=1.6)
    text(root, 750, 56, f"{pass_name}   /   SHEET {page:02} OF {pages:02}",
         14, RUST, MONO, text_anchor="end", font_weight="bold")
    line(root, 44, 76, 750, 76, DARK, 1.5)
    text(root, 41, 142, name, fit(name, 65, 700, 1), family=SERIF)
    instruction = ("Keep the original face up. From the loose end, lift the top cord and slide the crossing apart."
                   if returning else "Anchor the cords. Work down the chart, making one crossing on each row.")
    text(root, 45, 174, instruction, 15)
    threads = score["threads"]
    palette = {t["id"]: t["ink"] for t in threads}
    n = len(threads)
    cols = n if n <= 5 else (3 if n == 6 else 4)
    cell = 706 / cols
    for i, t in enumerate(threads):
        x, y = 45 + (i % cols) * cell, 202 + (i // cols) * 23
        add(root, "rect", x=x, y=y-14, width=19, height=18, rx=2,
            fill=t["ink"], stroke=DARK, stroke_width=1)
        # Letters stay on plain paper even when several physical cords share a color.
        label = t["id"] + " " + t["name"]
        text(root, x + 25, y, label, fit(label, 14, cell-31, 0.63),
             family=MONO, font_weight="bold")
    line(root, 44, 258, 750, 258, DARK, 1.1)
    tag(root, 44, 283, "UNDO / M" if returning else "STEP")
    tag(root, 115, 283, "CORD CHART  /  READ DOWN")
    tag(root, 437, 283, "HAND MOVEMENT")
    tag(root, 616, 283, "MAKE SECTION" if returning else "SECTION")
    line(root, 44, 296, 750, 296)
    spacing = min(56, 294 / (n-1))
    xs = [round(257 + (i - (n-1)/2) * spacing, 2) for i in range(n)]
    tag(root, 44, 332, "IN")
    badges(root, initial, xs, 328, "in-id", palette)
    setup = "MATCH PREVIOUS OUT" if page > 1 else ("FINISH ORDER" if returning else "SETUP ORDER")
    text(root, 437, 333, setup, 12, QUIET, MONO)
    for x, c in zip(xs, initial):
        strand(root, x, x, 342, c, palette, height=9)

    state = initial
    top = 351
    for k, e in enumerate(events):
        y = top + k * 40
        line(root, 44, y, 92, y)
        line(root, 425, y, 750, y)
        source = origins[k] if returning else e
        text(root, 44, y + (16 if returning else 25), f"{e.number:02}", 15, family=MONO)
        group = add(root, "g", data_step=e.number, data_over=e.over)
        if returning:
            group.set("data-make-step", str(source.number))
            group.set("data-make-pass", str(source.repeat))
            text(root, 44, y + 32, f"M {source.number}", 11, RUST, MONO, **{"class": "make-row"})
        for pos, code in enumerate(state):
            if code != e.over:
                strand(group, xs[pos], xs[e.after.index(code)], y, code, palette)
        strand(group, xs[state.index(e.over)], xs[e.after.index(e.over)], y, e.over, palette, face=True)
        text(root, 437, y + 25, f"{e.over} over {e.under}", 21, family=SERIF, font_weight="bold")
        i = abs(e.generator)
        src, dst = (i, i+1) if e.generator > 0 else (i+1, i)
        text(root, 539, y + 24, f"{src} → {dst}", 13, QUIET, MONO)
        if e.entering or k == 0:
            text(root, 616, y+17, e.section, fit(e.section, 14, 131, .61), family=MONO, font_weight="bold")
            text(root, 616, y+32, f"pass {source.repeat}", 11, QUIET, MONO)
        state = e.after
    bottom = top + 40 * len(events)
    if not events:
        for x, c in zip(xs, initial):
            strand(root, x, x, top, c, palette, height=40)
        text(root, 437, top + 24, "No crossings", 21, family=SERIF)
        bottom += 40
    for x, c in zip(xs, outgoing):
        strand(root, x, x, bottom, c, palette, height=10)
    line(root, 44, bottom, 92, bottom)
    line(root, 425, bottom, 750, bottom)
    tag(root, 44, bottom+30, "OUT")
    badges(root, outgoing, xs, bottom+26, "out-id", palette)
    end = "CARRY TO NEXT IN" if page < pages else ("SETUP RESTORED" if returning else "FINISH ORDER")
    text(root, 437, bottom+30, end, 12, QUIET, MONO)
    line(root, 44, 979, 750, 979, DARK, 1.2)
    tag(root, 44, 1006, "READING THE SCORE")
    text(root, 44, 1034, "The first letter passes on top. Lane numbers run left to right.", 15)
    hint = ("M gives the original make row. Section and pass refer to the make sheet."
            if returning else "Tag matching colors with their letters before you start.")
    text(root, 44, 1058, hint, 15)
    line(root, 44, 1074, 750, 1074)
    text(root, 44, 1096, f"{n} cords  /  {total} crossings", 12, QUIET, MONO)
    text(root, 750, 1096, "A4   •   210 × 297 mm", 12, QUIET, MONO, text_anchor="end")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"
