"""CLI for the Bowedge primary-rainbow experiment. Angles are in degrees."""
import argparse
import csv
import gzip
import json
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np
from calibration import evaluate, format_report
from optics import Acquisition, fold_shift, observe, reduction
from oracle import audit_peak


def save_rows(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def save_profile(path, x, y):
    opener = path.open("wb")
    with opener as raw:
        if path.suffix == ".gz":
            with gzip.GzipFile(fileobj=raw, mode="wb", filename="", mtime=0) as gz:
                np.savetxt(gz, np.column_stack((x,y)), delimiter=",", fmt="%.11g",
                           header="theta_deg,flux_per_deg", comments="")
        else:
            np.savetxt(raw, np.column_stack((x,y)), delimiter=",", fmt="%.11g",
                       header="theta_deg,flux_per_deg", comments="")


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False)+"\n")


def single(a, dest, assumed_sigma=None):
    x, y = observe(a)
    row = reduction(a, x, y, assumed_sigma)
    row["assumed_sigma_deg"] = a.sigma if assumed_sigma is None else assumed_sigma
    row["direct_integral_peak_deg"] = audit_peak(a.n, a.sigma, a.pixel, a.phase)
    gap = abs(row["peak_deg"] - row["direct_integral_peak_deg"])
    row.update(peak_discrepancy_deg=gap, peak_tolerance_deg=0.003,
               peak_check_passed=gap < 0.003)
    save_profile(dest / "profile.csv", x, y)
    write_json(dest / "inversion.json", row)
    return row


def sweep(dest):
    profiles = dest / "profiles"
    profiles.mkdir()
    primary, diagnostics = [], []
    for n in (1.30, 1.33, 1.36, 1.40):
        for sigma in (0.05, 0.15, 0.4, 0.8):
            a = Acquisition(n, sigma)
            peaks = []
            for level in range(3):
                x, y = observe(a, level)
                row = reduction(a, x, y)
                diagnostics.append(dict(level=level, **row))
                peaks.append(row["peak_deg"])
            save_profile(profiles / f"n{n:.2f}_sigma{sigma:.2f}.csv.gz", x, y)
            shifted = replace(a, phase=0.5)
            xs, ys = observe(shifted)
            phase_row = reduction(shifted, xs, ys)
            diagnostics.append(dict(level=2, **phase_row))
            ref = audit_peak(n, sigma, a.pixel, a.phase)
            primary.append(dict(**row, oracle_deg=ref,
                                oracle_difference_deg=peaks[-1]-ref,
                                grid_1_minus_0_deg=peaks[1]-peaks[0],
                                grid_2_minus_1_deg=peaks[2]-peaks[1],
                                phase_difference_deg=phase_row["peak_deg"]-peaks[2]))

    save_rows(dest / "conditions.csv", primary)
    save_rows(dest / "diagnostics.csv", diagnostics)
    med0, med1 = [float(np.median([r[k] for r in primary]))
                  for k in ("baseline_abs", "corrected_abs")]
    grid = max(abs(r["grid_2_minus_1_deg"]) for r in primary)
    oracle = max(abs(r["oracle_difference_deg"]) for r in primary)
    mass = max(abs(r["total_mass"]-1) for r in diagnostics)
    from optics import edge
    valid = grid < 0.01 and oracle < 0.003 and mass < 1e-8 and 41.9 < edge(4/3) < 42.1
    verdict = "证据不足" if not valid else ("在声明范围内获得支持" if med1/med0 <= .5 else "假设被反驳")
    summary = dict(cells=len(primary), unit_fold_shift=fold_shift(),
                   median_baseline_abs=med0, median_corrected_abs=med1, ratio=med1/med0,
                   max_grid_diff_deg=grid, max_oracle_diff_deg=oracle,
                   max_phase_diff_deg=max(abs(r["phase_difference_deg"]) for r in primary),
                   max_mass_error=mass, geometry_edge_water_deg=edge(4/3),
                   unimproved=[[r["n"],r["sigma_deg"]] for r in primary
                               if r["corrected_abs"] >= r["baseline_abs"]],
                   experimental_verdict=verdict)
    write_json(dest / "summary.json", summary)
    report(dest, primary, summary)
    return summary


def report(dest, rows, summary):
    lines = ["# 主虹角反演实验结果", "", f"实验结论：{summary['experimental_verdict']}。",
             "四种折射率与四种角响应构成固定的 16 格；每格等权。", "",
             "| n | σ (°) | 几何角 (°) | 观测峰 (°) | 向内偏移 (°) | 基线 n 误差 | 校正 n 误差 |",
             "|---:|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        shift = r["true_deg"] - r["peak_deg"]
        lines.append(f"| {r['n']:.2f} | {r['sigma_deg']:.2f} | {r['true_deg']:.5f} "
                     f"| {r['peak_deg']:.5f} | {shift:.5f} | {r['baseline_error']:+.6g} "
                     f"| {r['corrected_error']:+.6g} |")
    lines += ["", f"基线及校正的中位绝对误差分别为 {summary['median_baseline_abs']:.7g} "
              f"和 {summary['median_corrected_abs']:.7g}。比值 {summary['ratio']:.5f}。",
              f"未改善格数 {len(summary['unimproved'])}。半像素平移最大峰差 "
              f"{summary['max_phase_diff_deg']:.6g}°。", "",
              "谱线为相对反太阳点的每度通量。结果描述没有背景、衍射、光子噪声与偏振项的合成观测。"]
    (dest / "REPORT.md").write_text("\n".join(lines)+"\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    sim = commands.add_parser("simulate", help="one acquisition and inversion")
    sim.add_argument("--n", type=float, default=4/3)
    sim.add_argument("--sigma", type=float, default=0.4, help="Gaussian standard deviation (deg)")
    sim.add_argument("--assumed-sigma", type=float, help="Gaussian sigma used for inversion only (deg, 0..8)")
    sim.add_argument("--pixel", type=float, default=0.025, help="box width (deg)")
    sim.add_argument("--phase", type=float, default=0.0, help="pixel offset in pitch units")
    sim.add_argument("--seed", type=int, default=20261202)
    sens = commands.add_parser("sensitivity", help="explore assumed sigma errors on a saved sweep")
    sens.add_argument("--source", type=Path, default=Path(__file__).parent / "evidence/v1",
                      help="directory with the 16 registered profile files")
    for cmd in (sim, sens, commands.add_parser("sweep", help="run the preregistered experiment")):
        cmd.add_argument("--out", type=Path, required=True, help="new output directory")
    args = parser.parse_args()
    try:
        a = Acquisition(args.n, args.sigma, args.pixel, args.seed, args.phase) if args.command == "simulate" else None
        dest = args.out.resolve()
        if dest.exists():
            raise ValueError("output directory already exists; choose a fresh --out path")
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as stage:
            result_dir = Path(stage) / "result"
            result_dir.mkdir()
            if a is not None:
                value = single(a, result_dir, args.assumed_sigma)
            elif args.command == "sensitivity":
                cases, value = evaluate(args.source)
                save_rows(result_dir / "calibration-cells.csv", cases)
                save_rows(result_dir / "summary.csv", value)
                (result_dir / "REPORT.md").write_text(format_report(value))
            else:
                value = sweep(result_dir)
            result_dir.rename(dest)
        print(json.dumps(value, ensure_ascii=False, indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
