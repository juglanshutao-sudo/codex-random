"""Replay the published HEC-1 Example 5, using its finite observed time window."""
import argparse
import csv
from math import fsum, sqrt
from pathlib import Path
import sys

from pulse import write_csv
from routing import Reach, decimal_fraction


CFS_TO_M3_S = 0.028316846592
SOURCE = Path(__file__).parent / "examples/hec1-example5.csv"


def cascade(inflow, reach, count):
    """Return routed SI discharge and the total stored SI volume at each observation."""
    if count < 1:
        raise ValueError("子河段数必须至少为 1")
    a, b, c = reach.coefficients
    storage = [0.] * len(inflow)
    stage_in = inflow
    for _ in range(count):
        stage_out = [stage_in[0]]  # steady at initial inflow in every subreach
        for previous, current in zip(stage_in, stage_in[1:]):
            stage_out.append(a*current + b*previous + c*stage_out[-1])
        for j, (inlet, outlet) in enumerate(zip(stage_in, stage_out)):
            storage[j] += reach.storage(inlet, outlet)
        stage_in = stage_out
    return stage_in, storage


def volume(flow, dt):
    """Integrate SI flow over the finite observation window; dt is in hours."""
    return fsum((a+b)*1800*dt for a, b in zip(flow, flow[1:]))


def compare(source, k, x, count):
    dt = source[1]["time_h"] - source[0]["time_h"]
    subreach = Reach(decimal_fraction(k)/count, x, dt)
    inlet = [r["inflow_cfs"]*CFS_TO_M3_S for r in source]
    outlet, storage = cascade(inlet, subreach, count)
    samples = []
    for i, r in enumerate(source):
        # Use the recorded LOCAL column as an addition at the downstream reporting point.
        prediction = outlet[i]/CFS_TO_M3_S + r["local_cfs"]
        samples.append(dict(subreaches=count, **r, routed_cfs=outlet[i]/CFS_TO_M3_S,
                            with_local_cfs=prediction, total_storage_m3=storage[i],
                            diff_observed_cfs=prediction-r["observed_cfs"],
                            diff_hec1_cfs=prediction-r["hec1_outflow_cfs"]))
    prediction = [r["with_local_cfs"] for r in samples]
    obs = [r["observed_cfs"] for r in samples]
    errors = [r["diff_observed_cfs"] for r in samples]
    sim_peak = max(samples, key=lambda r: r["with_local_cfs"])
    obs_peak = max(samples, key=lambda r: r["observed_cfs"])
    sim_volume = volume([q*CFS_TO_M3_S for q in prediction], dt)
    obs_volume = volume([q*CFS_TO_M3_S for q in obs], dt)
    balance = fsum((volume(inlet, dt), -volume(outlet, dt), storage[0], -storage[-1]))
    summary = dict(subreaches=count, total_k_h=float(k), x=float(x), dt_h=dt,
                   subreach_k_h=subreach.k, every_stage_positive=subreach.positive_for_every_event,
                   predicted_peak_cfs=sim_peak["with_local_cfs"], predicted_peak_h=sim_peak["time_h"],
                   observed_peak_cfs=obs_peak["observed_cfs"], observed_peak_h=obs_peak["time_h"],
                   peak_error_cfs=sim_peak["with_local_cfs"]-obs_peak["observed_cfs"],
                   peak_time_error_h=sim_peak["time_h"]-obs_peak["time_h"],
                   rmse_observed_cfs=sqrt(fsum(e*e for e in errors)/len(errors)),
                   max_abs_diff_hec1_cfs=max(abs(r["diff_hec1_cfs"]) for r in samples),
                   volume_error_pct=100*(sim_volume-obs_volume)/obs_volume,
                   window_budget_residual_m3=balance)
    return samples, summary


def run(directory, k, x, counts):
    if not counts or min(counts) < 1 or len(set(counts)) != len(counts):
        raise ValueError("子河段数须为互不重复的正整数")
    with SOURCE.open(encoding="utf-8", newline="") as f:
        source = [{key: float(val) for key,val in row.items()} for row in csv.DictReader(f)]
    rows, summaries = [], []
    for count in counts:
        sample, summary = compare(source, k, x, count)
        rows.extend(sample)
        summaries.append(summary)
    directory.mkdir(parents=True, exist_ok=True)
    write_csv(directory / "hec1-traces.csv", rows)
    write_csv(directory / "hec1-scores.csv", summaries)
    return summaries


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="重算 HEC-1 表 12.5，比较子河段数、实测值与出版值")
    p.add_argument("directory", type=Path)
    p.add_argument("--k", default="21.558", help="河段总传播时间（小时）")
    p.add_argument("--x", default=".018", help="权重")
    p.add_argument("--subreaches", type=int, nargs="+", default=[1, 2, 3, 4])
    args = p.parse_args()
    try:
        values = run(args.directory, args.k, args.x, args.subreaches)
    except (OSError, ValueError, OverflowError) as exc:
        sys.exit(str(exc))
    print("子河段数    对实测 RMSE (cfs)    对 HEC-1 最大绝对差 (cfs)")
    for row in values:
        print(f"{row['subreaches']:>8d}{row['rmse_observed_cfs']:>19.2f}"
              f"{row['max_abs_diff_hec1_cfs']:>27.2f}")
