"""Run pre-registered grids and export human-readable and replayable results."""
import csv
import json
from collections import Counter
from fractions import Fraction
from math import cos, pi, sin
from pathlib import Path
from statistics import median
from xml.sax.saxutils import escape

from steiner import family, pair, solve


def dump(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")



def write_ledger(path, graph, solution):
    """Charge each original edge once and show the number of expanded walks using it."""
    chosen = {key: {pair(a, b) for a, b, _ in solution[key]["edges"]}
              for key in ("kmb", "optimum")}
    walks = Counter(pair(a, b) for row in solution["kmb"]["paths"]
                    for a, b in zip(row["path"], row["path"][1:]))
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("a", "b", "price", "closure_path_uses", "kmb_charge", "optimum_charge", "difference"))
        for edge, w in sorted(graph.weights.items()):
            a, b = edge
            kmb_charge = w if edge in chosen["kmb"] else 0
            opt_charge = w if edge in chosen["optimum"] else 0
            writer.writerow((a, b, w, walks[edge], kmb_charge, opt_charge, kmb_charge - opt_charge))


def svg_text(x, y, s, size=14, fill="#192b36", anchor="start"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="{size}" '
            f'fill="{fill}">{escape(str(s))}</text>')


def save_svg(path, w, h, title, elements):
    source = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
              f'<title>{escape(title)}</title>', '<rect width="100%" height="100%" fill="#faf8f2"/>',
              '<g font-family="sans-serif">', *elements, '</g></svg>']
    path.write_text("\n".join(source) + "\n", encoding="utf-8")


def draw_trees(path, g, result):
    parts = [svg_text(28, 40, "Two ways to connect the same terminals", 26),
             svg_text(28, 65, f'KMB / optimum = {result["ratio"]}    |    extra cost = {result["premium"]}')]
    optional = sorted(g.adj.keys() - set(g.terminals))
    for x, name, key, color in [(235, "Terminal closure", "kmb", "#b54d21"),
                                 (685, "Steiner optimum", "optimum", "#007568")]:
        coords = {}
        for nodes, radius in [(g.terminals, 125), (optional, 45 if len(optional) > 1 else 0)]:
            for i, v in enumerate(nodes):
                angle = 2*pi*i/len(nodes) - pi/2
                coords[v] = (x + radius*cos(angle), 235 + radius*sin(angle))
        cert = result[key]
        parts.append(svg_text(x, 91, f'{name}   ·   {cert["cost"]}', 18, color, "middle"))
        for a, b, w in cert["edges"]:
            xa, ya = coords[a]
            xb, yb = coords[b]
            parts.append(f'<line x1="{xa:.1f}" y1="{ya:.1f}" x2="{xb:.1f}" y2="{yb:.1f}" stroke="{color}" stroke-width="3"><title>{escape(a)} – {escape(b)}: {w}</title></line>')
            tx, ty = (xa+xb)/2, (ya+yb)/2
            parts.append(f'<rect x="{tx-12:.1f}" y="{ty-10:.1f}" width="24" height="20" rx="4" fill="#faf8f2"/>')
            parts.append(svg_text(tx, ty+5, w, 13, color, "middle"))
        for v, (vx, vy) in coords.items():
            fill = "#243742" if v in g.terminals else "#e4dcc7"
            ink = "white" if v in g.terminals else "#243742"
            parts.append(f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="13" fill="{fill}"/>')
            parts.append(svg_text(vx, vy+5, v, 13, ink, "middle"))
    parts.append(svg_text(28, 402, "Dark nodes are terminals. Pale nodes are optional junctions. Labels on edges give prices."))
    save_svg(path, 920, 425, "Approximation and optimal edge certificates", parts)


def draw_grid(path, rows):
    parts = [svg_text(27, 40, "How much extra does the terminal closure cost?", 25),
             svg_text(27, 69, "Percent above exact minimum. Each spoke costs 4. An outline marks a premium of at least 20%."),
             svg_text(100, 101, "Price of a direct terminal edge"), svg_text(9, 130, "Terminals")]
    for d in range(1,12):
        parts.append(svg_text(105+(d-1)*57, 130, d, 14, anchor="middle"))
    for k in range(2,8):
        parts.append(svg_text(47, 162+(k-2)*39, k, 15, anchor="middle"))
    for row in rows:
        k,d = row["k"], row["direct"]
        x,y = 80+(d-1)*57,140+(k-2)*39
        p = float(Fraction(row["ratio"])-1)
        color = "#f0ede3" if p == 0 else "#ecd9af" if p < 0.2 else "#acd8cd" if p < 0.45 else "#64b5a6"
        border = "#006854" if row["at_least_20_percent"] else "#faf8f2"
        parts.append(f'<rect x="{x}" y="{y}" width="50" height="31" rx="4" fill="{color}" stroke="{border}"/>')
        parts.append(svg_text(x+25, y+21, f"{100*p:.0f}%", 13, anchor="middle"))
    parts.append(svg_text(27, 403, "At price 8 both direct and two-spoke routes tie. This grid keeps the first shortest path."))
    save_svg(path, 735, 429, "Grid of excess costs above the exact Steiner tree", parts)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    rows, cases = [], []
    for k in range(2,8):
        for d in range(1,12):
            cases.append(("grid", k, 4, d, 0, 0))
    for delta in (1,2):
        for seed in range(32):
            cases.append(("perturbed", 5, 4, 7, delta, seed))
    maxima = {}
    for group,k,h,d,delta,seed in cases:
        g = family(k,h,d,delta,seed)
        s = solve(g)
        row = dict(group=group, k=k, spoke=h, direct=d, delta=delta, seed=seed,
                   kmb=s["kmb"]["cost"], one_hub=s["one_hub"]["cost"], optimum=s["optimum"]["cost"],
                   closure_sum=s["kmb"]["closure_sum"], ratio=s["ratio"], premium=s["premium"],
                   at_least_20_percent=s["at_least_20_percent"])
        rows.append(row)
        for metric, val in [("ratio", Fraction(s["ratio"])), ("premium", s["premium"])]:
            if metric not in maxima or val > maxima[metric][0]:
                maxima[metric] = (val, row, g, s)
    with (out/"costs.csv").open("w", newline="", encoding="utf-8") as stream:
        w = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for key, (_, row, g, s) in maxima.items():
        dump(out/f"max-{key}.json", {**g.data(), "case": row, "solution": s})
        draw_trees(out/f"max-{key}.svg", g, s)
    groups = {}
    for delta in (1,2):
        selected = [r for r in rows if r["delta"] == delta]
        ratios = [Fraction(r["ratio"]) for r in selected]
        groups[str(delta)] = {"samples": len(ratios), "at_least_20": sum(r["at_least_20_percent"] for r in selected),
                              "min": str(min(ratios)), "median": str(median(ratios)), "max": str(max(ratios))}
    grid = [r for r in rows if r["group"] == "grid"]
    hist = Counter(r["k"] for r in grid if r["at_least_20_percent"])
    summary = {"cases": len(rows), "grid_at_least_20": sum(hist.values()),
               "direct_prices_at_least_20": {k: [r["direct"] for r in grid if r["k"]==k and r["at_least_20_percent"]] for k in range(2,8)},
               "perturbed": groups, "primary": solve(family()), "max_ratio": maxima["ratio"][1],
               "max_premium": maxima["premium"][1], "tie_boundary_k5":
               {rule: solve(family(5,4,8), rule)["kmb"]["cost"] for rule in ("first","many")}}
    dump(out/"summary.json", summary)
    draw_grid(out/"grid.svg", grid)
    return summary
