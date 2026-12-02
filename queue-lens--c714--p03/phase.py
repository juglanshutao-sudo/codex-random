"""Explain an alternating-load busy-fraction gap using the raw FCFS trace."""
import argparse
import csv
import io
import json
import math
import statistics
import zipfile
from pathlib import Path

from queue_lens import read_trace, schedule
from study import END, SEEDS, START, mean_ci, write_table


def even_exposure(instant, block):
    """Length of even-numbered blocks intersecting [0, instant)."""
    cycles, tail = divmod(instant, 2 * block)
    return cycles * block + min(tail, block)


def split_phases(jobs, start, end, block):
    if not (math.isfinite(start) and math.isfinite(end) and 0 <= start < end
            and math.isfinite(2 * block) and block > 0 and math.isfinite(end / block)):
        raise ValueError("require a finite nonnegative window and positive resolvable block length")
    work = [0.0, 0.0]
    arrivals = [0, 0]
    busy_arrivals = [0, 0]
    even = even_exposure(end, block) - even_exposure(start, block)
    exposure = [even, end - start - even]
    for arrival, service_start, finish in schedule(jobs, end):
        if arrival >= start:
            phase = int(arrival % (2 * block) >= block)
            arrivals[phase] += 1
            busy_arrivals[phase] += int(service_start > arrival)
        left, right = max(start, service_start), min(end, finish)
        if left < right:
            even = even_exposure(right, block) - even_exposure(left, block)
            work[0] += even
            work[1] += right - left - even
    total = sum(arrivals)
    width = end - start
    rows = []
    within = composition = 0.0
    for i in range(2):
        a, t = arrivals[i], exposure[i]
        wa = a / total if total else None
        wt = t / width
        time_busy = work[i] / t if t else None
        arrival_busy = busy_arrivals[i] / a if a else None
        if t and total:
            # The contribution of a phase with zero arrivals is zero in "within".
            within += busy_arrivals[i] / total - wa * time_busy
            composition += (wa - wt) * time_busy
        rows.append(dict(phase=i, duration=t, busy_duration=work[i], arrivals=a,
                         busy_arrivals=busy_arrivals[i], arrival_weight=wa, time_weight=wt,
                         arrival_busy=arrival_busy, time_busy=time_busy))
    paired = sum(busy_arrivals) / total - sum(work) / width if total else None
    return dict(phases=rows, composition_gap=composition if total else None,
                within_phase_gap=within if total else None, paired_gap=paired)


def analyze_archive(archive_path, out):
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("select an empty output directory")
    rows, phase_rows = [], []
    with zipfile.ZipFile(archive_path) as archive:
        for seed in SEEDS:
            with archive.open(f"alternating-{seed}.csv") as raw:
                reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8"))
                jobs = ((float(r["arrival"]), float(r["service"])) for r in reader)
                result = split_phases(jobs, START, END, 20.)
            phases = result.pop("phases")
            rows.append(dict(seed=seed, **result))
            phase_rows.extend(dict(seed=seed, **p) for p in phases)
    summary = {}
    for metric in ("composition_gap", "within_phase_gap", "paired_gap"):
        values = [r[metric] for r in rows]
        summary[metric] = dict(mean=statistics.mean(values), paired_95_ci=mean_ci(values))
    write_table(out / "decomposition.csv", rows)
    write_table(out / "phase-exposure.csv", phase_rows)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    trace = sub.add_parser("measure", help="split a trace into even and odd calendar blocks")
    trace.add_argument("trace", type=Path)
    trace.add_argument("--start", type=float, default=0)
    trace.add_argument("--end", type=float, required=True)
    trace.add_argument("--block", type=float, required=True)
    study = sub.add_parser("study", help="reopen all alternating-load traces in the primary study")
    study.add_argument("archive", type=Path)
    study.add_argument("out", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "measure":
            result = split_phases(read_trace(args.trace), args.start, args.end, args.block)
        else:
            result = analyze_archive(args.archive, args.out)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, KeyError, ValueError, csv.Error, zipfile.BadZipFile) as error:
        parser.exit(2, f"phase: {error}\n")


if __name__ == "__main__":
    main()
