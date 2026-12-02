"""A4 vector proof; contour geometry is read from the same glyph IDs as the report."""
from textwrap import wrap
from fontTools.pens.basePen import BasePen
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

W, H = A4
LEFT, RIGHT = 40, W - 40
INK = HexColor("#211d1c")
RED = HexColor("#953d32")
MUTED = HexColor("#655b57")
RULE = HexColor("#bdb2a9")
LIGHT = HexColor("#e0d8d3")


class Outline(BasePen):
    def __init__(self, glyphs, path):
        super().__init__(glyphs)
        self.path = path

    def _moveTo(self, p):
        self.path.moveTo(*p)

    def _lineTo(self, p):
        self.path.lineTo(*p)

    def _curveToOne(self, a, b, c):
        self.path.curveTo(*a, *b, *c)

    def _closePath(self):
        self.path.close()

    def _endPath(self):
        pass


def label(c, x, y, value, font="Helvetica", size=8, color=MUTED, right=False):
    c.setFont(font, size)
    c.setFillColor(color)
    (c.drawRightString if right else c.drawString)(x, y, value)


def line(c, x, y, end, color=RULE, weight=0.5):
    c.setLineWidth(weight)
    c.setStrokeColor(color)
    c.line(x, y, end, y)


def outlines(c, glyph_set, run, x, y, scale, outline=False):
    c.saveState()
    c.translate(x, y)
    c.scale(scale, scale)
    c.setFillColor(INK)
    c.setStrokeColor(RED)
    c.setLineWidth(0.55 / scale)
    c.setLineJoin(1)
    for glyph in run["glyphs"]:
        c.saveState()
        c.translate(*glyph["origin"])
        path = c.beginPath()
        glyph_set[glyph["name"]].draw(Outline(glyph_set, path))
        c.drawPath(path, stroke=int(outline), fill=int(not outline), fillMode=1)
        c.restoreState()
    c.restoreState()


def panel(c, item, serial, top, face, point_size, upem):
    scale = point_size / upem
    bounds = [run["ink_bounds"] for run in (item["off"], item["on"])]
    left = min(0, *(b[0] for b in bounds))
    x = 126 - left * scale
    far = max(*(r["advance"][0] for r in (item["on"], item["off"])), *(b[2] for b in bounds))
    if x + far * scale > RIGHT - 2 or max(b[3] for b in bounds) * scale > 52 or min(b[1] for b in bounds) * scale < -19:
        raise ValueError(f"specimen {serial} {item['text']!r} exceeds the proof area at {point_size:g} pt; reduce --size or shorten the word")
    line(c, LEFT, top, RIGHT, INK, 0.75)
    label(c, LEFT, top - 18, f"SPECIMEN  {serial:02d}", "Helvetica-Bold", 8, RED)
    delta = item["advance_delta"][0]
    delta_pts = delta * scale
    label(c, RIGHT, top - 18, f"Advance change   {delta:+d} units    /    {delta_pts:+.2f} pt",
          "Helvetica", 9, INK, True)
    lanes = (("OFF", "kern = 0", ["off"]), ("ON", "kern = 1", ["on"]),
             ("REGISTER", "both states", ["on", "off"]))
    baselines = []
    for i, (title, description, states) in enumerate(lanes):
        baseline = top - 80 - i * 77
        baselines.append(baseline)
        label(c, LEFT, baseline + 5, title, "Helvetica-Bold", 8, INK)
        if i == 2:
            for j, (caption, color, filled) in enumerate((("ON solid", INK, 1), ("OFF outline", RED, 0))):
                yy = baseline - 9 - 13 * j
                c.setStrokeColor(color)
                c.setFillColor(color)
                c.rect(LEFT + 1, yy, 7, 7, stroke=1, fill=filled)
                label(c, LEFT + 13, yy, caption, "Helvetica-Bold", 8, color)
        else:
            label(c, LEFT, baseline - 8, description)
        line(c, 120, baseline, RIGHT, LIGHT, 0.38)
        for state in states:
            outlines(c, face, item[state], x, baseline, scale, i == 2 and state == "off")
    overlay = baselines[-1]
    for state, color, shift in (("off", RED, -3), ("on", INK, 3)):
        end_x = x + item[state]["advance"][0] * scale
        c.setStrokeColor(color)
        c.setLineWidth(1.0)
        c.line(end_x, overlay - 25, end_x, overlay - 25 + shift)
    changes = item["local_changes"]
    summary = "Glyph sequence changed; see both runs in metrics.json"
    if changes is not None:
        nums = [r["advance"][0] for r in changes]
        summary = (f"Local x advances   {sum(v > 0 for v in nums)} widening / "
                   f"{sum(v < 0 for v in nums)} tightening   |   "
                   f"absolute movement {sum(map(abs, nums))} u   |   net {sum(nums):+d} u")
    label(c, 126, overlay - 43, summary, "Helvetica", 8, INK)
    return dict(page_origin="bottom-left", x_pt=x, baselines_pt=baselines,
                scale_pt_per_unit=scale)


def make_pdf(path, report, face):
    c = Canvas(str(path), pagesize=A4, invariant=1, pageCompression=1)
    c.setTitle("Typecase Proof / Kerning register")
    c.setAuthor("Typecase Proof")
    samples = report["samples"]
    pages = (len(samples) + 1) // 2
    settings = " ".join(f"{k}={v}" for k, v in sorted(report["features"].items())) or "Defaults"
    feature_lines = wrap(settings, width=84, break_long_words=False, break_on_hyphens=False)
    extra = len(feature_lines) > 1
    feature_caption = ("Full list on page " + str(pages + 1)) if extra else settings
    for page in range(pages):
        label(c, LEFT, H - 39, "TYPECASE PROOF", "Helvetica-Bold", 9, RED)
        label(c, RIGHT, H - 39, f"PLATE   {page + 1:02d} / {pages:02d}", "Courier", 9, INK, True)
        label(c, LEFT, H - 75, "Kerning register", "Times-Italic", 36, INK)
        label(c, LEFT, H - 96, f"{report['font_name']}  /  {report['size_pt']:g} pt", "Helvetica", 10, INK)
        label(c, RIGHT, H - 96, f"Latn  /  LTR  /  {report['language']}", "Courier", 9, INK, True)
        label(c, LEFT, H - 111, "Fixed features   " + feature_caption, "Courier", 9, INK)
        for index in range(page * 2, min(page * 2 + 2, len(samples))):
            sample = samples[index]
            layout = panel(c, sample, index + 1, H - 122 - (index % 2) * 293,
                           face, report["size_pt"], report["upem"])
            sample["layout"] = dict(page=page + 1, **layout)
        line(c, LEFT, 101, RIGHT)
        label(c, LEFT, 83, "Register", "Helvetica-Bold", 9, INK)
        label(c, LEFT + 48, 83, "Solid = on   /   Outline = off")
        label(c, LEFT, 64, f"{report['upem']} units/em    HarfBuzz {report['harfbuzz']}    Font {report['sha256'][:12]}", "Courier", 8)
        length = 25 * 72 / 25.4
        start = RIGHT - length
        line(c, start, 65, RIGHT, INK, 0.6)
        for n in range(6):
            xx = start + length * n / 5
            c.line(xx, 65, xx, 65 + (5 if n in (0, 5) else 2.5))
        label(c, RIGHT, 49, "25 mm at 100%", "Helvetica", 8, MUTED, True)
        c.showPage()
    if extra:
        for start in range(0, len(feature_lines), 44):
            label(c, LEFT, H - 55, "Fixed OpenType features", "Times-Italic", 24, INK)
            for j, entry in enumerate(feature_lines[start:start + 44]):
                label(c, LEFT, H - 91 - 15 * j, entry, "Courier", 9, INK)
            label(c, RIGHT, 52, f"Feature list  {1 + start // 44}", "Helvetica", 9, MUTED, True)
            c.showPage()
    c.save()
