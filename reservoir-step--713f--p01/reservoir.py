"""Linear-reservoir routing for reproducible step-size experiments (Python 3.10+)."""
import argparse
import csv
import json
import math
from fractions import Fraction
from pathlib import Path

from hydrograph import draw

F = Fraction
DEFAULT_RATIOS = "0.25,1,1.99,2,2.01,4"
DEFAULT_RAIN = ["0.6:1.9:4", "2.2:2.7:2"]
METHODS = ("trapezoid", "exact_grid", "exact_event")


def advance(method, q, inflow, hours, storage):
    """Return end and time-average discharge for one constant-inflow segment."""
    x = hours / storage
    if method == "trapezoid":
        end = ((2 - x) * q + 2 * x * inflow) / (2 + x)
        return end, (q + end) / 2
    gain = -math.expm1(-x)
    # The mean weight on inflow loses precision as x approaches zero.
    mean_gain = (x * (0.5 + x * (-1 / 6 + x / 24)) if x < 1e-4
                 else 1 - gain / x)
    end = math.exp(-x) * q + gain * inflow
    return end, q * (gain / x) + inflow * mean_gain


def volume(rain, start, end):
    return sum((max(F(0), min(stop, end) - max(begin, start)) * rate
                for begin, stop, rate in rain), F(0))


def reference(q, rain, start, end, storage):
    edges = {start, end}
    for begin, stop, _ in rain:
        edges.update(t for t in (begin, stop) if start < t < end)
    edges = sorted(edges)
    volumes = []
    for lo, hi in zip(edges, edges[1:]):
        h = float(hi - lo)
        i = float(volume(rain, lo, hi) / (hi - lo))
        q, mean = advance("exact_event", q, i, h, storage)
        volumes.append(h * mean)
    return q, math.fsum(volumes) / float(end - start)


def route(case, ratio, storage, rain, deadline):
    step = ratio * storage
    rows = []
    for method in METHODS:
        q = 0.0
        total_out = 0.0
        start = F(0)
        index = 0
        while start < deadline:
            index += 1
            end = min(start + step, deadline)
            time = float(end - start)
            vin = volume(rain, start, end)
            inflow = float(vin / (end - start))
            if method == "exact_event":
                next_q, mean = reference(q, rain, start, end, float(storage))
            else:
                next_q, mean = advance(method, q, inflow, time, float(storage))
            vout = time * mean
            total_in = float(volume(rain, F(0), end))
            total_out += vout
            end_store = float(storage) * next_q
            rows.append(dict(case=case, ratio=float(ratio), method=method, step=index,
                             start_h=float(start), end_h=float(end), inflow=inflow,
                             q_start=q, q_end=next_q, q_mean=mean, storage_m3=end_store,
                             in_m3=float(vin), out_m3=vout, cum_in_m3=total_in,
                             cum_out_m3=total_out,
                             step_residual_m3=float(vin) - vout - float(storage) * (next_q - q),
                             cum_residual_m3=total_in - total_out - end_store))
            q, start = next_q, end
    return rows


def summarize(rows):
    grouped = {m: [row for row in rows if row["method"] == m] for m in METHODS}
    primary = grouped["trapezoid"]
    final = primary[-1]
    def max_error(left, right):
        return max(abs(a["q_end"] - b["q_end"]) for a, b in zip(grouped[left], grouped[right]))
    scale = final["cum_in_m3"] or 1.0
    return dict(case=final["case"], ratio=final["ratio"], input_m3=final["cum_in_m3"],
                first_dry_end=(primary[1]["q_end"] if final["case"] == "pulse" else ""),
                first_dry_mean=(primary[1]["q_mean"] if final["case"] == "pulse" else ""),
                trap_min_endpoint=min(r["q_end"] for r in primary),
                trap_min_mean=min(r["q_mean"] for r in primary),
                exact_min_endpoint=min(r["q_end"] for r in grouped["exact_grid"]),
                final_storage_m3=final["storage_m3"], out_m3=final["cum_out_m3"],
                routing_max_error=max_error("trapezoid", "exact_grid"),
                binning_max_error=max_error("exact_grid", "exact_event"),
                total_max_error=max_error("trapezoid", "exact_event"),
                max_step_residual_fraction=max(abs(r["step_residual_m3"]) for r in rows) / scale,
                max_cum_residual_fraction=max(abs(r["cum_residual_m3"]) for r in rows) / scale)


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def make_run(output, ratios, storage, rain, until):
    rows, summaries = [], []
    for ratio in ratios:
        h = ratio * storage
        for case, events, deadline in (("pulse", [(F(0), h, F(1))], 8 * h),
                                       ("storm", rain, until)):
            one_case = route(case, ratio, storage, events, deadline)
            rows.extend(one_case)
            summaries.append(summarize(one_case))
    passed = all(
        s["max_step_residual_fraction"] <= 1e-12 and
        s["max_cum_residual_fraction"] <= 1e-12 and s["exact_min_endpoint"] >= 0 and
        (s["case"] != "pulse" or
         ((s["first_dry_end"] > 0) == (s["ratio"] < 2) and
          (s["first_dry_end"] < 0) == (s["ratio"] > 2)))
        for s in summaries)
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "steps.csv", rows)
    write_csv(output / "summary.csv", summaries)
    settings = dict(storage_hours=str(storage), ratios=[str(x) for x in ratios],
                    rain_start_stop_rate=[[str(v) for v in event] for event in rain],
                    horizon_hours=str(until), acceptance_passed=passed,
                    row_count=len(rows), schema_version=1)
    (output / "settings.json").write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    draw(output / "hydrograph.svg", rows, float(max(ratios)))
    return passed, len(rows)


def main():
    parser = argparse.ArgumentParser(description="离线比较线性水库的步末流量、段均流量与水量平衡。")
    parser.add_argument("--ratios", default=DEFAULT_RATIOS, help="Δt/R，用逗号分隔")
    parser.add_argument("--storage", default="1", help="库容系数 R [小时]")
    parser.add_argument("--until", default="12", help="固定暴雨的观察终点 [小时]")
    parser.add_argument("--rain", action="append", metavar="START:STOP:RATE",
                        help="添加矩形入流 [小时:小时:m³/h]，多段可叠加，替代默认暴雨")
    parser.add_argument("--out", type=Path, default=Path("run"), help="输出目录")
    args = parser.parse_args()
    try:
        ratios = sorted(set(F(x) for x in args.ratios.split(",")))
        storage, until = F(args.storage), F(args.until)
        rain = [tuple(map(F, spec.split(":"))) for spec in (args.rain or DEFAULT_RAIN)]
        if not 1e-6 <= storage <= 1e6 or not 1e-6 <= until <= 1e6:
            raise ValueError("R 和观察终点需在 10⁻⁶ 到 10⁶ 小时之间")
        if not ratios or not all(F(1, 10000) <= r <= 1000 for r in ratios):
            raise ValueError("步长比需在 0.0001 到 1000 之间")
        if sum(math.ceil(until / (r * storage)) + 8 for r in ratios) > 50000:
            raise ValueError("本组实验超过 50000 个时间区间，请减少条件或缩短观察时长")
        if not all(len(event) == 3 and 0 <= event[0] < event[1] <= until and
                   0 <= event[2] <= 1e12 for event in rain):
            raise ValueError("每段需满足 0 ≤ 起点 < 终点 ≤ 观察终点，入流率在 [0, 10¹²]")
    except (ValueError, ZeroDivisionError) as error:
        parser.error(str(error))
    passed, count = make_run(args.out, ratios, storage, rain, until)
    print(f"{count} 行逐步数据，判据{'通过' if passed else '未通过'}。输出目录 {args.out}")
    return int(not passed)


if __name__ == "__main__":
    raise SystemExit(main())
