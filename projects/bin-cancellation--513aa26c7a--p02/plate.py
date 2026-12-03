"""Render a standalone, vector reliability plot; all points share a unit square."""
from html import escape


def svg_plate(strata, bins, scores):
    side, x0, y0 = 348, 67, 435
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="520" viewBox="0 0 800 520" role="img" aria-labelledby="title desc">',
           '<title id="title">Reliability and within-bin cancellation</title>',
           '<desc id="desc">Circles show observed rates at unique forecasts. Diamonds show pooled bins. Dashed line marks perfect calibration.</desc>',
           '<rect width="800" height="520" fill="#fbfaf6"/>',
           '<style>text{font-family:DejaVu Sans,sans-serif;fill:#1d3035}.muted{fill:#465d63}.grid{stroke:#d8dfdc}</style>']

    def line(x1, y1, x2, y2, style):
        out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" {style}/>')

    def txt(x, y, value, size=14, attr=""):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" {attr}>{escape(str(value))}</text>')

    def coords(p, rate):
        return x0+float(p)*side, y0-float(rate)*side

    txt(27, 41, "Reliability by forecast probability", 27, 'font-weight="bold"')
    txt(27, 66, f"Observed frequencies  /  {scores['n']} forecasts  /  {len(strata)} distinct probabilities", 14, 'class="muted"')
    for i in range(6):
        t = i/5
        x, y = coords(t, t)
        line(x, y0-side, x, y0, 'class="grid"')
        line(x0, y, x0+side, y, 'class="grid"')
        txt(x, y0+22, f"{t:.1f}", 12, 'text-anchor="middle"')
        txt(x0-9, y+4, f"{t:.1f}", 12, 'text-anchor="end"')
    line(x0, y0, x0+side, y0-side, 'stroke="#738586" stroke-dasharray="5 4"')
    txt(236, 485, "Forecast probability", 14, 'text-anchor="middle"')
    txt(22, 267, "Observed rate", 14, 'transform="rotate(-90 22 267)" text-anchor="middle"')
    for r in strata:
        x, y = coords(r["p"], r["events"]/r["n"])
        _, diag = coords(r["p"], r["p"])
        line(x, y, x, diag, 'stroke="#b46334" stroke-width="1.4" opacity=".65"')
        out.append(f'<circle cx="{x}" cy="{y}" r="7" fill="#fbfaf6" stroke="#a44b19" stroke-width="2"><title>p={r["p"]}, events={r["events"]}/{r["n"]}</title></circle>')
    for b in bins:
        if not b["n"]:
            continue
        x, y = coords(b["p_mean"], b["rate"])
        out.append(f'<path d="M{x} {y-6}l6 6 -6 6 -6 -6z" fill="#006b70" stroke="#fff"><title>Bin {b["index"]}, n={b["n"]}, cancelled={b["cancelled"]}</title></path>')
    out.append('<circle cx="469" cy="111" r="5" fill="none" stroke="#a44b19" stroke-width="2"/>')
    txt(487, 116, "Distinct probability")
    out.append('<path d="M469 135l6 6 -6 6 -6 -6z" fill="#006b70"/>')
    txt(487, 146, "Pooled bin")
    for y, key, label in [(205,"fine","Distinct-probability ECE"),(269,"coarse","Binned ECE"),(333,"cancelled","Cancelled inside bins"),(397,"brier","Original Brier score")]:
        txt(461, y, label, 14, 'class="muted"')
        txt(461, y+31, f'{float(scores[key]):.4f}', 26, 'font-weight="bold"')
    occupied = sum(b["n"] > 0 for b in bins)
    affected = sum(b["cancelled"] > 0 for b in bins)
    txt(461, 465, f"Bins with cancellation   {affected} / {occupied} occupied", 14)
    txt(461, 488, f"Total bins   {len(bins)}", 14, 'class="muted"')
    out.append('</svg>')
    return '\n'.join(out)
