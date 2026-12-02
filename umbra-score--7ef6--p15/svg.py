"""Self-contained SVG playback and contact prints from one compiled pose table."""
import math
import xml.etree.ElementTree as ET

from project import Scene


SVG = "http://www.w3.org/2000/svg"
MONO = "ui-monospace, monospace"
SERIF = "Georgia, serif"


def num(value):
    return format(value or 0, ".12g")


def points(vertices):
    return " ".join(f"{num(x)},{num(y)}" for x, y in vertices)


def element(parent, tag, **attributes):
    converted = {key.replace("_", "-"): str(value) for key, value in attributes.items()}
    return ET.SubElement(parent, tag, converted)


def label(parent, text, x, y, color, size, family=MONO, **style):
    element(parent, "text", x=x, y=y, fill=color, font_size=size, font_family=family,
            **style).text = text


def root(title, description, width, height):
    svg = ET.Element("svg", {"xmlns": SVG, "width": str(width), "height": str(height),
                             "viewBox": f"0 0 {width} {height}", "role": "img",
                             "aria-labelledby": "work-title work-description"})
    element(svg, "title", id="work-title").text = title
    element(svg, "desc", id="work-description").text = description
    return svg


def serialize(svg):
    ET.indent(svg, space="  ")
    return ET.tostring(svg, encoding="utf-8", xml_declaration=True) + b"\n"


def draw_detail(parent, detail):
    color = detail.color
    opacity = num(detail.opacity)
    if detail.shape == "ellipse":
        cx, cy, rx, ry = map(num, detail.values)
        element(parent, "ellipse", cx=cx, cy=cy, rx=rx, ry=ry, fill=color, opacity=opacity)
    elif detail.shape == "polygon":
        element(parent, "polygon", points=points(detail.values), fill=color, opacity=opacity)
    else:
        element(parent, "polyline", points=points(detail.values), fill="none", stroke=color,
                stroke_width=num(detail.stroke_width), stroke_linejoin="round",
                stroke_linecap="round", opacity=opacity)


def plates(svg, score):
    screen = score.screen
    defs = element(svg, "defs")
    cx, cy = map(num, screen.glow)
    field = element(defs, "radialGradient", id="paper-field", gradientUnits="userSpaceOnUse",
                    cx=cx, cy=cy, r=num(screen.radius))
    for offset, color in zip(("0", "0.46", "1"), screen.paper):
        element(field, "stop", offset=offset, stop_color=color)
    grain = element(defs, "pattern", id="paper-grain", width=91, height=71,
                    patternUnits="userSpaceOnUse")
    # Bounded fixed pattern keeps the plate vector and portable without a filter.
    for i in range(43):
        x = (i * 43 + i * i * 7) % 91
        y = (i * 27 + i * i * 3) % 71
        element(grain, "circle", cx=x, cy=y, r=num(0.3 + (i % 5) * 0.15),
                fill="#160b12" if i % 2 else "#fcdfb3", opacity=num(0.13 + (i % 3) * 0.05))
    back = element(defs, "g", id="stage-behind")
    element(back, "rect", width=screen.width, height=screen.height, fill="url(#paper-field)")
    front = element(defs, "g", id="stage-front")
    for detail in score.scenery:
        draw_detail(back if detail.layer == "behind" else front, detail)
    element(front, "rect", width=screen.width, height=screen.height, fill="url(#paper-grain)",
            pointer_events="none")


def draw_occluder(parent, item, poses, timing=None, identity=False):
    # S(R(v)) and T(v) are emitted on separate nodes so SMIL interpolates
    # individually while preserving uniform scale and a rigid polygon.
    translated = [f"{num(pose.x)} {num(pose.y)}" for pose in poses]
    scaled = [num(pose.scale) for pose in poses]
    rotated = [num(pose.angle) for pose in poses]
    style = {"id": f"shadow-{item.name}"} if identity else {}
    outer = element(parent, "g", transform=f"translate({translated[0]})", **style)
    inner = element(outer, "g", transform=f"scale({scaled[0]})")
    silhouette = element(inner, "polygon", points=points(item.points),
                         transform=f"rotate({rotated[0]})", fill=item.fill, opacity=num(item.opacity))
    if timing:
        for target, kind, values in ((outer, "translate", translated), (inner, "scale", scaled),
                                     (silhouette, "rotate", rotated)):
            element(target, "animateTransform", attributeName="transform", type=kind,
                    values=";".join(values), **timing)


def draw_stage(parent, scene, t=None):
    element(parent, "use", href="#stage-behind")
    if t is None:
        timing = {
            "dur": f"{num(scene.score.duration)}s",
            "repeatCount": "indefinite",
            "calcMode": "linear",
            "keyTimes": ";".join(num(time / scene.score.duration) for time in scene.times),
        }
        moving = element(parent, "g", **{"class": "moving"})
        resting = element(parent, "g", display="none", **{"class": "resting"})
        for occluder, poses in zip(scene.score.occluders, scene.poses):
            draw_occluder(moving, occluder, poses, timing, identity=True)
            draw_occluder(resting, occluder, poses[:1])
    else:
        index = scene.times.index(t)
        for occluder, poses in zip(scene.score.occluders, scene.poses):
            draw_occluder(parent, occluder, (poses[index],))
    element(parent, "use", href="#stage-front")


def render_loop(scene: Scene):
    score = scene.score
    description = (f"A {num(score.duration)}-second looping paper shadow scene. {score.caption}").strip()
    svg = root(score.title, description, score.screen.width, score.screen.height)
    element(svg, "style").text = ("@media(prefers-reduced-motion:reduce)"
                                  "{.moving{display:none}.resting{display:inline}}")
    plates(svg, score)
    draw_stage(svg, scene)
    return serialize(svg)


def render_sheet(scene: Scene):
    score = scene.score
    screen = score.screen
    columns = min(3, len(score.frames))
    rows = math.ceil(len(score.frames) / columns)
    # Give unusually tall scores the same maximum tile height without cropping.
    tile_w = min(440, round(360 * screen.width / screen.height)) or 1
    tile_h = round(tile_w * screen.height / screen.width) or 1
    left, top, gutter, row_gap = 64, 185, 24, 53
    width = max(660, columns * tile_w + (columns - 1) * gutter + 2 * left)
    last_bottom = top + (rows - 1) * (tile_h + row_gap) + tile_h
    height = last_bottom + 126
    description = f"{len(score.frames)} stills from the looping projection at the documented timestamps."
    svg = root(f"{score.title} / Contact print", description, width, height)
    plates(svg, score)
    element(svg, "rect", width=width, height=height, fill="#201b22")
    element(svg, "rect", x=left, y=42, width=31, height=2, fill="#e5a872")
    label(svg, "UMBRA SCORE  /  CONTACT PRINT", left, 72, "#f2b888", 14, letter_spacing=3)
    top_type = min(63, int((width - 2 * left) / max(1, len(score.title))))
    label(svg, score.title, left, 143, "#fff0de", top_type, SERIF)
    element(svg, "path", d=f"M{left} 162H{width-left}", stroke="#53414a")
    for index, t in enumerate(score.frames):
        row, col = divmod(index, columns)
        x, y = left + col * (tile_w + gutter), top + row * (tile_h + row_gap)
        element(svg, "rect", x=x - 1, y=y - 1, width=tile_w + 2, height=tile_h + 2,
                fill="#5c4650")
        panel = element(svg, "svg", x=x, y=y, width=tile_w, height=tile_h,
                        viewBox=f"0 0 {screen.width} {screen.height}", overflow="hidden")
        draw_stage(panel, scene, t)
        label(svg, f"{num(t)} s", x, y + tile_h + 25, "#f2b888", 14)
    footer = last_bottom + 63
    element(svg, "path", d=f"M{left} {footer}H{width-left}", stroke="#53414a")
    label(svg, f"{num(score.duration)} S LOOP    /    {len(score.occluders)} OCCLUDERS",
          left, footer + 32, "#cab6bf", 13, letter_spacing=1.2)
    label(svg, f"{len(scene.times)} SAMPLES", width - left, footer + 32,
          "#cab6bf", 13, text_anchor="end", letter_spacing=1.2)
    return serialize(svg)
