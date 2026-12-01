"""Prepare a replayable series of SVG intaglio-style growth studies."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
from xml.sax.saxutils import escape

from growth import MOLDS, Settings, evolution, perimeter

# Stock, dark ink, secondary ink.
INKS = {
    "oxide": ("#f5edda", "#252e30", "#ab4a36"),
    "lichen": ("#f2efe1", "#263f36", "#857039"),
    "nocturne": ("#172c34", "#ebdbb3", "#e0936b"),
}
DEFAULT = {"title": "Fault Garden", "seed": 731, "rate": .005, "reach": 10,
           "mold": "oval", "ink": "oxide", "moments": [160, 320, 480]}


def recipe(raw):
    if not isinstance(raw, dict) or set(raw) != set(DEFAULT):
        raise ValueError("recipe fields must be exactly " + ", ".join(DEFAULT))
    cfg = raw.copy()
    title = cfg["title"]
    if not isinstance(title, str) or not 1 <= len(title.strip()) <= 28 or not title.isprintable():
        raise ValueError("title must be 1–28 printable characters")
    cfg["title"] = title.strip()
    if type(cfg["seed"]) is not int or not 0 <= cfg["seed"] <= 2**32-1:
        raise ValueError("seed must be an integer between 0 and 4294967295")
    for name, lo, hi in (("rate", .002, .008), ("reach", 6, 16)):
        v = cfg[name]
        if type(v) not in (float, int) or not math.isfinite(v) or not lo <= v <= hi:
            raise ValueError(f"{name} must be a finite number between {lo} and {hi}")
    if cfg["mold"] not in tuple(MOLDS) or cfg["ink"] not in tuple(INKS):
        raise ValueError("unknown mold or ink")
    tt = cfg["moments"]
    if not isinstance(tt, list) or not 1 <= len(tt) <= 6 or any(type(t) is not int for t in tt):
        raise ValueError("moments must be a list of 1–6 integer steps")
    if not 0 <= tt[0] or tt != sorted(set(tt)) or tt[-1] > 600:
        raise ValueError("moments must increase strictly within 0–600")
    return cfg


def history(t):
    # The same exposure window at each impression reveals recent contour travel.
    return sorted(set(max(0, t-d) for d in range(0, 141, 7)))


def smooth_path(xy):
    # Quadratic corner cutting stays inside each three-point convex hull.
    def pair(pt):
        return f"{pt[0]:.3f},{pt[1]:.3f}"
    mid = (xy[-1]+xy[0])/2
    result = ["M"+pair(mid), "Q"]
    for i, pt in enumerate(xy):
        result.extend((pair(pt), pair((pt+xy[(i+1)%len(xy)])/2)))
    return " ".join(result)+" Z"


def geometry(frames, t):
    steps = history(t)
    layers = {"key": [], "edge": []}
    for i, s in enumerate(steps):
        last = s == t
        width = .59 if last else .13 + .14*(i/len(steps))
        layer = "edge" if last else "key"
        layers[layer].append(f'<path data-step="{s}" d="{smooth_path(frames[s])}" stroke-width="{width:.3f}"/>')
    return {key: "".join(paths) for key, paths in layers.items()}


def paint(curves, ink):
    return f'<g fill="none" stroke="{ink}" stroke-linejoin="round">{curves}</g>'


ART_TRANSFORM = "translate(296,379) scale(2.45)"


def film(curves, title, ink):
    # All films share physical page size, art transformation and three register targets.
    marks = []
    for x, y in ((24,24), (568,24), (24,816)):
        marks.append(f'<g transform="translate({x},{y})"><circle r="4"/>'
                     '<path d="M-8 0H8 M0 -8V8"/></g>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="148mm" height="210mm" '
            'viewBox="0 0 592 840" role="img"><title>'+escape(title)+'</title>'
            f'<desc>Spot ink {ink}; positive film on transparent stock.</desc>'
            '<g id="register" stroke="#000" fill="none" stroke-width=".8">'
            +''.join(marks)+f'</g><g id="image" transform="{ART_TRANSFORM}">'
            +paint(curves,"#000")+'</g></svg>\n')


def label(x, y, s, size=11, anchor="start", serif=False, spacing=0):
    family = "DejaVu Serif,serif" if serif else "DejaVu Sans Mono,monospace"
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" '
            f'text-anchor="{anchor}" letter-spacing="{spacing}">{escape(str(s))}</text>')


def title_size(title, maximum, available):
    # Use conservative advances so a long run of wide glyphs fits even in
    # renderers without SVG textLength support. The printed title keeps its aspect.
    em_width = sum(1.45 if c in "WMwm@%&" or not c.isascii() else .95
                   for c in title)
    return min(maximum, available / em_width)


def document(w, h, content, title, stock, ink):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w/4:g}mm" height="{h/4:g}mm" '
            f'viewBox="0 0 {w} {h}" role="img"><title>{escape(title)}</title>'
            f'<rect width="100%" height="100%" fill="{stock}"/><g fill="{ink}">'
            + ''.join(content) + '</g></svg>\n')


def header(w, cfg, ink):
    return [label(36,45, "G R O W T H   P R E S S", 11),
            label(w-36,45,f'SEED  {cfg["seed"]:08d}',11,anchor="end"),
            f'<path d="M36 60 H{w-36}" stroke="{ink}" stroke-width="1" />']


def render(cfg):
    stock, ink, accent = INKS[cfg["ink"]]
    times = cfg["moments"]
    samples = {s for t in times for s in history(t)}
    frames = evolution(Settings(**{k:cfg[k] for k in ("seed","reach","rate","mold")}), samples)
    result, series = {}, []
    for i, t in enumerate(times, 1):
        layers = geometry(frames,t)
        geo = paint(layers["key"],ink) + paint(layers["edge"],accent)
        for layer, color in (("key",ink), ("edge",accent)):
            result[f"film-{i:02d}-{layer}.svg"] = film(
                layers[layer], f'{cfg["title"]} / {i:02d} / {layer}', color)
        series.append(geo)
        caption = f'{i:02d} / {len(times):02d}     STEP {t:03d}'
        # Keep every plate on the same scale and origin for direct time comparison.
        body = header(592, cfg, ink)
        body.extend([label(36,95,"IMPRESSION "+caption,11,spacing=.5),
                     f'<g transform="{ART_TRANSFORM}">{geo}</g>',
                     f'<path d="M36 686 H556" stroke="{ink}"/>',
                     label(36,752,cfg["title"],title_size(cfg["title"],52,520),serif=True),
                     label(36,800,f'{cfg["mold"].upper()}  /  {cfg["ink"].upper()}'),
                     label(556,800,f'{len(frames[t])} NODES',anchor="end")])
        result[f"plate-{i:02d}.svg"] = document(592,840,body,cfg["title"],stock,ink)
    # Landscape proof in a continuous single strip, up to six moments.
    w, h = 360*len(times)+60, 510
    proof = header(w,cfg,ink)
    proof.append(label(36,128,cfg["title"],title_size(cfg["title"],55,w-72),serif=True))
    for i, (t,geo) in enumerate(zip(times,series)):
        cx = 210+360*i
        proof += [f'<g transform="translate({cx},290) scale(1.6)">{geo}</g>',
                  label(cx,445,f'{i+1:02d}   /   STEP {t:03d}',12,anchor="middle",spacing=.5)]
    proof += [f'<path d="M36 468 H{w-36}" stroke="{ink}"/>',
              label(36,492,f'{cfg["mold"].upper()}  /  {cfg["ink"].upper()}'),
              label(w-36,492,"SEQUENTIAL IMPRESSIONS",11,anchor="end")]
    result["proof.svg"] = document(w,h,proof,cfg["title"]+" — proof",stock,ink)
    record = [{"step":t, "nodes":len(frames[t]), "perimeter":round(perimeter(frames[t]),3)}
              for t in times]
    return result, record


def publish(cfg, out):
    if out.exists():
        raise ValueError(f"output already exists: {out}. Choose a new directory.")
    out.parent.mkdir(parents=True, exist_ok=True)
    rendered, records = render(cfg)
    with tempfile.TemporaryDirectory(prefix=".growth-", dir=out.parent) as tmp:
        stage = Path(tmp)/"edition"
        stage.mkdir()
        entries = {}
        for name, svg in rendered.items():
            data = svg.encode()
            (stage/name).write_bytes(data)
            entries[name] = hashlib.sha256(data).hexdigest()
        for name,obj in (("recipe.json",cfg), ("manifest.json",{"steps": records,"sha256": entries})):
            (stage/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
        os.rename(stage,out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out",type=Path,help="new edition directory")
    p.add_argument("--recipe",type=Path,help="replay a saved JSON recipe (options override its fields)")
    p.add_argument("--title")
    p.add_argument("--seed",type=int)
    p.add_argument("--rate",type=float)
    p.add_argument("--reach",type=float)
    p.add_argument("--mold", choices=list(MOLDS))
    p.add_argument("--ink", choices=list(INKS))
    p.add_argument("--moments",type=int,nargs="+",metavar="STEP")
    a = p.parse_args()
    try:
        raw = json.loads(a.recipe.read_text(encoding="utf8")) if a.recipe else DEFAULT.copy()
        if not isinstance(raw, dict):
            raise ValueError("recipe must be a JSON object")
        for key in DEFAULT:
            if getattr(a,key) is not None:
                raw[key] = getattr(a,key)
        cfg = recipe(raw)
        publish(cfg,a.out)
    except (OSError,ValueError) as e:
        p.exit(2,f"growth press: {e}\n")
    print(f"{len(cfg['moments'])} plates, registered films and proof: {a.out}")

if __name__ == "__main__":
    main()
