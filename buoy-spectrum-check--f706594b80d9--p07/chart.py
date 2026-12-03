"""Write a standalone, text-selectable per-band variance figure."""
from xml.sax.saxutils import escape


def render(bands, chart):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="542" viewBox="0 0 960 542" role="img" aria-labelledby="title desc">',
             '<title id="title">Wave variance by frequency band</title>',
             '<desc id="desc">Each bar is the contribution of one frequency band to wave variance.</desc>',
             '<rect width="960" height="542" fill="#faf9f3"/>',
             '<g font-family="DejaVu Sans, sans-serif" fill="#172f39">']

    def label(x, y, content, size=14, color="#172f39", weight="normal", anchor="start"):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" '
                     f'text-anchor="{anchor}">{escape(str(content))}</text>')

    label(56, 44, "NDBC   /   SPECTRAL AUDIT", 12, "#18645c", "bold")
    label(56, 92, "Wave variance by frequency band", 36, weight="bold")
    if chart is None:
        label(56, 150, "No spectrum with an available variance estimate exceeded a threshold.")
        return "\n".join(parts + ["</g></svg>\n"])
    _, row, energy = chart
    label(56, 126, f"Station {row['station']}     •     {row['spectrum_utc']}     •     bulk offset {row['bulk_minus_spectrum_s']:+g} s")
    names = {"dH_m": ("height", "m"), "dTp_s": ("peak period", "s"), "dTm02_s": ("mean period", "s")}
    flagged = []
    for field, (name, unit) in names.items():
        if "OVER_" + field in row["issues"].split("|"):
            flagged.append(f"{name} {row[field]:+.3f} {unit}")
    label(56, 157, "Outside tolerance   " + "   /   ".join(flagged), 14, "#a33f25")
    label(56, 199, "Contribution to m₀ (m²)", 14, weight="bold")
    left, right, top, bottom = 92, 907, 222, 378
    stride = (right-left) / len(bands)
    maximum = max(energy) or 1
    for tick in range(5):
        y = bottom - tick*(bottom-top)/4
        parts.append(f'<path d="M{left} {y} H{right}" stroke="#c8d3ce"/>')
        label(left-8, y+4, f"{maximum*tick/4:.3g}", 12, anchor="end")
    for i, (val, (freq, width)) in enumerate(zip(energy, bands)):
        x = left + stride*i+2
        height = val/maximum*(bottom-top)
        fill = "#b84b28" if val == maximum else "#237b74"
        tooltip = f"{freq:g} Hz, width {width:g} Hz, {val:.6g} m²"
        parts.append(f'<rect x="{x:.2f}" y="{bottom-height:.2f}" width="{stride-4:.2f}" '
                     f'height="{height:.2f}" fill="{fill}"><title>{tooltip}</title></rect>')
    for i in [0, 8, 13, 23, 33, 39, 45]:
        label(left+stride*(i+.5), 399, str(bands[i][0]), 12, anchor="middle")
    label(500, 425, "Band center (Hz)   ·   one column per NDBC band", 13, anchor="middle")
    parts.append('<path d="M56 450 H904" stroke="#a8bab4"/>')
    if sum(energy) > 0:
        idx = energy.index(maximum)
        label(56, 479, f"Largest contribution   {maximum:.4f} m² at {bands[idx][0]:g} Hz", 18, weight="bold")
    else:
        label(56, 479, "All measured bands have zero variance.", 18, weight="bold")
    label(56, 509, "Each bar equals density × published bandwidth. Hm0 uses the sum of all 46 bars.", 14)
    return "\n".join(parts + ["</g></svg>\n"])
