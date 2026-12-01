"""Reproduce the registered 18-case study and render plots from its CSV."""
import argparse
import csv
import math
from pathlib import Path

from conduction import Wall, errors, exact, finite_volume, frequency, lag_hours, one_capacity

LENGTHS = (0.06, 0.18, 0.36)
PERIODS = (6, 24, 168)
GRIDS = (4, 8, 16, 32, 64, 128)
BOUNDARIES = {"surface": (0., 0.), "air-film": (0.04, 0.13)}
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "evidence" / "v3"


def evaluate():
    for boundary, (ro, ri) in BOUNDARIES.items():
        for length in LENGTHS:
            w = Wall(length, outside_film=ro, inside_film=ri)
            for period in PERIODS:
                omega = frequency(period)
                ref = exact(w, omega)
                methods = [("continuum", "", ref, ""), ("2R1C", "", one_capacity(w, omega), "")]
                for n in GRIDS:
                    mesh = finite_volume(w, omega, n)
                    methods.append(("FV", n, mesh.indoor_flux, mesh.balance_residual))
                for name, cells, gain, residual in methods:
                    yield dict(
                        boundary=boundary, thickness_m=length, period_h=period, ro_m2K_W=ro, ri_m2K_W=ri,
                        k_W_mK=w.conductivity, capacity_J_m3K=w.capacity,
                        thermal_thickness=length * math.sqrt(omega * w.capacity / (2 * w.conductivity)),
                        method=name, cells=cells, real_gain=gain.real, imag_gain=gain.imag,
                        amplitude_W_m2K=abs(gain), decrement=abs(gain) / w.steady_gain,
                        lag_h=lag_hours(gain, period), **errors(gain, ref, period), balance=residual,
                    )


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path):
    with path.open(encoding="utf-8") as file:
        return [
            {key: val if key in ("method", "boundary") or val == "" else float(val)
             for key, val in row.items()} for row in csv.DictReader(file)
        ]


def case_rows(rows, length, period, boundary):
    return [r for r in rows if (r["thickness_m"], r["period_h"], r["boundary"]) == (length, period, boundary)]


def acceptable(row, amplitude_pct=10, phase_pct=2):
    return (abs(row["amplitude_error_pct"]) <= amplitude_pct
            and abs(row["lag_error_h"]) <= phase_pct / 100 * row["period_h"])


def assess(rows):
    bases = [r for r in rows if r["method"] == "2R1C"]
    fine = [r for r in rows if r["cells"] == max(GRIDS)]
    typical = [r for r in case_rows(rows, .18, 24, "air-film") if r["method"] == "FV"]
    tail = [math.log2(a["complex_error_pct"] / b["complex_error_pct"]) for a, b in zip(typical[-3:], typical[-2:])]
    failures = [r for r in fine if r["complex_error_pct"] >= 2 or abs(r["lag_error_h"]) >= 0.005 * r["period_h"]]
    balance = max(r["balance"] for r in rows if r["method"] == "FV")
    passed = sum(acceptable(r) for r in bases)
    lines = [
        f"Rows read back: {len(rows)}. Cases: {len(bases)}. FV rows: {len(rows) - 2 * len(bases)}.",
        f"128-cell maximum complex relative error: {max(r['complex_error_pct'] for r in fine):.6f}%.",
        f"128-cell maximum lag error / period: {100 * max(abs(r['lag_error_h']) / r['period_h'] for r in fine):.6f}%.",
        f"Fine-grid failures: {len(failures)}. Maximum energy-balance residual: {balance:.3e}.",
        f"Order for 0.18 m / 24 h / air films, 32→64 and 64→128: {tail[0]:.5f}, {tail[1]:.5f}.",
        f"2R1C cases within joint 10% amplitude and 2%-of-period peak tolerance: {passed} / {len(bases)}.",
    ]
    for r in failures:
        lines.append(f"Failed: {r['boundary']}, {r['thickness_m']} m, {r['period_h']} h.")
    ok = len(rows) == 144 and len(fine) == 18 and not failures and balance < 1e-8 and min(tail) > 1.8
    return "\n".join(lines) + "\n", ok


def plot(rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False,
                         "axes.spines.right": False, "axes.titlelocation": "left",
                         "axes.labelcolor": "#263e43", "text.color": "#182f34",
                         "xtick.color": "#40565a", "ytick.color": "#40565a",
                         "axes.edgecolor": "#a5b1ae", "savefig.facecolor": "#fbfaf5"})
    fig = plt.figure(figsize=(12.0, 8.5), facecolor="#fbfaf5")
    layout = fig.add_gridspec(2, 2, left=.085, right=.97, top=.836, bottom=.095,
                              hspace=.68, wspace=.32, height_ratios=[1.18, 1])
    fig.text(.085, .951, "When does the indoor heat flux peak?", fontsize=25, weight="bold")
    fig.text(.085, .907, "Periodic conduction in a synthetic masonry slab    /    outdoor amplitude 1 K    /    indoor temperature fixed",
             fontsize=11, color="#40565a")
    ax = fig.add_subplot(layout[0, :], facecolor="#fbfaf5")
    ax.set_title("Indoor heat flow over one day   ·   0.18 m wall with air films", fontsize=14, pad=10)
    t = np.linspace(0, 24, 481)
    sel = case_rows(rows, .18, 24, "air-film")
    for r, color, ls, mark in [(sel[0], "#146a69", "-", None), (sel[1], "#c15726", "--", None),
                               (sel[-1], "#183f70", "None", "o")]:
        q = complex(r["real_gain"], r["imag_gain"])
        waveform = np.real(q * np.exp(2j * np.pi * t / 24))
        name = r["method"] if r["method"] != "FV" else "128-cell grid"
        ax.plot(t, waveform, ls=ls, color=color, marker=mark, markevery=30, ms=4, linewidth=2.4,
                markerfacecolor="none", label=f"{name}   peak {r['lag_h']:.2f} h")
    ax.axhline(0, color="#abb7b2", lw=.7)
    ax.set(xlim=(0, 24), xlabel="Hours after outdoor maximum", ylabel="Inward heat flux (W/m²)",
           xticks=np.arange(0, 25, 3))
    ax.grid(axis="y", alpha=.18)
    ax.legend(loc="upper right", fontsize=9, frameon=True, facecolor="#fbfaf5")

    ax2 = fig.add_subplot(layout[1, 0], facecolor="#fbfaf5")
    ax2.set_title("Where a single heat capacity works", fontsize=13)
    for boundary, marker, color in [("surface", "s", "#146a69"), ("air-film", "o", "#c15726")]:
        selected = [r for r in rows if r["boundary"] == boundary and r["method"] == "2R1C"]
        # Plot the worse of the two normalized decision metrics.
        severity = [max(abs(r["amplitude_error_pct"]) / 10,
                        abs(r["lag_error_h"]) / (0.02 * r["period_h"])) for r in selected]
        ax2.scatter([r["thermal_thickness"] for r in selected], severity, color=color,
                    marker=marker, s=37, alpha=.83, label=boundary)
    ax2.axhline(1, ls="--", lw=1, color="#5a6664")
    ax2.set(xscale="log", yscale="log", xlabel="Wall thickness / penetration depth",
            ylabel="Error / allowed error  (pass ≤ 1)")
    ax2.legend(frameon=False, fontsize=9)
    ax2.grid(alpha=.18)

    ax3 = fig.add_subplot(layout[1, 1], facecolor="#fbfaf5")
    ax3.set_title("Grid refinement isolates spatial error", fontsize=13)
    for L, color in zip(LENGTHS, ["#73a8a1", "#146a69", "#c15726"]):
        sub = [r for r in case_rows(rows, L, 24, "air-film") if r["method"] == "FV"]
        ax3.loglog(GRIDS, [r["complex_error_pct"] for r in sub], marker=".", color=color, label=f"{L:.2f} m")
    ax3.set(xlabel="Cells across thickness", ylabel="Complex response error (%)", xticks=GRIDS)
    ax3.set_xticklabels([str(n) for n in GRIDS])
    ax3.legend(frameon=False, fontsize=9)
    ax3.grid(alpha=.18)
    fig.savefig(path, dpi=155)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=DEFAULT_OUTPUT)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / "responses.csv"
    write_csv(path, list(evaluate()))
    rows = read_csv(path)
    report, ok = assess(rows)
    (args.out / "acceptance.txt").write_text(report, encoding="utf-8")
    plot(rows, args.out / "wall-response.png")
    print(report, end="")
    if not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
