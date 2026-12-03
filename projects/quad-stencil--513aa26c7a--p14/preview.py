"""Standalone 960 px comparison plate with a common orthographic scale."""
from math import hypot, sqrt
from xml.sax.saxutils import escape


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def cross(a, b):
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])


def sheet_frame(points):
    """Find a measured support plane from two broad, nonparallel spans."""
    offsets = [tuple(x-y for x, y in zip(p, points[0])) for p in points]
    longest = max(offsets, key=lambda v: hypot(*v))
    extent = hypot(*longest)
    if extent == 0:
        return None
    axis = tuple(a/extent for a in longest)
    normal = max((cross(axis, r) for r in offsets), key=lambda v: hypot(*v))
    area_span = hypot(*normal)
    if area_span <= 1e-12 * extent:
        return None
    normal = tuple(a/area_span for a in normal)
    if max(abs(dot(r, normal)) for r in offsets) > 1e-6 * extent:
        return None
    # Choose a repeatable hemisphere and a world axis far from its pole.
    if normal[max(range(3), key=lambda i: abs(normal[i]))] < 0:
        normal = tuple(-a for a in normal)
    i = min(range(3), key=lambda k: abs(normal[k]))
    right = tuple((k == i) - normal[i]*a for k,a in enumerate(normal))
    length = hypot(*right)
    right = tuple(a/length for a in right)
    return right, cross(normal, right), normal


def render(cage, mesh, levels, boundary, filename, creases=(), sharp_levels=0):
    # Normalize before projection to keep wide, finite OBJ values printable.
    magnitude = max(abs(x) for p in cage.points for x in p) or 1.0
    source = [tuple(a/magnitude for a in pt) for pt in cage.points]
    refined = [tuple(a/magnitude for a in pt) for pt in mesh.points]
    frame = sheet_frame(source)

    def project(p):
        x, y, z = p
        if frame:
            right, up, normal = frame
            return dot(p,right), -dot(p,up), dot(p,normal)
        u = 0.80*x - 0.60*y
        forward = 0.60*x + 0.80*y
        return u, 0.45*forward - sqrt(1-0.45**2)*z, sqrt(1-0.45**2)*forward + 0.45*z

    panels = [[project(pt) for pt in obj] for obj in (source, refined)]
    values = list(zip(*(panels[0] + panels[1])))
    mx, my = [(min(v) + max(v))/2 for v in values[:2]]
    scale = min(350 / max(1e-16, max(values[0]) - min(values[0])),
                250 / max(1e-16, max(values[1]) - min(values[1])))
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="442" viewBox="0 0 960 442">',
           '<title>Control cage and subdivided surface</title>',
           '<rect width="960" height="442" fill="#f5f3e9"/>',
           '<g font-family="DejaVu Sans, sans-serif" fill="#273934">',
           '<text x="30" y="42" font-size="28" font-weight="bold">Control cage study</text>',
           f'<text x="930" y="40" text-anchor="end" font-size="15">Level {levels}  ·  {boundary}</text>']
    for ix, (obj, points, title) in enumerate(zip((cage, mesh), panels, ("Control cage", "Refined surface"))):
        left = 24 + 466*ix
        out.extend([f'<rect x="{left}" y="65" width="446" height="326" rx="3" fill="#fbfaf4" stroke="#c6cec4"/>',
                    f'<text x="{left+16}" y="92" font-weight="bold" font-size="17">{title}</text>',
                    f'<text x="{left+430}" y="92" text-anchor="end" font-size="13">{len(points)} vertices  ·  {len(obj.faces)} faces</text>'])
        screen = [(left+223+(u-mx)*scale, 243+(v-my)*scale, d) for u, v, d in points]
        order = sorted(obj.faces, key=lambda f: sum(points[i][2] for i in f)/len(f))
        for f in order:
            xyz = [(source if ix == 0 else refined)[i] for i in f]
            # Sum oriented area projections (Newell normal) for directional lighting.
            normal = [sum((p[(k+1)%3]-q[(k+1)%3])*(p[(k+2)%3]+q[(k+2)%3])
                          for p,q in zip(xyz, xyz[1:]+xyz[:1])) for k in range(3)]
            norm = sqrt(sum(a*a for a in normal)) or 1
            light = min(1, abs(sum(a*b for a,b in zip(normal, (0.18,-0.56,0.81))))/norm)
            base = (190, 163, 115) if ix == 0 else (101, 160, 146)
            color = "#%02x%02x%02x" % tuple(round(x+(238-x)*0.55*light) for x in base)
            coords = " ".join(f"{screen[i][0]:.3f},{screen[i][1]:.3f}" for i in f)
            stroke = "#67583f" if ix == 0 else "#30594f"
            out.append(f'<polygon points="{coords}" fill="{color}" stroke="{stroke}" stroke-width="{1.5 if ix == 0 else 0.8}" stroke-linejoin="round"/>')
            if ix == 0 and creases:
                for a,b in zip(f, f[1:]+f[:1]):
                    if tuple(sorted((a,b))) in creases:
                        x,y,_ = screen[a]
                        u,v,_ = screen[b]
                        out.append(f'<line x1="{x:.3f}" y1="{y:.3f}" x2="{u:.3f}" y2="{v:.3f}" stroke="#a54123" stroke-width="3"/>')
    if creases:
        duration = "level" if sharp_levels == 1 else "levels"
        out.extend(['<path d="M386 417h22" stroke="#a54123" stroke-width="3"/>',
                    f'<text x="416" y="421" font-size="13">Crease · {sharp_levels} sharp {duration}</text>'])
    shortname = filename if len(filename) < 45 else filename[:41] + "…"
    out.extend([f'<text x="29" y="421" font-size="14">{escape(shortname)}</text>',
                '<text x="930" y="421" text-anchor="end" font-size="13">Orthographic projection  ·  shared scale</text>',
                '</g></svg>'])
    return "\n".join(out) + "\n"
