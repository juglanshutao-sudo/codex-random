"""Dimensioned orthographic views and midpoint time series; standalone SVG."""
from html import escape

INK = "#203b3c"
TEAL = "#2a7375"
GOLD = "#f1c76a"


def diagram(path, v, g, instant, altitude, azimuth, obs, fractions):
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="600" viewBox="0 0 960 600" role="img">',
           '<title>Window direct-sun study</title>',
           '<desc>Facade elevation, overhang profile and the sampled sunlit share of the window across one local day.</desc>',
           '<rect width="960" height="600" fill="#fcfbf6"/>',
           '<g font-family="DejaVu Sans, sans-serif">']

    def label(x, y, s, size=14, bold=False):
        svg.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" font-weight="{700 if bold else 400}" fill="{INK}">{escape(str(s))}</text>')

    def line(x, y, xx, yy, color=INK, width=2, dash=False):
        dashed = 'stroke-dasharray="5 4"' if dash else ''
        svg.append(f'<line x1="{x:.3f}" y1="{y:.3f}" x2="{xx:.3f}" y2="{yy:.3f}" stroke="{color}" stroke-width="{width}" {dashed}/>')

    def rect(x, y, w, h, fill, stroke="none"):
        svg.append(f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" fill="{fill}" stroke="{stroke}"/>')

    label(40, 47, "Window direct-sun study", 29, True)
    label(40, 75, f"{v['site']}  /  {instant.date()}  /  {instant:%H:%M %z}")
    label(40, 102, f"Sun altitude {altitude:.1f}°   ·   Azimuth {azimuth:.1f}°   ·   Facade normal {g.facade_azimuth_deg:g}°")
    line(40, 119, 920, 119, "#a8b6ad", 1)
    label(40, 148, "Facade elevation", 19, True)
    label(485, 148, "Normal section", 19, True)
    label(40, 171, "Looking outward  /  x increases to the right", 12)
    label(485, 171, "Infinite-width profile  /  side leakage shown at left", 12)

    # Independent panels fit the bounding boxes at true aspect ratio within each view.
    low_x, high_x = min(0, g.left), max(g.width_m, g.left + g.overhang_width_m)
    scale = min(365 / (high_x - low_x), 145 / g.top)
    origin = 55 + (365 - (high_x - low_x) * scale) / 2 - low_x * scale
    base = 355
    px = lambda x: origin + x * scale
    py = lambda z: base - z * scale
    is_front = obs.profile_drop is not None
    background = GOLD if is_front else "#ced7d1"
    rect(px(0), py(g.height_m), g.width_m * scale, g.height_m * scale, background, INK)
    if obs.polygon:
        points = " ".join(f"{px(x):.2f},{py(z):.2f}" for x, z in obs.polygon)
        svg.append(f'<polygon points="{points}" fill="{TEAL}"/>')
    line(px(g.left), py(g.top), px(g.left + g.overhang_width_m), py(g.top), INK, 4)
    label(40, 382, f"Pane {g.width_m:g} × {g.height_m:g} m   ·   Canopy width {g.overhang_width_m:g} m", 13)
    scale = min(245 / max(.001, g.depth_m), 145 / g.top)
    ox = 597
    roof = base - g.top * scale
    outer = ox + g.depth_m * scale
    line(ox, roof - 15, ox, base + 3, INK, 3)
    line(ox, base - g.height_m * scale, ox, base, background, 9)
    if is_front:
        wall_hit = max(0, min(g.height_m, g.top - obs.profile_drop))
        if wall_hit < g.height_m:
            line(ox, base - g.height_m * scale, ox, base - wall_hit * scale, TEAL, 9)
    line(ox, roof, outer, roof, INK, 5)
    if is_front and g.depth_m > 0:
        # Crop projected ray at the sill when the infinite-profile drop is very large.
        fall = min(g.top, obs.profile_drop)
        tip = outer - g.depth_m * (fall / obs.profile_drop) * scale
        line(outer, roof, tip, roof + fall * scale, "#996908", 2, True)
    label(485, 382, f"Depth {g.depth_m:g} m   ·   Gap above head {g.gap_m:g} m", 13)

    state = {"night": "Sun below horizon", "back_or_parallel": "No beam on facade",
             "clear": "Fully sunlit", "partial": "Partly sunlit", "full_shade": "Fully shaded"}[obs.state]
    rect(40, 404, 14, 14, background)
    label(61, 416, f"{state}   ·   Direct {obs.sunlit:.3f} m²", 14)
    rect(485, 404, 14, 14, TEAL)
    label(506, 416, f"Canopy shadow on pane {obs.shaded:.3f} m²", 14)
    line(40, 435, 920, 435, "#a8b6ad", 1)
    label(40, 464, f"Directly sunlit share of pane   /   {v['step_minutes']}-minute bins", 17, True)
    x0, span, base, height = 90, 800, 548, 60
    for proportion in (0, .5, 1):
        y = base - height * proportion
        line(x0, y, x0 + span, y, "#c4ceca", 1)
        label(40, y + 4, f"{proportion:.0%}", 12)
    size = span / len(fractions)
    for i, value in enumerate(fractions):
        if value:
            rect(x0 + i * size, base - height * value, size, height * value, "#aa731e")
    for hour in range(0, 25, 3):
        x = x0 + span * hour / 24
        label(x - 7, 570, f"{hour:02}", 12)
    svg += ['</g>', '</svg>']
    path.write_text("\n".join(svg) + "\n", encoding="utf-8")
