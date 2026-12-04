"""Plot the selected westbound, 192-cell Godunov reversal using the observation CSVs."""

import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MaxNLocator

POLICIES = ("matched_hold", "split")
NAMES = {"matched_hold": "Uniform hold", "split": "Event split", "exact": "Exact target"}
COLORS = {"matched_hold": "#256c86", "split": "#ad4c27", "exact": "#293c46"}
MARKERS = {"matched_hold": "s", "split": "o", "exact": "D"}


def selected(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return [r for r in csv.DictReader(handle)
                if (r["case"], r["n"], r["scheme"]) == ("west", "192", "godunov")
                and r["policy"] in POLICIES]


def draw(data, summary, output):
    metrics = {r["policy"]: r for r in selected(summary / "summary.csv") if r["threshold_offset"] == "0"}
    events = selected(data / "events.csv")
    # The panel illustrates a specific read in the complete registered sensor sample.
    tick, sensor = 8597, "1/32"
    samples = {r["policy"]: r for r in selected(data / "sensors.csv")
               if int(r["target_tick"]) == tick and r["sensor_x"] == sensor}
    threshold = float(metrics["split"]["threshold"])
    held = next(r for r in events if r["policy"] == "matched_hold" and int(r["target_tick"]) == tick)
    ref = metrics["split"]
    wait_max = max(int(r["max_latency_ticks"]) for r in metrics.values())
    matplotlib.rcParams.update({"svg.hashsalt": "FDEEP-003CD6C1-P01-R1",
                                "font.family": "DejaVu Sans", "font.size": 10,
                                "axes.spines.top": False, "axes.spines.right": False})
    fig, (trend, local) = plt.subplots(1, 2, figsize=(11.4, 5.45), gridspec_kw={"width_ratios": [1.27, 1]})
    fig.subplots_adjust(left=.09, right=.965, bottom=.28, top=.72, wspace=.43)
    fig.text(.065, .94, "Lower mean field error, one additional false alarm", fontsize=19, weight="bold")
    fig.text(.065, .875,
             f"Selected westbound shock  |  192 cells  |  Godunov flux  |  {ref['steps']} full-grid updates per policy",
             fontsize=11, color="#354851")

    for policy in POLICIES:
        rows = sorted((r for r in events if r["policy"] == policy), key=lambda r: int(r["target_tick"]))
        label = f"{NAMES[policy]}  (mean {1000 * float(metrics[policy]['mean_l1']):.3f})"
        trend.plot([int(r["target_tick"]) for r in rows], [1000 * float(r["l1"]) for r in rows],
                   color=COLORS[policy], lw=1.4, marker=MARKERS[policy], ms=4.5,
                   markeredgewidth=.65, markeredgecolor="white", label=label)
    trend.set_title("Full field at the 16 requested times", loc="left", fontsize=12, weight="bold", pad=12)
    trend.set(xlabel="Requested time (model-clock ticks)", ylabel=r"Field $L^1$ error ($\times 10^{-3}$)")
    trend.set_xlim(-400, 24400)
    trend.set_ylim(bottom=0)
    trend.xaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
    trend.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    trend.grid(axis="y", color="#dee4e6", lw=.8)
    trend.legend(frameon=False, loc="lower right", fontsize=9)
    trend.set_axisbelow(True)

    local.set_title(f"Sensor x = {sensor} at tick {tick:,}", loc="left", fontsize=12, weight="bold", pad=12)
    vals = {"matched_hold": float(samples["matched_hold"]["observed"]),
            "split": float(samples["split"]["observed"]), "exact": float(samples["split"]["exact"])}
    tracks = ("matched_hold", "exact", "split")
    local.axvline(threshold, color="#636f75", ls="--", lw=1.2)
    for y, policy in enumerate(tracks):
        value = vals[policy]
        local.scatter(value, y, marker=MARKERS[policy], s=65, color=COLORS[policy], zorder=3)
        local.annotate(f"{value:.5f}", (value, y), xytext=(0, 10), textcoords="offset points",
                       ha="center", color=COLORS[policy], fontsize=9)
    local.set_yticks(range(len(tracks)), [NAMES[p] for p in tracks])
    local.tick_params(axis="y", length=0, pad=6)
    local.set(xlim=(.6595, .701), ylim=(-.5, 2.7), xlabel="Cell-average density")
    local.set_xticks([.66, .67, .68, .69, .70])
    local.grid(axis="y", color="#e5eaec", lw=.8)
    local.set_axisbelow(True)
    local.spines["left"].set_visible(False)
    local.annotate(f"Alarm threshold {threshold:.4f}", xy=(threshold, 2.55),
                   xytext=(-6, 0), textcoords="offset points", ha="right", va="center",
                   color="#48555d", fontsize=9)
    caption = (
        f"Across {ref['reads']} sensor readings ({ref['exact_positive']} positive, {ref['exact_negative']} negative), "
        f"event splitting produced {ref['fp']} false positive. Uniform hold classified all readings correctly.\n"
        f"Both published all {ref['events']} readings per sensor at their requested times "
        f"(maximum wait {wait_max} model-clock ticks). At tick {tick:,}, the held state was "
        f"{held['age_ticks']} ticks old."
    )
    fig.text(.065, .065, caption, fontsize=9.2, color="#34474f", linespacing=1.55)
    fmt = output.suffix.lower().lstrip(".")
    metadata = {"Date": None} if fmt == "svg" else {}
    with output.open("xb") as stream:
        fig.savefig(stream, format=fmt, dpi=160, metadata=metadata)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="raw observation directory")
    parser.add_argument("--summary", type=Path, required=True, help="directory containing summary.csv")
    parser.add_argument("--output", type=Path, required=True, help="new SVG or PNG path")
    args = parser.parse_args()
    draw(args.data, args.summary, args.output)
