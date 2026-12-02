"""Render an optional, non-plottable bitmap contact sheet of pen-up motion."""
from io import BytesIO
from math import dist


def write_proof(job, route, report, target):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as exc:
        raise ValueError("PNG proof needs Pillow >= 10.1 (python3 -m pip install Pillow)") from exc

    scale = 2
    bg = "#f3f1eb"
    dark, muted, travel = "#173d41", "#526464", "#bf6347"
    image = Image.new("RGB", (1240 * scale, 640 * scale), bg)
    draw = ImageDraw.Draw(image)

    def xy(p):
        return tuple(round(x * scale) for x in p)

    def label(x, y, value, size=20, color=dark):
        font = ImageFont.load_default(size=int(size * scale))
        draw.text(xy((x, y)), value, fill=color, font=font)

    def line(points, color, width=1):
        draw.line([xy(p) for p in points], fill=color, width=max(1, round(width * scale)), joint="curve")

    def dashed(a, b):
        length = dist(a, b)
        if length < 1e-8:
            return
        for k in range(0, int(length) + 1, 9):
            t, u = k / length, min(1, (k + 5) / length)
            line([tuple(x + (y-x)*ratio for x,y in zip(a,b)) for ratio in (t,u)], travel, 1.4)

    label(44, 29, "Pen-up travel", 39)
    label(44, 82, f"{len(route)} strokes   /   {len(job.layers)} pens   /   {report['solver']} solution", 20, muted)
    line([(44, 126), (1196, 126)], "#c4ccc7")
    for col, (title, distance, sequence) in enumerate([
            ("Source order", report["baseline_mm"], [(i,False) for i in range(len(route))]),
            ("Routed order", report["optimized_mm"], route)]):
        left = 44 + col * 594
        label(left, 152, title, 25)
        label(left, 187, f"{distance:,.2f} mm", 20, muted)
        w, h = job.page
        unit = min(534 / w, 318 / h)
        ox = left + (558 - w * unit) / 2
        oy = 234 + (323 - h * unit) / 2
        def screen(p):
            return ox + p[0] * unit, oy + p[1] * unit
        draw.rectangle((xy(screen((0,0))), xy(screen(job.page))), fill="#fffefa", outline="#c9cfca", width=2)
        at = job.start
        for i, rev in sequence:
            stroke = job.strokes[i]
            dashed(screen(at), screen(stroke.start(rev)))
            at = stroke.end(rev)
        if job.finish is not None:
            dashed(screen(at), screen(job.finish))
        for i, rev in sequence:
            stroke = job.strokes[i]
            layer = job.layers[stroke.layer]
            line([screen(p) for p in stroke.points], layer.color, max(1.1, layer.width * unit))
    line([(44, 581), (1196, 581)], "#c4ccc7")
    dashed((45, 606), (87, 606))
    label(98, 594, "Pen lifted", 19)
    line([(233, 606), (277, 606)], dark, 2)
    label(287, 594, "Ink on paper", 19)
    label(777, 594, f"{report['saved_mm']:,.2f} mm less pen-up travel", 21)
    buffer = BytesIO()
    image.resize((1240, 640), Image.Resampling.LANCZOS).save(buffer, format="PNG")
    with target.open("xb") as file:
        file.write(buffer.getvalue())
