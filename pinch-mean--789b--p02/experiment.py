"""Reproduce the parameter sweep and export figures and face data."""
import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np

from exchanger import Case, case_run, read_segments

ROOT = Path(__file__).resolve().parent
RATIOS = (0.1, 0.25, 0.5, 0.7, 0.9, 0.99, 0.9999999999, 1.)
NTUS = (0.001, 0.01, 0.1, 0.5, 1., 2., 5., 10., 20., 50., 100.)


def write_rows(path, rows):
    rows = iter(rows)
    first = next(rows)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=first, lineterminator="\n")
        w.writeheader()
        w.writerow(first)
        w.writerows(rows)


def profile_rows(profile):
    return (dict(zip(profile, values)) for values in zip(*profile.values()))


def plots(out, rows, profiles):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import SymLogNorm

    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False,
                         "axes.spines.right": False, "font.size": 10})
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.4), sharey=True, layout="constrained")
    for ax, flow in zip(axes, ("parallel", "counter")):
        data = profiles[flow]
        x = data["area_fraction"]
        ax.fill_between(x, data["hot_C"], data["cold_C"], color="#e8f0ef")
        ax.plot(x, data["hot_C"], lw=2.8, color="#a23e22", label="Hot stream →")
        ax.plot(x, data["cold_C"], lw=2.8, color="#126f78",
                label="Cold stream " + ("→" if flow == "parallel" else "←"))
        ax.set(title=f"{flow.capitalize()} flow", xlabel="Fraction of area along hot flow",
               xlim=(0, 1), ylim=(15, 105))
        ax.legend(frameon=False)
        ax.grid(axis="y", alpha=.17)
    axes[0].set_ylabel("Fluid temperature (°C)")
    fig.suptitle("Same exchanger, different flow direction", fontsize=16)
    fig.savefig(out/"temperature.png", dpi=145)
    plt.close(fig)

    # The last two ratio points are indistinguishable at plot scale; keep both in CSV.
    shown = (0.1, 0.25, 0.5, 0.7, 0.9, 0.99, 1.)
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.6), sharey=True, layout="constrained")
    norm = SymLogNorm(linthresh=1, vmin=0, vmax=10000, base=10)
    for ax, flow in zip(axes, ("parallel", "counter")):
        values = {(r["NTU"], round(r["Cr"], 10)): r["am_error_pct"]
                  for r in rows if r["flow"] == flow and r["side_min"] == "hot"}
        data = [[max(0., values[(ntu, cr)]) for ntu in NTUS] for cr in shown]
        image = ax.imshow(data, aspect="auto", cmap="magma", norm=norm, origin="lower")
        ax.set(xticks=range(len(NTUS)), xticklabels=[f"{x:g}" for x in NTUS],
               yticks=range(len(shown)), yticklabels=[f"{x:g}" for x in shown],
               title=f"{flow.capitalize()} flow", xlabel="Number of transfer units (NTU)")
        ax.tick_params(axis="x", labelrotation=55)
    axes[0].set_ylabel("Capacity-rate ratio")
    bar = fig.colorbar(image, ax=axes, shrink=.87, ticks=[0,1,10,100,1000,10000])
    bar.ax.set_yticklabels(["0","1","10","100","1,000","10,000"])
    bar.set_label("Arithmetic-duty overestimate (%)")
    fig.suptitle("Where does the endpoint average fail?", fontsize=16)
    fig.savefig(out/"bias-map.png", dpi=145)
    plt.close(fig)


def study(out):
    out.mkdir(parents=True, exist_ok=True)
    rows, profiles = [], {}
    for flow in ("parallel", "counter"):
        for cr in RATIOS:
            for side in ("hot", "cold"):
                ch, cc = (700., 700./cr) if side == "hot" else (700./cr, 700.)
                for ntu in NTUS:
                    case = Case(flow, 100., 20., ch, cc, ((1., ntu*700),))
                    row, profile = case_run(case, 128)
                    rows.append(dict(side_min=side, **row))
                    if cr == .7 and ntu == 5 and side == "hot":
                        profiles[flow] = profile
                        write_rows(out/f"profile-{flow}.csv", profile_rows(profile))
    write_rows(out/"sweep.csv", rows)
    convergence = []
    for flow in ("parallel", "counter"):
        for n in (8, 16, 32, 64, 128, 256, 512):
            case = Case(flow, 100., 20., 700., 1000., ((1., 1400.),))
            row, _ = case_run(case, n)
            convergence.append(row)
    write_rows(out/"convergence.csv", convergence)
    zones = read_segments(ROOT/"examples/zones.csv")
    zone_case = Case("counter", 100., 20., 700., 1000., zones)
    zone_row, zone_profile = case_run(zone_case, 256)
    write_rows(out/"profile-zones.csv", profile_rows(zone_profile))
    write_rows(out/"zones.csv", [zone_row])
    plots(out, rows, profiles)
    print(json.dumps({"raw_cases": len(rows), "grid_target": 128, "max_abs_fv_error_over_Qmax":
          max(r["fv_error_fraction_of_Qmax"] for r in rows),
          "max_cell_residual_W": max(r["max_cell_residual_W"] for r in rows),
          "max_duty_closure_W": max(abs(r["Q_ntu_W"]-r["Q_lm_W"]) for r in rows)},
          indent=2))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    study_cmd = commands.add_parser("study", help="reproduce the sweep, profiles and plots")
    study_cmd.add_argument("--out", required=True, type=Path)
    case_cmd = commands.add_parser("case", help="compute one exchanger with your inputs")
    case_cmd.add_argument("--flow", choices=("parallel", "counter"), default="counter")
    case_cmd.add_argument("--hot-in", type=float, default=100., help="hot inlet in °C")
    case_cmd.add_argument("--cold-in", type=float, default=20., help="cold inlet in °C")
    case_cmd.add_argument("--ch", type=float, default=700., help="hot capacity rate in W/K")
    case_cmd.add_argument("--cc", type=float, default=1000., help="cold capacity rate in W/K")
    conductance = case_cmd.add_mutually_exclusive_group()
    conductance.add_argument("--ua", type=float, help="total conductance (W/K), default 3500")
    conductance.add_argument("--segments", type=Path, help="area and U for each segment, CSV")
    case_cmd.add_argument("--cells", type=int, default=128, help="target numerical grid size")
    case_cmd.add_argument("--profile", type=Path, help="save face temperatures to CSV")
    args = parser.parse_args(argv)
    try:
        if args.command == "study":
            study(args.out)
        else:
            segments = read_segments(args.segments) if args.segments else (
                (1., 3500. if args.ua is None else args.ua),)
            case = Case(args.flow, args.hot_in, args.cold_in, args.ch, args.cc, segments)
            summary, profile = case_run(case, args.cells)
            if args.profile:
                write_rows(args.profile, profile_rows(profile))
            print(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, OSError, OverflowError) as exc:
        parser.exit(2, f"Input/output error: {exc}\n")


if __name__ == "__main__":
    main()
