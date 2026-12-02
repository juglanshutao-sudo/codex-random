"""Relief-print compositor. Every pigment mark on a branch represents one event."""
from collections import defaultdict
from heapq import heappop, heappush
from html import escape
from math import hypot
from random import Random

from growth import WIDTH, HEIGHT

PAPER, TYPE, RULE = "#f5efde", "#282722", "#9f9987"
GROUNDS = {
    "fault": ("#a84730", "#b44f36", "#c55d40", "#d47450", "#e68e65", "#843d2d"),
    "caldera": ("#224a42", "#27564c", "#346754", "#487a62", "#669074", "#163b37"),
    "shoals": ("#38466c", "#41537f", "#4b648e", "#617b9d", "#839ab1", "#283952")
}
NAMES = {"fault": "Fault", "caldera": "Caldera", "shoals": "Shoals"}
KINDS = {"fault": "oblique seam", "caldera": "open rim", "shoals": "three islands"}
SCORES = {"evaporite": ("#fff1c8", "#f9c75e", "#ec8762", "#29282c"),
          "nocturne": ("#f8f1de", "#b9ccda", "#ac9dc9", "#392c4a")}
ROMAN = ("I", "II", "III")


def text(x, y, content, size, *, face="mono", fill=TYPE, italic=False, anchor="start", tracking=0):
    family = {"serif": "Nimbus Roman, Liberation Serif, serif",
              "mono": "DejaVu Sans Mono, monospace"}[face]
    style = "italic" if italic else "normal"
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-style="{style}" '
            f'fill="{fill}" text-anchor="{anchor}" letter-spacing="{tracking}">{escape(str(content))}</text>')


def rect(x, y, w, h, color):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>'


def line(x, y, a, b, color=RULE, width=1):
    return f'<path d="M{x},{y}L{a},{b}" stroke="{color}" stroke-width="{width}" fill="none"/>'


def svg(w, h, title, inside):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img"><title>{escape(title)}</title>{inside}</svg>\n')


def color_runs(values, colors):
    """Encode adjacent pixels of each color as exact grid-aligned vector rectangles."""
    paths = defaultdict(list)
    for y in range(HEIGHT):
        row = values[y * WIDTH:(y + 1) * WIDTH]
        start = 0
        for x in range(1, WIDTH + 1):
            if x == WIDTH or row[x] != row[start]:
                color = row[start]
                if color >= 0:
                    paths[color].append(f"M{start},{y}h{x-start}v1h{start-x}z")
                start = x
    return ''.join(f'<path fill="{colors[c]}" d="{"".join(p)}"/>' for c, p in sorted(paths.items()))


def distance_field(occupied):
    """10/14 chamfer distance to the recorded aggregate, in tenth-cell units."""
    dist = [65535] * (WIDTH * HEIGHT)
    queue = []
    for x, y in occupied:
        idx = x + y * WIDTH
        if dist[idx] != 0:
            dist[idx] = 0
            heappush(queue, (0, idx))
    while queue:
        d, idx = heappop(queue)
        if d != dist[idx]:
            continue
        y, x = divmod(idx, WIDTH)
        for dx, dy, length in ((1,0,10), (-1,0,10), (0,1,10), (0,-1,10),
                               (1,1,14), (1,-1,14), (-1,1,14), (-1,-1,14)):
            if 0 <= x + dx < WIDTH and 0 <= y + dy < HEIGHT:
                other = idx + dx + dy * WIDTH
                if d + length < dist[other]:
                    dist[other] = d + length
                    heappush(queue, (d + length, other))
    return dist


def etch(dist, ground):
    """Cuts bend along equal-distance curves. Far space receives wider spacing."""
    paths = []
    rng = Random(1901)
    for y in range(3, HEIGHT - 3, 3):
        for x in range(3, WIDTH - 3, 3):
            i = y * WIDTH + x
            d = dist[i]
            if d < 20 or rng.randrange(21) < min(11, d // 33):
                continue
            dx = dist[i + 2] - dist[i - 2]
            dy = dist[i + 2 * WIDTH] - dist[i - 2 * WIDTH]
            norm = hypot(dx, dy)
            if not norm:
                continue
            cx, cy = x + rng.uniform(-.7,.7), y + rng.uniform(-.7,.7)
            length = min(1.36, .60 + d / 220)
            tx, ty = -dy * length / norm, dx * length / norm
            paths.append(f'M{cx-tx:.2f},{cy-ty:.2f}l{2*tx:.2f},{2*ty:.2f}')
    return f'<path d="{"".join(paths)}" fill="none" stroke="{ground[5]}" stroke-width=".25" opacity=".62"/>'


def engraving(record, paints, cuts=True):
    seeds = record["seeds"]
    events = record["events"]
    target = record["target"]
    ground = GROUNDS[record["mask"]]
    occupied = seeds + [[e[0], e[1]] for e in events]
    dist = distance_field(occupied)
    # Chamfer-distance wave fronts describe the blank cells on the plate.
    strata = [4 if d < 18 else 3 if d < 38 else 2 if d < 71 else 1 if d < 123 else -1 for d in dist]
    body = [rect(0,0,WIDTH,HEIGHT,ground[0]), color_runs(strata, ground)]
    if cuts:
        body.append(etch(dist, ground))
    ink = [-1] * (WIDTH * HEIGHT)
    for x, y in seeds:
        ink[y * WIDTH + x] = 0
    for i, (x, y, _, _) in enumerate(events):
        ink[y * WIDTH + x] = min(3, 4 * i // target)
    body.append(color_runs(ink, paints))
    return ''.join(body)


def mask_mark(record, x, y, width):
    points = record["seeds"]
    xs, ys = zip(*points)
    bounding = max(max(xs)-min(xs)+1, max(ys)-min(ys)+1)
    scale = width / bounding
    path = ''.join(f'M{a},{b}h1v1h-1z' for a,b in points)
    # Mark and center the original mask in a square printer's cartouche.
    cx, cy = (max(xs)+min(xs)+1)/2, (max(ys)+min(ys)+1)/2
    return (f'<g transform="translate({x+width/2},{y+width/2}) scale({scale:.3f}) '
            f'translate({-cx},{-cy})"><path d="{path}" fill="{TYPE}"/></g>')


def placed(content, x, y, scale):
    return f'<g transform="translate({x},{y}) scale({scale})">{content}</g>'


def plate_label(i, r, x, y, w):
    status = f'PARTIAL   {len(r["events"]):,} / {r["target"]:,}' if r["status"] == "partial" else f'{len(r["events"]):,} deposits'
    return ''.join([line(x, y, x+w, y), text(x,y+27, f'PLATE {ROMAN[i]}',14,tracking=1),
                    text(x,y+72,NAMES[r["mask"]],46,face="serif",italic=True),
                    text(x+w,y+70,status,15,anchor="end"), mask_mark(r,x+w-51,y+7,42)])


def strip_score(x, y, colors, name):
    out = [text(x,y, f'{name.upper()}  /  ARRIVAL QUARTERS',14,tracking=.5)]
    for j,c in enumerate(colors):
        xx = x + j*125
        out.extend([rect(xx,y+13,21,9,c), line(xx,y+22,xx+21,y+22,TYPE,.6),
                    text(xx+27,y+22,f'{j*25}–{(j+1)*25}%',13)])
    return ''.join(out)


def triptych(records, pictures, score):
    edition = records[0]["edition"]
    w,h=1512,917
    out = [rect(0,0,w,h,PAPER), text(48,52,"A STUDY IN DIFFUSION-LIMITED GROWTH",13,tracking=1.6),
           text(w-48,52,f'EDITION {edition:04d}',14,anchor="end",tracking=1.4), line(48,66,w-48,66),
           text(45,146,"Salt Negative",86,face="serif"),
           text(w-48,137,"Three impressions from one random seed",21,face="serif",italic=True,anchor="end")]
    for i,(record,pic) in enumerate(zip(records,pictures)):
        x=48+478*i
        out += [placed(pic,x,180,3.06),plate_label(i,record,x,751,459)]
    out += [line(48,852,w-48,852), strip_score(48,872,SCORES[score],score),
            text(w-48,886,"Four-neighbour lattice   /   150 × 180 cells",14,anchor="end")]
    return svg(w,h,"Salt Negative — seeded mineral triptych",''.join(out))


def single(i,r,pic,score):
    w,h=570,831
    out = [rect(0,0,w,h,PAPER),text(34,39,"SALT NEGATIVE",14,tracking=2),
           text(w-34,39,f'ED. {r["edition"]:04d}  /  {ROMAN[i]}',13,anchor="end"),line(34,52,w-34,52),
           placed(pic,34,71,3.34),plate_label(i,r,34,694,501),
           text(34,802,f'{KINDS[r["mask"]].upper()}  /  {score.upper()}',12,tracking=.8)]
    return svg(w,h,f'Salt Negative — {NAMES[r["mask"]]}', ''.join(out))


def replay_sheet(record, score, stops=(0,25,50,75,100)):
    w,h = 1200,405
    out = [rect(0,0,w,h,PAPER),text(32,40,f'{NAMES[record["mask"]]}  /  Attachment history',30,face="serif"),
           text(w-32,38,f'EDITION {record["edition"]:04d}',14,anchor="end"),line(32,53,w-32,53)]
    for i,stop in enumerate(stops):
        n = len(record["events"]) * stop // 100
        r = dict(record, events=record["events"][:n])
        x=32+230*i
        out.extend([placed(engraving(r,SCORES[score],False),x,75,1.40),
                    text(x,354,f'{stop:3}%   /   {n:,}',14)])
    n = len(record["events"])
    target = record["target"]
    status = record["status"].upper()
    summary = f"{status}   {n:,}/{target:,} deposits"
    if status == "PARTIAL":
        summary += "   ·   launch budget exhausted"
    out.extend([text(32,388,"Share of the recorded attachments",14),
                text(w-32,388,summary,14,anchor="end")])
    return svg(w,h,"Growth replay",''.join(out))
