"""Experiment and replay entry points (Python 3.9+, standard library)."""
import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev

from dispatch import POLICIES, simulate, workload

SERVERS = 8
LOADS = (0.45, 0.85)
PERIODS = (0, 0.25, 1, 2, 4, 8)
SEEDS = range(8100, 8120)
WARMUP, MEASURE = 800, 3600
TRACE_HEADER = ("job", "policy", "arrival", "service", "order", "snapshot_time",
                "visible", "actual_before", "server", "start", "finish", "wait")
RAW_HEADER = ("seed", "servers", "rho", "period", "policy", "n", "mean_wait", "p95_wait")


def experiment(folder):
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "replicates.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, RAW_HEADER)
        writer.writeheader()
        for seed in SEEDS:
            for rho in LOADS:
                jobs = workload(seed, SERVERS, rho, WARMUP + MEASURE)
                for period in PERIODS:
                    for policy in POLICIES:
                        result = simulate(jobs, SERVERS, period, policy, WARMUP)
                        writer.writerow(dict(seed=seed, servers=SERVERS, rho=rho, period=period,
                                             policy=policy, **result))
    print(reduce_results(folder), end="")


def read_protocol_data(folder):
    groups = defaultdict(dict)
    with (folder / "replicates.csv").open(newline="") as inp:
        reader = csv.reader(inp, strict=True)
        if next(reader, None) != list(RAW_HEADER):
            raise ValueError(f"line 1: expected header {','.join(RAW_HEADER)}")
        for values in reader:
            line = reader.line_num
            if len(values) != len(RAW_HEADER):
                raise ValueError(f"line {line}: expected {len(RAW_HEADER)} columns")
            row = dict(zip(RAW_HEADER, values))

            def field(name, convert, valid):
                try:
                    value = convert(row[name])
                    if valid(value):
                        return value
                except (ValueError, OverflowError):
                    pass
                raise ValueError(f"line {line}: {name}={row[name]!r} outside protocol")

            seed = field("seed", int, SEEDS.__contains__)
            field("servers", int, lambda n: n == SERVERS)
            rho = field("rho", float, LOADS.__contains__)
            period = field("period", float, PERIODS.__contains__)
            policy = field("policy", str, POLICIES.__contains__)
            field("n", int, lambda n: n == MEASURE)
            metrics = tuple(field(k, float, lambda x: math.isfinite(x) and x >= 0)
                            for k in ("mean_wait", "p95_wait"))
            group = groups[rho, period, policy]
            if seed in group:
                raise ValueError(f"line {line}: duplicate {(rho, period, policy, seed)}")
            group[seed] = metrics

    for rho in LOADS:
        for period in PERIODS:
            for policy in POLICIES:
                missing = set(SEEDS) - groups[rho, period, policy].keys()
                if missing:
                    raise ValueError(f"missing rho={rho} period={period} policy={policy} seeds={sorted(missing)}")
    return groups


def reduce_results(folder):
    """Recompute the report from the stored replication-level measurements."""
    groups = read_protocol_data(folder)
    lines = ["迟报分流台 | 每组20条轨迹；时间单位为平均服务时长",
             "rho    Δ       全选平均   二选平均   随机平均   全选P95   二选P95   随机P95"]
    for rho in LOADS:
        for period in PERIODS:
            arms = [groups[rho, period, p] for p in POLICIES]
            values = [mean(arm[s][i] for s in SEEDS) for i in (0, 1) for arm in arms]
            lines.append(f"{rho:.2f} {period:5.2f}    " + "   ".join(f"{v:8.4f}" for v in values))

    for name, period, global_coef, two_coef in (("H1", 4, 0.85, -1), ("H2", 0, -1, 1)):
        global_arm, two_arm = [groups[0.85, period, p] for p in ("global", "two")]
        differences = [global_coef * global_arm[s][0] + two_coef * two_arm[s][0] for s in SEEDS]
        center = mean(differences)
        # Two-sided t(.975, 19) for the 20 predetermined independent replications.
        half = 2.0930240544 * stdev(differences) / math.sqrt(len(differences))
        low, high = center - half, center + half
        verdict = "支持" if low > 0 else "未过门槛"
        lines.append(f"{name}  配对差 {center:.6f}  95%区间 [{low:.6f}, {high:.6f}]  {verdict}")
    return "\n".join(lines) + "\n"


def replay(args, parser):
    if not (1 <= args.servers <= 64 and 1 <= args.jobs <= 100000 and
            0 < args.load <= 10 and (args.period == 0 or 1e-6 <= args.period <= 1e6)):
        parser.error("use 1–64 servers, 1–100000 jobs, load in (0,10], and period 0 or [1e-6,1e6]")
    jobs = workload(args.seed, args.servers, args.load, args.jobs)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(TRACE_HEADER)
        for policy in POLICIES:
            result = simulate(jobs, args.servers, args.period, policy, trace=writer)
            print(f"{policy:6}  n={result['n']}  mean={result['mean_wait']:.6f}  P95={result['p95_wait']:.6f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for cmd in ("experiment", "summarize"):
        p = sub.add_parser(cmd)
        p.add_argument("directory", type=Path)
    p = sub.add_parser("replay", help="write the per-arrival decisions of all policies")
    p.add_argument("output", type=Path)
    p.add_argument("--seed", type=int, default=8100)
    p.add_argument("--servers", type=int, default=SERVERS)
    p.add_argument("--jobs", type=int, default=80)
    p.add_argument("--period", type=float, default=4)
    p.add_argument("--load", type=float, default=0.85)
    args = parser.parse_args()
    if args.cmd == "experiment":
        experiment(args.directory)
    elif args.cmd == "summarize":
        try:
            print(reduce_results(args.directory), end="")
        except (OSError, ValueError, csv.Error) as exc:
            parser.error(str(exc))
    else:
        replay(args, parser)


if __name__ == "__main__":
    main()
