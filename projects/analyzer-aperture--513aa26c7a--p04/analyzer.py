"""检偏角度台 — fit measured intensities or compare two four-exposure plans."""
import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from polarimetry import Design, mean_se, trial_metrics, true_state


def json_text(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def read_exposures(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != ["angle_deg", "intensity"]:
            raise ValueError("expected CSV header angle_deg,intensity")
        rows = list(reader)
    if len(rows) != 4 or any(None in row or None in row.values() for row in rows):
        raise ValueError("expected four rows with two fields each")
    return [float(row["angle_deg"]) for row in rows], [float(row["intensity"]) for row in rows]


def write_exposures(path, angles, values):
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["angle_deg", "intensity"])
        writer.writerows(zip(angles, values))


def experiment(opts, directory):
    if opts.trials < 2 or opts.seed < 0:
        raise ValueError("trials must be at least two and seed must be nonnegative")
    plans = dict(A=Design.make(opts.angles_a, opts.sigma), B=Design.make(opts.angles_b, opts.sigma))
    truths = [true_state(opts.s0, opts.degree, direction) for direction in opts.axes]
    rng = np.random.Generator(np.random.PCG64(opts.seed))
    report = dict(schema=1, s0=opts.s0, degree=opts.degree, sigma=opts.sigma, trials=opts.trials,
                  seed=opts.seed, generator="PCG64", numpy_version=np.__version__,
                  designs={k: v.describe() for k, v in plans.items()}, cases=[])
    with (directory / "noise.csv").open("w", newline="", encoding="utf-8") as out:
        raw = csv.writer(out)
        raw.writerow(["case", "trial", "epsilon1", "epsilon2", "epsilon3", "epsilon4"])
        for index, (direction, truth) in enumerate(zip(opts.axes, truths)):
            noise = rng.normal(0, opts.sigma, (opts.trials, 4))
            raw.writerows((index, trial, *row) for trial, row in enumerate(noise))
            case = dict(axis_input_deg=direction, true_stokes=truth.tolist(), plans={}, paired_B_minus_A=None)
            losses = []
            for name, design in plans.items():
                noiseless = design.matrix @ truth
                readings = noiseless + noise
                stats, loss = trial_metrics(design, readings, truth, direction % 180.0)
                case["plans"][name] = dict(noiseless_intensities=noiseless.tolist(), statistics=stats,
                                           first_trial=design.fit(readings[0]))
                losses.append(loss)
                if index == 0:
                    write_exposures(directory / f"first_{name}.csv", design.angles, readings[0])
            if all(loss is not None for loss in losses):
                case["paired_B_minus_A"] = mean_se(losses[1] - losses[0])
            report["cases"].append(case)
    (directory / "report.json").write_text(json_text(report), encoding="utf-8")
    return report


def print_summary(report):
    print("方位(°)    A 分量均方误差    B 分量均方误差    配对差 B−A ± MC标准误")
    for case in report["cases"]:
        row = [f"{case['axis_input_deg']:7.2f}"]
        for plan in case["plans"].values():
            stats = plan["statistics"]
            row.append(f"{stats['linear_mse']['mean']:17.6g}" if stats else "            秩亏")
        pair = case["paired_B_minus_A"]
        row.append(f"    {pair['mean']:.6g} ± {pair['mc_se']:.3g}" if pair else "    无配对反演")
        print(" ".join(row))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    fit = commands.add_parser("fit", help="从四行 CSV 恢复 Stokes 分量")
    fit.add_argument("csv", type=Path)
    fit.add_argument("--sigma", required=True, type=float, help="单次强度读出的已知标准差")
    study = commands.add_parser("study", help="输出配对模拟、原始噪声与四次曝光的示例")
    study.add_argument("output", type=Path, help="新的输出目录")
    study.add_argument("--angles-a", nargs=4, type=float, default=[0, 45, 90, 135])
    study.add_argument("--angles-b", nargs=4, type=float, default=[0, 5, 10, 15])
    study.add_argument("--axes", nargs="+", type=float, default=[0, 30, 75, 179])
    study.add_argument("--s0", type=float, default=100)
    study.add_argument("--degree", type=float, default=0.4)
    study.add_argument("--sigma", type=float, default=1)
    study.add_argument("--trials", type=int, default=512)
    study.add_argument("--seed", type=int, default=314159)
    args = parser.parse_args()
    try:
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            if args.command == "fit":
                angles, readings = read_exposures(args.csv)
                print(json_text(Design.make(angles, args.sigma).fit(readings)), end="")
            else:
                if args.output.exists():
                    raise ValueError("choose a new output directory")
                with TemporaryDirectory(dir=args.output.parent) as work:
                    staged = Path(work) / "study"
                    staged.mkdir()
                    report = experiment(args, staged)
                    staged.rename(args.output)
                print_summary(report)
    except (ValueError, OSError, csv.Error, FloatingPointError, np.linalg.LinAlgError) as exc:
        parser.exit(2, f"输入或输出错误 — {exc}\n")


if __name__ == "__main__":
    main()
