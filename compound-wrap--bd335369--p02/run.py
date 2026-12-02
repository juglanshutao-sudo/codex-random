"""Run an editable single case or reproduce the entire registered grid."""
import argparse
import csv
import json
import math
from pathlib import Path

from compound import CASES, audit, donors


def parse_mass(value):
    result = {}
    for term in value.split(","):
        size, prob = term.split(":")
        j = int(size)
        if j in result:
            raise ValueError("duplicate step size")
        result[j] = float(prob)
    return result


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8")


def single(rate, mass, length, tilt, keep, bucket):
    summary, rows, ref = audit(rate, mass, length, tilt, keep)
    if not 0 <= bucket < length:
        raise ValueError("bucket must be between 0 and length-1")
    return dict(mass=mass, summary=summary, buckets=rows, inspected=rows[bucket],
                donors=donors(ref, length, tilt, bucket))


def sweep(out):
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    improved = resolved = 0
    failures = []
    primary = {}
    worst = None
    for case, mass in CASES.items():
        for rate in (1, 6, 12):
            for length in (16, 32, 64):
                by_tilt = {}
                for tilt in (0, 2, 5, 10, 20, 40):
                    summary, _, _ = audit(rate, mass, length, tilt, 12)
                    row = {"case":case, **summary}
                    rows.append(row)
                    by_tilt[tilt] = row
                baseline = by_tilt[0]["max_prefix_error"]
                after = by_tilt[5]["max_prefix_error"]
                if baseline > 1e-14:
                    resolved += 1
                    improved += int(after <= baseline / 10)
                if case == "zero-mix" and rate == 6 and length == 16:
                    primary = dict(baseline=by_tilt[0], candidate=by_tilt[5],
                                   ratio=baseline/after,
                                   supported=by_tilt[0]["prefix_bias"] >= .01 and after <= baseline/10)
                mild = abs(by_tilt[10]["end_residual"])
                strong = abs(by_tilt[40]["end_residual"])
                if strong > max(1e-7, 10*mild):
                    failures.append({"case":case, "rate":rate, "length":length,
                                     "mild_residual":mild, "strong_residual":strong})
                if worst is None or strong > abs(worst["end_residual"]):
                    worst = by_tilt[40]
    write_csv(out/"grid.csv", rows)
    summary = dict(rows=len(rows), same_length_groups=len(rows)//6, resolved_groups=resolved,
                   floor=1e-14, improved_10x=improved, h1=primary, h2=bool(failures),
                   h2_cases=failures, worst=worst)
    write_json(out/"summary.json", summary)
    write_json(out/"worst.json", single(worst["rate"], CASES[worst["case"]],
               worst["length"], 40, 12, worst["length"]-1))
    write_json(out/"example.json", single(6, CASES["zero-mix"], 16, 5, 12, 0))
    print(f'{len(rows)} rows; H1={primary["supported"]}; H2={bool(failures)} '
          f'({len(failures)}/27); >=10x in {improved}/{resolved} resolved pairs')
    print(f'worst end residual {worst["end_residual"]:.6g}, {worst["case"]}, '
          f'rate={worst["rate"]}, length={worst["length"]}, tilt=40')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser("inspect", help="inspect one finite transform and trace the donor buckets")
    inspect.add_argument("--mass", default="0:0.25,1:0.25,4:0.5", help="step:probability pairs, comma-separated")
    inspect.add_argument("--rate", type=float, default=6)
    inspect.add_argument("--length", type=int, default=16)
    inspect.add_argument("--tilt", type=float, default=5, help="dimensionless theta * length")
    inspect.add_argument("--keep", type=int, default=12, help="number of prefix buckets (0 through K-1)")
    inspect.add_argument("--bucket", type=int, default=0)
    inspect.add_argument("--json", type=Path, help="save all L buckets and the selected bucket's donor list")
    grid = sub.add_parser("sweep", help="run all 162 registered cases")
    grid.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args()
    if args.command == "sweep":
        sweep(args.out)
        return
    try:
        one = single(args.rate, parse_mass(args.mass), args.length, args.tilt, args.keep, args.bucket)
    except (ValueError, OverflowError) as exc:
        parser.error(str(exc))
    if args.json:
        write_json(args.json, one)
    row = one["inspected"]
    print(f'bucket {row["k"]}: reference={row["reference"]:.12g}, DFT={row["estimate"]:.12g}')
    print(f'signed error={row["signed_error"]:.6g}, explained wrap={row["explained_wrap"]:.6g}, '
          f'residual={row["residual"]:.6g}, omitted <= {row["omitted_wrap_bound"]:.4g}')
    print("source     probability        weighted contribution")
    for item in one["donors"]:
        print(f'{item["source"]:6}     {item["probability"]:.7e}      {item["contribution"]:.7e}')
    print(f'prefix mass bias={one["summary"]["prefix_bias"]:.7g}, '
          f'max absolute error={one["summary"]["max_prefix_error"]:.7g}')


if __name__ == "__main__":
    main()
