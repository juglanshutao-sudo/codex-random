#!/usr/bin/env python3
"""从原始尺读数重建水准路线。运行 python sightline.py --help。"""
import argparse
import csv
import json
import math
import random
import statistics
from bisect import bisect_left
from pathlib import Path

from budget import endpoint_budget, leverage

ROOT = Path(__file__).resolve().parent


def vector(v, size, name):
    if not isinstance(v, list) or len(v) != size or not all(
        type(x) in (int, float) and math.isfinite(x) for x in v
    ):
        raise ValueError(f"{name} 需要 {size} 个有限数值")
    return v


def observations(z, hi, distances, slopes, noise):
    return [h + (c * d + e)/1000 for h, c, d, e in
            zip((hi-z[0], hi-z[1]), slopes, distances, noise)]


def load_route(path):
    cfg = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict):
        raise ValueError("路线文件顶层需为对象")
    n = len(cfg["span_m"])
    if n < 2:
        raise ValueError("至少需要两个测站")
    for key in ("elevations_m", "instrument_heights_m", "span_m", "slope_mm_per_m", "direction_gap_mm_per_m"):
        vector(cfg[key], n + (key == "elevations_m"), key)
    z = cfg["elevations_m"]
    if any(d <= 0 for d in cfg["span_m"]) or any(
            h <= max(z[i:i+2]) for i,h in enumerate(cfg["instrument_heights_m"])):
        raise ValueError("视距须为正，视线高程须高于前后两尺底")
    if not isinstance(cfg["layouts"], dict) or not cfg["layouts"]:
        raise ValueError("至少需要一种布设")
    for key, proportions in cfg["layouts"].items():
        if any(not 0 < p < 1 for p in vector(proportions, n, key)):
            raise ValueError(f"{key} 后视距占比须在 0 与 1 之间")
    peg = cfg["peg"]
    pz = vector(peg["elevations_m"], 2, "双桩高程")
    hi = vector(peg["instrument_heights_m"], 2, "双桩仪高")
    ds = peg["distance_pairs_m"]
    if len(ds) != 2 or any(min(vector(d,2,"双桩视距")) <= 0 for d in ds):
        raise ValueError("双桩须有两组正视距")
    if min(hi) <= max(pz) or abs(sum(ds[0])-sum(ds[1])) > 1e-8:
        raise ValueError("双桩仪高或固定桩间距无效")
    if abs((ds[1][0]-ds[1][1])-(ds[0][0]-ds[0][1])) < 1e-9:
        raise ValueError("两次设站距差相同，双桩斜率无法识别")
    knots = cfg["calibration_stations"]
    if not isinstance(knots,list) or not knots or any(type(k)!=int or not 1<=k<=n for k in knots) or knots != sorted(set(knots)):
        raise ValueError("校准站号须从 1 起，递增、唯一且位于路线内")
    return cfg


def peg_reading(peg, slope, gap, noise):
    rows = []
    for pos, (hi, ds) in enumerate(zip(peg["instrument_heights_m"], peg["distance_pairs_m"])):
        bs, fs = observations(peg["elevations_m"], hi, ds, (slope+gap/2,slope-gap/2), noise[pos*2:pos*2+2])
        rows.append(dict(setup=pos+1, back_m=ds[0], fore_m=ds[1], back_read_m=bs, fore_read_m=fs,
                         ds_m=ds[0]-ds[1], measured_rise_mm=(bs-fs)*1000))
    a, b = rows
    estimate = (b["measured_rise_mm"]-a["measured_rise_mm"])/(b["ds_m"]-a["ds_m"])
    return estimate, rows


def interpolate(knots, estimates, k):
    j = bisect_left(knots, k)
    if j == 0:
        return estimates[0]
    if j == len(knots):
        return estimates[-1]
    t = (k-knots[j-1])/(knots[j]-knots[j-1])
    return (1-t)*estimates[j-1] + t*estimates[j]


def experiment(cfg, rng, sigma):
    z, cs, gaps = (cfg[k] for k in ("elevations_m","slope_mm_per_m","direction_gap_mm_per_m"))
    knots = cfg["calibration_stations"]
    noises = [[rng.gauss(0,sigma), rng.gauss(0,sigma)] for _ in cs]
    pegs, estimates = [], []
    for k in knots:
        est, logs = peg_reading(cfg["peg"], cs[k-1], gaps[k-1], [rng.gauss(0,sigma) for _ in range(4)])
        estimates.append(est)
        pegs.extend(dict(cal_station=k, estimated_mm_per_m=est, **row) for row in logs)
    results, stations = [], []
    for name, props in cfg["layouts"].items():
        sums = dict(raw=0., first=0., interpolated=0.)
        total_theory = 0.
        for i, (p, span, c, gap, hi, noise) in enumerate(zip(props, cfg["span_m"], cs, gaps, cfg["instrument_heights_m"], noises)):
            b, f = span*p, span*(1-p)
            bs, fs = observations(z[i:i+2], hi, (b,f), (c+gap/2,c-gap/2), noise)
            observed = 1000*(bs-fs)
            q = b-f
            predicted = c*q + gap*span/2 + noise[0]-noise[1]
            total_theory += predicted
            est = interpolate(knots, estimates, i+1)
            for mode, applied in (("raw",0.),("first",estimates[0]),("interpolated",est)):
                sums[mode] += observed-applied*q
            truth = 1000*(z[i+1]-z[0])
            stations.append(dict(layout=name, station=i+1, back_m=b, fore_m=f, ds_m=q, back_read_m=bs,
                                 fore_read_m=fs, true_rise_mm=1000*(z[i+1]-z[i]), measured_rise_mm=observed,
                                 slope_mm_per_m=c, gap_mm_per_m=gap, predicted_error_mm=predicted,
                                 interpolated_mm_per_m=est, **{k+"_cum_error_mm": s-truth for k,s in sums.items()}))
        for mode, s in sums.items():
            err = s-1000*(z[-1]-z[0])
            if mode=="raw" and abs(err-total_theory)>1e-6:
                raise ValueError(f"原始读数与理论核对差超限，布设 {name}")
            results.append(dict(layout=name, mode=mode, end_error_mm=err))
    return results, stations, pegs


def quantile(values, fraction):
    p = (len(values)-1)*fraction
    k = int(p)
    return values[k] + (p-k)*(values[min(k+1,len(values)-1)]-values[k])


def write_table(path, rows):
    with path.open("w", newline="",encoding="utf-8") as file:
        out = csv.DictWriter(file, fieldnames=rows[0].keys())
        out.writeheader()
        for row in rows:
            out.writerow({k:f"{v:.12g}" if isinstance(v,float) else v for k,v in row.items()})


def run(cfg, out, trials, seed, sigma):
    from figure import draw
    rng = random.Random(seed)
    baseline, stations, pegs = experiment(cfg, rng, 0.)
    delta_q = leverage(cfg["peg"])
    for row in pegs:
        row.update(abs_delta_q_m=delta_q, slope_sd_mm_per_m=2*sigma/delta_q)
    samples, grouped = [], {}
    for trial in range(1,trials+1):
        result, _, _ = experiment(cfg, rng, sigma)
        for row in result:
            samples.append(dict(trial=trial, **row))
            grouped.setdefault((row["layout"],row["mode"]),[]).append(row["end_error_mm"])
    summary = []
    budgets = endpoint_budget(cfg, sigma)
    for row in baseline:
        vals = sorted(grouped[row["layout"],row["mode"]])
        predicted = budgets[row["layout"],row["mode"]]
        if abs(predicted["predicted_mean_mm"]-row["end_error_mm"]) > 1e-6:
            raise ValueError("解析预算与无噪声重建的端点误差不符")
        summary.append(dict(layout=row["layout"], mode=row["mode"], noiseless_mm=row["end_error_mm"],
                            mean_mm=statistics.fmean(vals), p025_mm=quantile(vals,.025), p975_mm=quantile(vals,.975),
                            sample_sd_mm=statistics.stdev(vals) if len(vals)>1 else "", **predicted))
    out.mkdir(parents=True,exist_ok=True)
    for name, rows in (("stations",stations),("pegs",pegs),("trials",samples),("summary",summary)):
        write_table(out/(name+".csv"), rows)
    (out/"settings.json").write_text(json.dumps(dict(seed=seed, trials=trials, read_sd_mm=sigma, route=cfg),
                                               ensure_ascii=False, indent=2)+"\n",encoding="utf-8")
    draw(stations, summary, cfg, out/"figure.svg")
    for row in summary:
        print(f"{row['layout']:11s} {row['mode']:13s} {row['noiseless_mm']:+9.4f}  {row['mean_mm']:+9.4f}  [{row['p025_mm']:+.3f}, {row['p975_mm']:+.3f}]")


def main():
    ap=argparse.ArgumentParser(description="双桩视距台 · 对照布站和双桩校准，重算原始尺读数与终点误差")
    ap.add_argument("--input", type=Path, default=ROOT/"data/route.json", help="路线 JSON")
    ap.add_argument("--out", type=Path, default=Path("results"), help="输出目录")
    ap.add_argument("--trials", type=int, default=256, help="配对随机试次")
    ap.add_argument("--seed", type=int, default=41)
    ap.add_argument("--noise", type=float, default=.12, help="单次尺读数独立高斯噪声标准差，mm")
    args=ap.parse_args()
    if args.trials<1 or not math.isfinite(args.noise) or args.noise<0:
        ap.error("试次必须为正整数，噪声标准差必须有限且非负")
    try:
        cfg=load_route(args.input)
        print("布设        校准方式       无噪声/mm    均值/mm   重复试次中央95%区间/mm")
        run(cfg,args.out,args.trials,args.seed,args.noise)
    except (OSError,ValueError,KeyError,TypeError,OverflowError) as e:
        ap.error(str(e))


if __name__=="__main__":
    main()
