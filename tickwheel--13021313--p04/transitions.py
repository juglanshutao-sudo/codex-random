"""Exploratory replay of switch workloads in consecutive 128-hold blocks."""
from math import ceil, log2
from statistics import median

from queues import Calendar, Work


class AuditCalendar(Calendar):
    """Account for maintenance inside the production calendar's rebuild."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.rebin_comparisons = 0

    def _rebin(self, width):
        before = self.work.comparisons
        super()._rebin(width)
        self.rebin_comparisons += self.work.comparisons - before


def observe(queue, engine, initial, delays, expected, case):
    """Continue one live replay across boundaries; compare each pop and drain."""
    n = len(initial)
    blocks = []
    edges = sorted({*range(0, len(delays), 128), len(delays) // 4, 3 * len(delays) // 4, len(delays)})
    for start, stop in zip(edges, edges[1:]):
        width_before = getattr(queue, "width", "")
        rebin_before = getattr(queue, "rebin_comparisons", 0)
        work = Work()
        queue.work = work
        for i in range(start, stop):
            key = queue.pop()
            if key != expected[i]:
                raise ValueError(f"phase replay diverged on {case}, {engine}, hold {i}")
            queue.push((key[0] + delays[i], n + i))
        if stop <= len(delays) // 4:
            phase = "initial"
        elif start >= 3 * len(delays) // 4:
            phase = "recovery"
        else:
            phase = "broad"
        blocks.append(dict(**case, engine=engine, phase=phase, start=start, stop=stop,
                           width_before=width_before, width_after=getattr(queue, "width", ""),
                           probes=work.probes, comparisons=work.comparisons,
                           fallback_pops=work.fallback_pops, migrations=work.migrations,
                           rebuilds=work.rebuilds, rebin_slot_scans=n * work.rebuilds,
                           rebin_comparisons=getattr(queue, "rebin_comparisons", 0) - rebin_before))
    # The audit subclass measures comparisons during the final drain too, but
    # totals already captured above reflect only holds.
    for i in range(n):
        if queue.pop() != expected[len(delays) + i]:
            raise ValueError(f"phase replay drain diverged on {case}, {engine}, event {i}")
    return blocks


def phase_report(blocks, output):
    cases = sorted({(r["n"], r["seed"]) for r in blocks})
    phases = ("initial", "broad", "recovery")
    engines = ("heap", "fixed-1", "fixed-8", "fixed-64", "adaptive-8")
    lines = ["# How the width responds to a switch", "",
             "Exploratory replay of the same switch tapes. Each row of [epochs.csv](epochs.csv) "
             "retains one uninterrupted 128-hold block for one population, seed and queue. "
             "The phase label describes the delays being inserted. Departures can still come "
             "from an older distribution, especially just after a switch.", "",
             "![Adaptive bin widths by completed hold](widths.svg)", "",
             "## Transition lag and maintenance", "",
             "Lag counts completed holds from the insertion-law change through the first actual "
             "width increase (broad phase) or decrease (recovery). It measures the first response "
             "in the expected direction. Queue state carries across phases. A dash means the "
             "directional change was not observed in that phase.", "",
             "| N | Seed | Broad lag | Recovery lag | Rebuilds | Nodes moved | Old slots scanned | Rebin key comparisons |",
             "|---:|---:|---:|---:|---:|---:|---:|---:|"]
    summaries = {}
    for n, seed in cases:
        for engine in engines:
            rows = [r for r in blocks if (r["n"], r["seed"], r["engine"]) == (n, seed, engine)]
            for phase in phases:
                values = [r for r in rows if r["phase"] == phase]
                holds = sum(r["stop"] - r["start"] for r in values)
                summaries[n, seed, engine, phase] = {
                    f: sum(r[f] for r in values) / holds for f in (
                        "probes", "comparisons", "migrations", "rebin_comparisons")}
        rows = [r for r in blocks if (r["n"], r["seed"], r["engine"]) == (n, seed, "adaptive-8")]
        lags = []
        for phase in ("broad", "recovery"):
            phase_rows = [r for r in rows if r["phase"] == phase]
            boundary = phase_rows[0]["start"]
            sign = 1 if phase == "broad" else -1
            match = next((r["stop"] - boundary for r in phase_rows
                          if sign * (r["width_after"] - r["width_before"]) > 0), "—")
            lags.append(match)
        metrics = [sum(r[f] for r in rows) for f in ("rebuilds", "migrations", "rebin_slot_scans", "rebin_comparisons")]
        lines.append("| " + " | ".join(map(str, (n, seed, *lags, *metrics))) + " |")
    lines += ["", "Each old physical bin is visited once on each rebuild. A rebuild moves all "
              "N−1 pending nodes between the hold's pop and replacement push. The rebin comparison "
              "column is a subset of all key comparisons. Wall-clock measurement uses the ordinary "
              "queue in a separate run. No timing is attributed to individual phases.", "",
              "## What each phase costs", "",
              "Medians across the matched population–seed cases. Within a case, sum work and "
              "divide by the number of holds in that phase.", "",
              "| Phase | Queue | Probes/hold | Comparisons/hold | Migrations/hold |",
              "|---|---|---:|---:|---:|"]
    for phase in phases:
        for engine in engines:
            records = [summaries[n, seed, engine, phase] for n, seed in cases]
            obs = [f"{median(r[f] for r in records):.2f}" for f in ("probes", "comparisons", "migrations")]
            if engine == "heap":
                obs[0] = "—"
            lines.append("| " + " | ".join([phase, engine, *obs]) + " |")
    lines += ["", "## Matched fixed-width counterexamples", "",
              "Each count compares adaptive to a fixed calendar on precisely the same case and phase. "
              "The last column counts cases with a strictly higher adaptive comparison count. "
              "It includes all comparisons made while rebuilding.", "",
              "| Phase | Fixed width | Adaptive has more probes | Equal probes | Adaptive has more comparisons |",
              "|---|---:|---:|---:|---:|"]
    for phase in phases:
        for width in (1, 8, 64):
            pairs = [(summaries[n, seed, "adaptive-8", phase], summaries[n, seed, f"fixed-{width}", phase])
                     for n, seed in cases]
            worse = sum(a["probes"] > b["probes"] for a, b in pairs)
            equal = sum(a["probes"] == b["probes"] for a, b in pairs)
            cmp_worse = sum(a["comparisons"] > b["comparisons"] for a, b in pairs)
            lines.append(f"| {phase} | {width} | {worse}/{len(pairs)} | {equal}/{len(pairs)} | {cmp_worse}/{len(pairs)} |")
    (output / "transitions.md").write_text("\n".join(lines) + "\n")


def width_plot(blocks, output):
    """Step plot with shared log2 scale and insertion-phase boundaries."""
    rows = [r for r in blocks if r["engine"] == "adaptive-8"]
    cases = sorted({(r["n"], r["seed"]) for r in rows})
    holds = rows[0]["holds"]
    ceiling = max(1, ceil(log2(max(r["width_after"] for r in rows) + 1)))
    left, right = 144, 710
    def x(step):
        return left + (right - left) * step / holds

    height = 110 + 64 * len(cases)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 740 {height}" width="740" height="{height}" role="img" aria-labelledby="wt wd">',
           '<title id="wt">How long bin width takes to respond</title>',
           '<desc id="wd">One live adaptive calendar per population and seed, on a shared logarithmic width scale. The shaded band marks the broad-delay input phase.</desc>',
           '<style>text{font:13px system-ui,sans-serif;fill:#172e35}.h{font-size:20px;font-weight:bold}.tiny{font-size:11px}</style>',
           f'<rect width="740" height="{height}" fill="#fbfaf5"/>',
           '<text class="h" x="18" y="28">When does the adaptive calendar change width?</text>',
           '<text x="18" y="48">Absolute width in ticks · logarithmic vertical scale, shared by all traces</text>',
           f'<rect x="{x(holds/4)}" y="72" width="{(right-left)/2}" height="{64*len(cases)-1}" fill="#e3f2ee"/>']
    for fraction, label in ((1/8, "Initial"), (1/2, "Broad delays"), (7/8, "Recovery")):
        svg.append(f'<text x="{x(fraction * holds)}" y="68" text-anchor="middle">{label}</text>')
    for j, (n, seed) in enumerate(cases):
        baseline = 121 + j * 64
        def y(width):
            return baseline - 40 * log2(width) / ceiling
        cell = [r for r in rows if (r["n"], r["seed"]) == (n, seed)]
        path = f'M{left:.1f},{y(cell[0]["width_before"]):.1f}'
        for r in cell:
            path += f' H{x(r["stop"]):.1f} V{y(r["width_after"]):.1f}'
        svg.extend([f'<text x="12" y="{baseline-15}">N={n} · seed {seed}</text>',
                    f'<text class="tiny" text-anchor="end" x="{left-5}" y="{baseline+3}">1</text>',
                    f'<text class="tiny" text-anchor="end" x="{left-5}" y="{baseline-37}">{2**ceiling}</text>',
                    f'<path d="M{left} {baseline} H{right}" stroke="#bccdc9"/>',
                    f'<path d="{path}" fill="none" stroke="#15756f" stroke-width="2"/>'])
    for step in (0, holds//4, 3*holds//4, holds):
        svg.append(f'<text class="tiny" x="{x(step)}" y="{height-23}" text-anchor="middle">{step}</text>')
    svg.append(f'<text x="{(left+right)/2}" y="{height-6}" text-anchor="middle">Completed holds</text>')
    (output / "widths.svg").write_text("\n".join(svg + ["</svg>", ""]))
