"""A standalone, printable SVG. The surface and shadows come from the exported OBJ."""
from html import escape
import unicodedata
from inspect_obj import read_faces

INK, PAPER, BRICK = "#292a30", "#f6f1e7", "#a7442d"


def title_lines(title):
    if len(title) <= 32:
        return [title]
    mid = len(title) // 2
    nearby_spaces = [i for i in range(mid - 6, mid + 7) if title[i] == " "]
    cut = min(nearby_spaces, key=lambda i: abs(i-mid)) if nearby_spaces else mid
    while cut < len(title) and unicodedata.combining(title[cut]):
        cut += 1
    return [title[:cut].rstrip(), title[cut:].lstrip()]


def plate(title, size, obj, mesh, targets, missing, revision=None):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 940 620" width="940" height="620" role="img">',
             "<title>" + escape(title) + " — shadow proof</title>",
             "<desc>Isometric surface and three projections read from an orthographic voxel mesh. Red crosses identify unsupported target pixels.</desc>"]

    def write_text(x, y, value, font=14, color=INK, family="sans-serif", extra=""):
        parts.append(f'<text x="{x}" y="{y}" font-family="{family}" font-size="{font}" fill="{color}" {extra}>{escape(str(value))}</text>')

    def rule(x, y, x2, y2):
        parts.append(f'<path d="M{x},{y} L{x2},{y2}" stroke="#b7b1a7" stroke-width="1"/>')

    parts.append(f'<rect width="940" height="620" fill="{PAPER}"/>')
    write_text(39, 41, "SHADOW FOUNDRY", 14, BRICK, extra='font-weight="bold" letter-spacing="3"')
    write_text(901, 41, "ORTHOGRAPHIC STUDY", 12, extra='text-anchor="end" letter-spacing="2"')
    rule(39, 57, 901, 57)
    lines = title_lines(title)
    # Reserve 1.25 em per code point for wide capitals and CJK fallback fonts.
    size_limit = 24 if len(lines) == 2 else 48
    title_font = min(size_limit, 845 / (1.25 * max(1, *(len(line) for line in lines))))
    for index, line in enumerate(lines):
        baseline = 112 if len(lines) == 1 else 85 + 28*index
        write_text(39, baseline, line, title_font, family="serif", extra=f'id="work-title-{index}"')
    write_text(40, 140, f'{size[0]} × {size[1]} × {size[2]} unit grid   /   {mesh["enclosed_voxels"]} occupied cells   /   {mesh["faces"]} exposed quads', 15)
    rule(39, 161, 901, 161)
    rule(590, 161, 590, 550)
    vertices, faces = read_faces(obj, size)

    def camera(p):
        x, y, z = p
        return (0.86*x + 0.78*y, 0.37*x - 0.41*y - 0.98*z)

    if vertices:
        screen = list(map(camera, vertices))
        xs, ys = zip(*screen)
        scale = min(462 / (max(xs)-min(xs)), 287 / (max(ys)-min(ys)))
        cx, cy = (max(xs)+min(xs))/2, (max(ys)+min(ys))/2
        colors = ("#ad6041", "#493d44", "#e1b17a")
        visible = []
        for face in faces:
            a, b, c, _ = face
            u, v = [q-p for p, q in zip(a, b)], [q-p for p, q in zip(b, c)]
            n = [u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]]
            if n[0] > 0 or n[1] < 0 or n[2] > 0:
                depth = sum(0.7644*x-0.8428*y+0.6412*z for x,y,z in face)
                visible.append((depth, face, colors[next(i for i, value in enumerate(n) if value)]))
        for _, face, color in sorted(visible):
            pts = [camera(point) for point in face]
            points = " ".join(f"{306+(x-cx)*scale:.2f},{338+(y-cy)*scale:.2f}" for x,y in pts)
            parts.append(f'<polygon points="{points}" fill="{color}" stroke="#463c3b" stroke-width=".72" stroke-linejoin="round"/>')
    else:
        write_text(312, 340, "Empty hull", 28, family="serif", extra='text-anchor="middle"')
    write_text(40, 527, "Axonometric surface", 19, family="serif")
    captions = [("front", "Front elevation", "x →     z ↑"), ("right", "Right elevation", "y →     z ↑"),
                ("top", "Plan", "x →     y ↑")]
    added = {(p["view"], p["row"], p["column"]) for p in revision["added_ink"]} if revision else set()
    requested = revision["requested"] if revision else {}
    for index, (view, label, axes) in enumerate(captions):
        baseline = 176 + index*125
        rows = mesh["projections"][view]
        h, w = len(rows), len(rows[0])
        step = min(92/w, 88/h)
        left, top = 646 - w*step/2, baseline + 48 - h*step/2
        for r, line in enumerate(rows):
            for col, ink in enumerate(line):
                x, y = left + col*step, top + r*step
                fill = INK if ink == "#" else PAPER
                parts.append(f'<rect x="{x:.3f}" y="{y:.3f}" width="{step:.3f}" height="{step:.3f}" fill="{fill}" stroke="#aaa298" stroke-width=".55"/>')
                if (view, r, col) in added:
                    pad = step*.12
                    parts.append(f'<rect x="{x+pad:.3f}" y="{y+pad:.3f}" width="{step-2*pad:.3f}" height="{step-2*pad:.3f}" fill="none" stroke="#84d8c5" stroke-width="{step*.17:.3f}"/>')
                if requested and (view,r,col) == (requested["view"], requested["row"], requested["column"]):
                    parts.append(f'<circle cx="{x+step/2:.3f}" cy="{y+step/2:.3f}" r="{step*.27:.3f}" fill="#84d8c5"/>')
                if ink == "." and targets[view][r][col] == "#":
                    parts.append(f'<path d="M{x:.3f},{y:.3f} l{step:.3f},{step:.3f} m0,{-step:.3f} l{-step:.3f},{step:.3f}" stroke="{BRICK}" stroke-width="{step*.16:.3f}"/>')
        write_text(714, baseline+34, label, 22, family="serif")
        write_text(714, baseline+58, axes, 15, family="monospace")
        write_text(714, baseline+82, f'{sum(row.count("#") for row in rows)} / {sum(row.count("#") for row in targets[view])} target pixels', 13)
        if index != 2:
            rule(605, baseline+110, 901, baseline+110)
    rule(39, 550, 901, 550)
    badge = f"{len(missing)} unsupported pixel(s) · red cross" if missing else "All three shadows match"
    if revision:
        write_text(40, 604, "Green outline: added ink   /   green dot: retained mark", 13, "#205b50")
    write_text(40, 578 if revision else 586, badge, 19, BRICK if missing else INK, family="serif")
    write_text(901, 585, "Unit-edge OBJ  /  Z up", 13, extra='text-anchor="end"')
    return "\n".join(parts + ["</svg>"]) + "\n"
