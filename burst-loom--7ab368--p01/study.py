"""Paired finite-channel experiments and publication tables. Uses only Python stdlib."""
import csv
import json
from collections import Counter
from itertools import combinations
from math import comb
from pathlib import Path
from random import Random

from loom import Code, LAYOUTS, burst_mask, erase

SEED = 6015


def payload(count):
    rng = Random(SEED)
    return bytes(rng.randrange(256) for _ in range(count))


def tally(code, frame, source, mask):
    data, _ = code.decode(erase(frame, mask))
    if any(v != source[i] for i, v in enumerate(data) if v is not None):
        raise ArithmeticError("incorrect byte")
    return data.count(None)


def table(path, headers, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(headers)
        w.writerows(rows)


def sweep(out):
    aggregates, raw = [], []
    for groups in (4, 6, 8):
        depth = 4
        n = groups * depth
        source = payload(n)
        for layout in LAYOUTS:
            code = Code.build(groups, depth, layout)
            frame = code.encode(source)
            for width in (1, 2, 3):
                for scope, limit in (("data", n), ("frame", n + groups)):
                    for distance in range(width, limit - width + 1):
                        values = []
                        for start in range(limit - distance - width + 1):
                            mask = burst_mask(start, distance, width, width, limit)
                            left = tally(code, frame, source, mask)
                            values.append(left)
                            if groups == 6 and width == 2:
                                raw.append((scope, layout, distance, start, left))
                        aggregates.append((groups, depth, width, scope, layout, distance,
                                           len(values), sum(v > 0 for v in values), sum(values),
                                           max(values), next((i for i,v in enumerate(values) if v), "")))
    table(out / "sweep.csv", ("groups", "depth", "width", "scope", "layout", "distance",
          "starts", "failed", "unknown_sum", "unknown_max", "first_failed_start"), aggregates)
    table(out / "primary-raw.csv", ("scope", "layout", "distance", "start", "unknown"), raw)
    return aggregates


def modulo_prediction(groups, left_length, right_length, distance):
    first = set(range(left_length))
    second = {(distance + j) % groups for j in range(right_length)}
    return 2 * len(first & second)


def theorem_grid(out):
    rows = []
    # Physical slot masks are built from the same transmitted ordering as the byte codec.
    for groups in range(3, 13):
        for depth in range(3, 7):
            code = Code.build(groups, depth, "round_robin")
            n = len(code.order)
            group_masks = [sum(1 << t for t in code.inverse[g * depth:(g+1) * depth])
                           for g in range(groups)]
            trials = 0
            for first in range(1, groups + 1):
                for second in range(1, groups + 1):
                    for d in range(first, n - second + 1):
                        expected = modulo_prediction(groups, first, second, d)
                        bits = ((1 << first) - 1) | (((1 << second) - 1) << d)
                        for a in range(n - d - second + 1):
                            obs = sum(k for grp in group_masks if (k := (grp & bits).bit_count()) > 1)
                            if obs != expected:
                                raise ArithmeticError((groups, depth, first, second, d, a, obs, expected))
                            trials += 1
                            bits <<= 1
            rows.append((groups, depth, trials, 0))
    table(out / "theorem.csv", ("groups", "depth", "paired_masks", "mismatches"), rows)
    return sum(r[2] for r in rows)


def weight_baseline(out):
    groups, depth, weight = 6, 4, 4
    n = groups * depth
    source = payload(n)
    rows = []
    for layout in LAYOUTS:
        code = Code.build(groups, depth, layout)
        frame = code.encode(source)
        hist = Counter(tally(code, frame, source, mask)
                       for mask in combinations(range(n), weight))
        if hist[0] != comb(groups, weight) * depth ** weight:
            raise ArithmeticError("uniform subset full-recovery mismatch")
        rows.extend((layout, weight, left, hist[left], comb(n, weight)) for left in sorted(hist))
    table(out / "uniform-weight.csv", ("layout", "weight", "unknown", "subsets", "total"), rows)
    return dict((r[2], r[3]) for r in rows if r[0] == "round_robin")


def figure(out, rows):
    # Fixed geometry. Every point plotted is drawn from the machine-readable aggregate.
    from html import escape
    colors = {"contiguous": "#a34829", "round_robin": "#075a70", "shifted": "#7850a3"}
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="920" height="440" viewBox="0 0 920 440" role="img" aria-labelledby="t desc">',
             '<title id="t">Two bursts in 24 data slots</title><desc id="desc">Mean unrecovered bytes by burst start distance for three layouts. Round robin peaks at multiples of six.</desc>',
             '<rect width="920" height="440" fill="#faf8f2"/>',
             '<g fill="#202825" font-family="sans-serif">']
    def label(x, y, msg, size=13):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}">{escape(msg)}</text>')
    label(45, 43, "Two bursts in 24 data slots", 27)
    label(45, 67, "Mean unrecovered source bytes per frame · two losses of length 2 · all legal starts", 15)
    def x(d):
        return 78 + 39 * (d-2)
    def y(v):
        return 319 - 51*v
    for v in range(5):
        parts.append(f'<path d="M78 {y(v)} H858" stroke="#d5d7cd"/>')
        label(52, y(v)+4, str(v))
    for d in range(2,23,2):
        label(x(d)-6, 342, str(d))
    label(332, 365, "Start-to-start distance (wire slots)")
    for i,layout in enumerate(LAYOUTS):
        relevant = [r for r in rows if r[0] == 6 and r[2:5] == (2, "data", layout)]
        pts = [(x(r[5]),y(r[8]/r[6])) for r in relevant]
        coords = " ".join(f"{a},{b:.2f}" for a,b in pts)
        parts.append(f'<polyline points="{coords}" fill="none" stroke="{colors[layout]}" stroke-width="2.5"/>')
        for a,b in pts:
            parts.append(f'<circle cx="{a}" cy="{b:.2f}" r="3" fill="{colors[layout]}"/>')
        lx = 180 + 230*i
        parts.append(f'<path d="M{lx} 400 h26" stroke="{colors[layout]}" stroke-width="3"/>')
        label(lx+35, 405, layout.replace("_"," "), 16)
    parts.append("</g></svg>")
    (out / "gap-profile.svg").write_text("\n".join(parts) + "\n", encoding="utf-8")


def run(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    aggregates = sweep(out)
    total = theorem_grid(out)
    hist = weight_baseline(out)
    figure(out, aggregates)
    summary = {"seed": SEED, "byte_decodes_sweep": sum(r[6] for r in aggregates),
               "modular_formula_mask_checks": total, "uniform_histogram_per_layout": hist,
               "uniform_byte_decodes_three_layouts": 3 * comb(24, 4)}
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary))
