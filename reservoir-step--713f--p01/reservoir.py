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
        # Subtract two from the exact requested ratio before binary64 rounding.
        end = float((2 - x) / (2 + x)) * q + float(2 * x / (2 + x)) * inflow
        return end, (q + end) / 2
    x = float(x)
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


def ratio_label(value):
    decimal = str(float(value))
    return decimal if F(decimal) == value else str(value)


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
                next_q, mean = advance(method, q, inflow, end - start, storage)
            vout = time * mean
            total_in = float(volume(rain, F(0), end))
            total_out += vout
            end_store = float(storage) * next_q
            rows.append(dict(case=case, ratio=ratio_label(ratio), method=method, step=index,
                             ratio_binary64=float(ratio),
                             trap_recession_factor=float((2*storage-end+start)/(2*storage+end-start)),
                             start_h=float(start), end_h=float(end), inflow=inflow,
                             q_start=q, q_end=next_q, q_mean=mean, storage_m3=end_store,
                             in_m3=float(vin), out_m3=vout, cum_in_m3=total_in,
                             cum_out_m3=total_out,
                             step_residual_m3=float(vin) - vout - float(storage) * (next_q - q),
                             cum_residual_m3=total_in - total_out - end_store))
            q, start = next_q, end
    return rows


def event_vertices(rain, deadline, storage):
    # On each constant-inflow segment Q moves monotonically towards I, so its
    # maximum on the interval is attained at one of these boundaries.
    times = sorted({F(0), deadline, *(t for begin, end, _ in rain for t in (begin, end))})
    vertices = [(times[0], 0.0)]
    for lo, hi in zip(times, times[1:]):
        inflow = float(volume(rain, lo, hi) / (hi - lo))
        end, _ = advance("exact_event", vertices[-1][1], inflow, hi - lo, storage)
        vertices.append((hi, end))
    return vertices


def peak_metrics(rows, vertices):
    time, true_peak = max(vertices, key=lambda point: point[1])
    sampled = [(0.0, 0.0)] + [(r["end_h"], r["q_end"]) for r in rows
                               if r["method"] == "exact_event"]
    sampled_time, sampled_peak = max(sampled, key=lambda point: point[1])
    # Roundoff across differently partitioned exact recurrences can make the
    # sampled value exceed the event solution by an ulp when peaks coincide.
    loss = max(0.0, true_peak - sampled_peak)
    return dict(event_peak_time_h=float(time), event_peak_m3_h=true_peak,
                sampled_peak_time_h=sampled_time, sampled_peak_m3_h=sampled_peak,
                peak_loss_m3_h=loss,
                peak_loss_fraction=(loss / true_peak if true_peak else ""))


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
    rows, summaries, boundaries = [], [], []
    for ratio in ratios:
        h = ratio * storage
        for case, events, deadline in (("pulse", [(F(0), h, F(1))], 8 * h),
                                       ("storm", rain, until)):
            one_case = route(case, ratio, storage, events, deadline)
            rows.extend(one_case)
            vertices = event_vertices(events, deadline, storage)
            summary = summarize(one_case)
            summary.update(peak_metrics(one_case, vertices))
            summaries.append(summary)
            boundaries.extend(dict(case=case, ratio=ratio_label(ratio), time_h=float(t),
                                   time_exact=str(t), q_m3_h=q) for t, q in vertices)
    passed = all(
        s["max_step_residual_fraction"] <= 1e-12 and
        s["max_cum_residual_fraction"] <= 1e-12 and s["exact_min_endpoint"] >= 0 and
        (s["case"] != "pulse" or
         ((s["first_dry_end"] > 0) == (F(s["ratio"]) < 2) and
          (s["first_dry_end"] < 0) == (F(s["ratio"]) > 2)))
        for s in summaries)
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "steps.csv", rows)
    write_csv(output / "summary.csv", summaries)
    write_csv(output / "event_vertices.csv", boundaries)
    settings = dict(storage_hours=str(storage), ratios=[str(x) for x in ratios],
                    rain_start_stop_rate=[[str(v) for v in event] for event in rain],
                    horizon_hours=str(until), acceptance_passed=passed,
                    row_count=len(rows), schema_version=3)
    (output / "settings.json").write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    draw(output / "hydrograph.svg", rows, ratio_label(max(ratios)), summaries)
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
        if any(r != 2 and float((2 - r) / (2 + r)) == 0 for r in ratios):
            raise ValueError("临界退水系数小于浮点最小可表示量，请降低步长比的小数位数")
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
