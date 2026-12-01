"""Text and SVG views derived from complete case-level raw samples."""
from statistics import median

from tickwheel import ENGINES, WORKLOADS


def report(counts, timings, output):
    keyed = {(r["profile"], r["n"], r["seed"], r["engine"]): r for r in counts}
    switch = [r for r in counts if r["profile"] == "switch" and r["engine"] == "adaptive-8"]
    gains = []
    case_table = []
    for r in switch:
        fixed = keyed[("switch", r["n"], r["seed"], "fixed-8")]
        ratio = r["probes"] / fixed["probes"]
        gains.append(ratio)
        case_table.append(f'| {r["n"]} | {r["seed"]} | {fixed["probes"]/r["holds"]:.2f} | '
                          f'{r["probes"]/r["holds"]:.2f} | {ratio:.3f} |')
    full = len(switch) == 6 and all(r["holds"] == 3072 for r in switch)
    if not full:
        verdict = "Demonstration subset. The preregistered full-matrix verdict requires all six switch cases."
    elif all(g < 1 for g in gains):
        verdict = "Supported within the six specified switch traces."
    else:
        verdict = "Refuted within the specified switch traces."
    lines = ["# Tickwheel measurements", "", verdict, "",
             "Every measured implementation matched every oracle event, including the final drain. The switch table spans the entire hold loop: initial, broad-delay and recovery phases.",
             "", "| Population | Seed | Fixed-8 probes/hold | Adaptive probes/hold | Adaptive / fixed |",
             "|---:|---:|---:|---:|---:|", *case_table,
             "", "## Work and observed elapsed time", "",
             "Cell values are medians across population–seed cases for each workload. "
             "First take the median of repeated elapsed times within each case. "
             "Times depend on this Python process and machine. Counts exclude prefill and final drain.", "",
             "| Tape | Queue | Bucket probes/hold | Key comparisons/hold | Migrations/hold | ns/hold |",
             "|---|---|---:|---:|---:|---:|"]
    for profile in WORKLOADS:
        for engine in ENGINES:
            cells = [r for r in counts if r["profile"] == profile and r["engine"] == engine]
            clocks = []
            for r in cells:
                elapsed = [x["elapsed_ns"] / x["holds"] for x in timings
                           if all(r[k] == x[k] for k in ("profile", "engine", "n", "seed"))]
                clocks.append(median(elapsed))
            def per_hold(field):
                return median(r[field] / r["holds"] for r in cells)
            probe = "—" if engine == "heap" else f'{per_hold("probes"):.2f}'
            lines.append(f'| {profile} | {engine} | {probe} | {per_hold("comparisons"):.2f} | '
                         f'{per_hold("migrations"):.2f} | {median(clocks):.0f} |')
    lines.extend(["", "See [phase-resolved exploratory results](transitions.md) for matched controls, response lag, and rebuild costs.", "", "The heap performs pair comparisons without visiting calendar buckets. "
                  "Migration counts measure moved live nodes. Each rebin also allocates two bin arrays "
                  "and traverses the old bin array. Counters have different units and are never added. "
                  "Raw CSVs record input and output digests, width after each 128 departures, each timing repetition and measurement order. The deterministic oracle replays both the hold stream and complete final drain. Wall times include rebuilds but exclude setup, verification and drain.", ""])
    (output / "results.md").write_text("\n".join(lines))
    ratio_plot(switch, gains, output / "switch.svg")


def ratio_plot(switch, gains, path):
    height = 112 + 40 * len(switch)
    scale = 325 / max([1] + gains)
    start = 191
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="650" height="{height}" viewBox="0 0 650 {height}" role="img" aria-labelledby="title desc">',
           '<title id="title">Calendar bucket probes across all three phases</title>',
           '<desc id="desc">Bars include initial, broad-delay and recovery holds. Each ratio divides adaptive probes by fixed-width-eight probes. The dashed line marks equal probes.</desc>',
           '<style>text{font:14px system-ui,sans-serif;fill:#1c2935}.heading{font-size:21px;font-weight:650}.note{font-size:12px;fill:#40515e}</style>',
           f'<rect width="650" height="{height}" fill="#fbfaf5"/>',
           '<text class="heading" x="20" y="32">Bucket visits across the full switch trace</text>',
           '<text class="note" x="20" y="56">Initial + broad-delay + recovery holds · adaptive / fixed-width 8 · dashed line = equal probes</text>',
           f'<path d="M{start+scale:.1f} 74 V{height-13}" stroke="#547376" stroke-dasharray="3 3"/>']
    for i, (r, frac) in enumerate(zip(switch, gains)):
        top = 81 + i * 40
        width = frac * scale
        svg += [f'<text x="20" y="{top+13}">N={r["n"]} · seed {r["seed"]}</text>',
                f'<rect x="{start}" y="{top}" width="{width:.2f}" height="16" fill="#12796e"/>',
                f'<text x="{start+width+7:.1f}" y="{top+13}">{frac:.3f}</text>']
    path.write_text("\n".join(svg + ["</svg>", ""]))
