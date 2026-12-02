"""Regenerate exact quality sweep, joint masses and a vector workload figure."""
import csv
from pathlib import Path

from curtail import MODES, distribution, metrics

ROOT = Path(__file__).resolve().parent
TARGET = ROOT / "results"
COLORS = {"fixed": "#5a6270", "reject-only": "#aa4700", "accept-only": "#006a88", "both": "#5840a0"}


def plot(curves):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="440" viewBox="0 0 800 440" '
             'role="img" aria-labelledby="title desc"><title id="title">Finite-lot inspection workload</title>'
             '<desc id="desc">Four plans compared across every defect count for N=40, n=15, c=2.</desc>'
             '<rect width="800" height="440" fill="white"/><g font-family="sans-serif" fill="#16293a">',
             '<text x="66" y="37" font-size="24" font-weight="bold">Inspection workload by lot quality</text>',
             '<text x="66" y="63" font-size="15">N = 40 · sample cap = 15 · accept up to 2 defectives</text>']
    x = lambda d: 70 + d * 17
    y = lambda asn: 348 - float(asn) * 16
    parts.append('<text x="70" y="92" font-size="13">Mean items inspected</text>')
    for tick in range(0, 16, 3):
        pos = y(tick)
        parts += [f'<path d="M70 {pos}h680" stroke="#dce0e2"/>',
                  f'<text x="58" y="{pos + 4}" text-anchor="end">{tick}</text>']
    for tick in range(0, 41, 5):
        parts.append(f'<text x="{x(tick)}" y="370" text-anchor="middle">{tick}</text>')
    parts.append('<text x="410" y="391" text-anchor="middle">Defective items in lot (D)</text>')
    for i, mode in enumerate(MODES):
        coords = " ".join(f"{x(d)},{y(a):.4f}" for d, a in enumerate(curves[mode]))
        dash = ['8 4', '', '3 4', ''][i]
        style = f' stroke-dasharray="{dash}"' if dash else ''
        parts.append(f'<polyline points="{coords}" fill="none" stroke="{COLORS[mode]}" stroke-width="3"{style}/>')
        key_x = 79 + 170 * i
        parts.append(f'<path d="M{key_x} 416h26" stroke="{COLORS[mode]}" stroke-width="3"{style}/>'
                     f'<text x="{key_x + 33}" y="421" font-size="15">{mode}</text>')
    parts.append('</g></svg>')
    (ROOT / "preview.svg").write_text("\n".join(parts) + "\n", encoding="utf-8")


def main():
    TARGET.mkdir(exist_ok=True)
    curves = {m: [] for m in MODES}
    with (TARGET / "quality.csv").open("w", newline="") as q, (TARGET / "stops.csv").open("w", newline="") as s:
        summary = csv.writer(q, lineterminator="\n")
        stops = csv.writer(s, lineterminator="\n")
        summary.writerow(["N", "D", "n", "c", "mode", "p_accept", "p_reject", "mean_inspected", "mean_saved", "p_early"])
        stops.writerow(["N", "D", "n", "c", "mode", "t", "decision", "joint_probability"])
        for d in range(41):
            for mode in MODES:
                pmf = distribution(40, d, 15, 2, mode)
                stats = metrics(pmf, 15)
                summary.writerow([40, d, 15, 2, mode, *stats.values()])
                for (t, out), w in sorted(pmf.items()):
                    stops.writerow([40, d, 15, 2, mode, t, out, w])
                curves[mode].append(stats["mean_inspected"])
    plot(curves)


if __name__ == "__main__":
    main()
