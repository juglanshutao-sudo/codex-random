"""Redraw the n=8 diagnostic from the exported measurements, without dependencies."""
import argparse
import csv
import math
from pathlib import Path

STYLES = {"CGS": ("#a53529",""), "MGS": ("#146a87","8 3"),
          "CGS2": ("#087245","3 3"), "Householder": ("#75458c","9 3 2 3")}


def render(rows, output):
    rows = [r for r in rows if r["grid"] == "binary" and int(r["n"]) == 8]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 490" role="img" aria-labelledby="t d">',
           '<title id="t">Orthogonality and QR reconstruction on the eight-column Läuchli matrix</title>',
           '<desc id="d">Two log-scale panels plot four algorithms against k where mu equals two to the minus k. The left panel shows maximum Gram error, the right relative reconstruction residual.</desc>',
           '<rect width="1040" height="490" fill="#faf9f5"/>',
           '<g fill="#152d36" font-family="DejaVu Sans,Arial,sans-serif">',
           '<text x="36" y="47" font-size="29" font-weight="bold">A small residual can hide a skewed basis</text>',
           '<text x="37" y="76" font-size="15">Läuchli matrix · 8 columns · binary64 · fixed scalar accumulation order</text>']
    for j, (method, (color, dash)) in enumerate(STYLES.items()):
        x = 40 + j*158
        svg.append(f'<path d="M{x},109h33" stroke="{color}" stroke-width="3" stroke-dasharray="{dash}"/>')
        svg.append(f'<text x="{x+40}" y="114" font-size="14">{method}</text>')
    for left, metric, label, lo, hi, threshold in (
        (77,"orth_max","Maximum Gram error", -20,1,-3),
        (578,"rel_residual","Relative reconstruction residual", -36,0,-12)
    ):
        width, top, bottom = 410, 165, 386
        svg.append(f'<text x="{left}" y="148" font-size="18" font-weight="bold">{label}</text>')
        def y(exponent):
            return bottom - (exponent-lo)/(hi-lo)*(bottom-top)
        for t in (range(-20,1,4) if lo == -20 else range(-36,1,6)):
            yy = y(t)
            svg.append(f'<path d="M{left},{yy:.1f}h{width}" stroke="#cad2cd"/>')
            svg.append(f'<text x="{left-8}" y="{yy+4:.1f}" text-anchor="end" font-size="12">10^{t}</text>')
        for k in range(0,55,9):
            x = left + width*k/54
            svg.append(f'<text x="{x}" y="405" text-anchor="middle" font-size="12">{k}</text>')
        svg.append(f'<path d="M{left},{y(threshold):.2f}h{width}" stroke="#495555" stroke-dasharray="2 5"/>')
        for method, (color, dash) in STYLES.items():
            path, pen = [], "M"
            for row in rows:
                if row["method"] != method:
                    continue
                if row["status"] != "ok":
                    pen = "M"
                    continue
                val = float(row[metric])
                exp = max(lo, math.log10(val)) if val > 0 else lo
                path.append(f'{pen}{left+width*int(row["k"])/54:.2f},{y(exp):.2f}')
                pen = "L"
            svg.append(f'<path d="{" ".join(path)}" fill="none" stroke="{color}" stroke-width="2.1" stroke-dasharray="{dash}"/>')
        svg.append(f'<text x="{left+width/2}" y="431" text-anchor="middle" font-size="13">Exponent k,  μ = 2⁻ᵏ</text>')
    svg.append('<text x="37" y="467" font-size="13">Dotted guides mark registered thresholds. Values below each panel’s lower limit are drawn at the boundary.</text></g></svg>')
    output.write_text("\n".join(svg)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("svg", type=Path)
    args = parser.parse_args()
    with args.csv.open(newline="") as f:
        render(list(csv.DictReader(f)), args.svg)
