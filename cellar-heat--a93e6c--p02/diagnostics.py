"""Tolerance sensitivity and phase tracking with an independent diffusion-mode product."""
import argparse
import csv
import math
from pathlib import Path

from conduction import Wall, exact, frequency, lag_hours, one_capacity
from study import DEFAULT_OUTPUT, acceptable, read_csv, write_csv


def modal_roots(wall, count):
    """Positive dimensionless eigenvalues u=mu*L with homogeneous film boundaries."""
    a = wall.outside_film / wall.resistance
    b = wall.inside_film / wall.resistance
    roots = []
    for n in range(1, count + 1):
        lo, hi = (n - 1) * math.pi, n * math.pi
        # u + atan(a*u) + atan(b*u) increases strictly from 0 to infinity.
        for _ in range(48):
            mid = (lo + hi) / 2
            if mid + math.atan(a * mid) + math.atan(b * mid) < n * math.pi:
                lo = mid
            else:
                hi = mid
        roots.append((lo + hi) / 2)
    return roots


def modal_bounds(wall, omega, roots):
    """Bracket accumulated delay angle (radians) and log(U/|H|); see method.md."""
    n = len(roots)
    beta = omega * wall.capacity * wall.thickness * wall.resistance
    terms = [beta / (u * u) for u in roots]
    delay = math.fsum(math.atan(t) for t in terms)
    log_decay = math.fsum(.5 * math.log1p(t * t) for t in terms)
    scale = beta / math.pi**2
    low = max(0., scale / (n + 1) - scale**3 / (15 * (n - 1)**5))
    high = scale / (n - 1)
    log_tail = scale**2 / (6 * (n - 1)**3)
    return delay + low, delay + high, log_decay, log_decay + log_tail


def sensitivities(rows):
    bases = [r for r in rows if r["method"] == "2R1C"]
    for amp in (5, 10, 11, 15, 20):
        for phase in (1, 2, 2.5, 3, 4):
            passes = [r for r in bases if acceptable(r, amp, phase)]
            yield dict(amplitude_limit_pct=amp, phase_limit_pct_period=phase,
                       amplitude_pass=sum(abs(r["amplitude_error_pct"]) <= amp for r in bases),
                       phase_pass=sum(abs(r["lag_error_h"]) <= phase / 100 * r["period_h"] for r in bases),
                       joint_pass=len(passes), total=len(bases),
                       cases=" | ".join(f"{r['boundary']}/{r['thickness_m']:g}m/{r['period_h']:g}h" for r in passes))


def phase_sweep():
    w = Wall(thickness=.36)
    roots = modal_roots(w, 1024)
    # Begin near DC to follow the continuous branch unambiguously.
    periods = sorted({2400 * (.5 / 2400)**(i / 160) for i in range(161)} | {6, 24, 168}, reverse=True)
    previous = 0.
    for period in periods:
        om = frequency(period)
        signal = exact(w, om)
        principal = lag_hours(signal, period) / period
        cycles = principal + round(previous - principal)
        previous = cycles
        low, high, decay_min, decay_max = modal_bounds(w, om, roots)
        angle = math.tau * cycles
        attenuation = math.log(w.steady_gain / abs(signal))
        # Bounds are truncation-only. Allow double precision at the final comparison.
        if not (low - 1e-11 <= angle <= high + 1e-11 and
                decay_min - 1e-11 <= attenuation <= decay_max + 1e-11):
            raise ArithmeticError(f"Modal product failed independent verification at {period:g} h")
        yield dict(period_h=period, peak_within_cycle_h=principal * period,
                   folded_cycles=principal, continued_cycles=cycles,
                   whole_cycles=round(cycles - principal), phase_lo_rad=low, phase_hi_rad=high,
                   log_decay_lo=decay_min, log_decay_hi=decay_max, log_decay=attenuation,
                   reference_W_m2K=abs(signal), single_W_m2K=abs(one_capacity(w, om)),
                   modal_terms=len(roots))


def plot(sweep, sensitivity, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 5.6), gridspec_kw={"width_ratios": [1.05, 1]})
    fig.subplots_adjust(left=.075, right=.96, top=.80, bottom=.17, wspace=.38)
    fig.patch.set_facecolor("#fbfaf5")
    for ax in (a, b):
        ax.set_facecolor("#fbfaf5")
        ax.spines[["top", "right"]].set_visible(False)
    fig.text(.075, .915, "What changes the verdict?", fontsize=23, weight="bold", color="#193c40")
    a.set_title("Phase across a frequency sweep", loc="left", fontsize=13)
    periods = [float(r["period_h"]) for r in sweep]
    a.semilogx(periods, [float(r["continued_cycles"]) for r in sweep], color="#186e6b", lw=2,
               label="Continuous phase lag")
    a.scatter(periods, [float(r["folded_cycles"]) for r in sweep], color="#b6532a", s=6,
              label="Peak within one cycle")
    a.invert_xaxis()
    a.set(xlabel="Outdoor period (h), from slow to fast", ylabel="Phase lag (cycles)")
    a.legend(frameon=False, fontsize=9)
    a.grid(axis="y", alpha=.22)
    b.set_title("2R1C cases passing both limits", loc="left", fontsize=13)
    amps = sorted({float(r["amplitude_limit_pct"]) for r in sensitivity})
    phases = sorted({float(r["phase_limit_pct_period"]) for r in sensitivity})
    data = np.empty((len(amps), len(phases)))
    for row in sensitivity:
        i = amps.index(float(row["amplitude_limit_pct"]))
        j = phases.index(float(row["phase_limit_pct_period"]))
        data[i, j] = int(row["joint_pass"])
    b.imshow(data, cmap="GnBu", vmin=4, vmax=12, aspect="auto")
    for i, j in np.ndindex(data.shape):
        b.text(j, i, str(int(data[i, j])), ha="center", va="center", fontsize=14,
               color="white" if data[i, j] >= 9 else "#12393b")
    b.add_patch(plt.Rectangle((phases.index(2) - .47, amps.index(10) - .47), .94, .94,
                              fill=False, edgecolor="#bb552a", linewidth=2))
    b.set(xticks=range(len(phases)), xticklabels=[f"{v:g}" for v in phases],
          yticks=range(len(amps)), yticklabels=[f"{v:g}" for v in amps],
          xlabel="Allowed peak shift (% of period)", ylabel="Allowed amplitude error (%)")
    fig.text(.075, .045, "Left: 36 cm, air films, 164 periods.    Right: all 18 design cases; outlined cell is the teaching threshold.",
             fontsize=9, color="#355456")
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=DEFAULT_OUTPUT)
    args = p.parse_args()
    rows = read_csv(args.out / "responses.csv")
    cases = list(sensitivities(rows))
    sweep = list(phase_sweep())
    write_csv(args.out / "thresholds.csv", cases)
    write_csv(args.out / "phase-sweep.csv", sweep)
    with (args.out / "thresholds.csv").open() as f:
        cases = list(csv.DictReader(f))
    with (args.out / "phase-sweep.csv").open() as f:
        sweep = list(csv.DictReader(f))
    plot(sweep, cases, args.out / "phase-and-thresholds.png")
    last = sweep[-1]
    width = max(float(r["phase_hi_rad"]) - float(r["phase_lo_rad"]) for r in sweep)
    decay_width = max(float(r["log_decay_hi"]) - float(r["log_decay_lo"]) for r in sweep)
    summary = (f"Read back {len(cases)} teaching thresholds and {len(sweep)} frequency samples.\n"
               f"Modal product: 1024 eigenvalues; max phase interval width {width:.6g} rad; "
               f"max log-attenuation interval width {decay_width:.6g}.\n"
               f"Shortest period {float(last['period_h']):g} h: folded {float(last['folded_cycles']):.6f} cycles, "
               f"continued {float(last['continued_cycles']):.6f} cycles.\n")
    print(summary, end="")
    (args.out / "diagnostics.txt").write_text(summary)


if __name__ == "__main__":
    main()
