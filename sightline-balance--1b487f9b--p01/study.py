#!/usr/bin/env python3
"""预登记实验：双桩几何与校准站覆盖。只依赖 Python 标准库。"""
import argparse
import copy
import math
import random
import statistics
from pathlib import Path

from budget import endpoint_budget
from sightline import ROOT, experiment, load_route, write_table

GEOMETRIES = (30, 10, 3, 1, .3, .1, .03, .01)
CALIBRATIONS = ((1,6), (1,3,6), (1,2,5,6), (1,2,3,4,5,6))


def geometry_sweep(cfg, sigma, trials, seed):
    results = []
    for delta in GEOMETRIES:
        r = copy.deepcopy(cfg)
        r["layouts"] = {"offset": cfg["layouts"]["offset"]}
        r["peg"]["distance_pairs_m"] = [[20,20], [20-delta/2,20+delta/2]]
        expected = endpoint_budget(r,sigma)
        rng = random.Random(seed)  # Same reading perturbations at every geometry
        samples = {m:[] for m in ("raw","first","interpolated")}
        for _ in range(trials):
            rows,_,_ = experiment(r,rng,sigma)
            for row in rows:
                samples[row["mode"]].append(row["end_error_mm"])
        for mode, values in samples.items():
            pred = expected["offset",mode]["predicted_sd_mm"]
            obs = statistics.stdev(values)
            results.append(dict(delta_q_m=delta,mode=mode,status="estimable",trials=trials,seed=seed,
                                read_sd_mm=sigma,predicted_sd_mm=pred,sample_sd_mm=obs,
                                relative_difference=(obs-pred)/pred))
    # Δq=0 invalidates both slope estimators; there are no calibrated trials here.
    for mode in ("first","interpolated"):
        results.append(dict(delta_q_m=0,mode=mode,status="unidentifiable",trials=0,seed=seed,read_sd_mm=sigma,
                            predicted_sd_mm="",sample_sd_mm="",relative_difference=""))
    return results


def coverage_sweep(cfg):
    rows = []
    for gap in (0,.02):
        for knots in CALIBRATIONS:
            c = copy.deepcopy(cfg)
            c["slope_mm_per_m"] = [0,.1,.1,.1,.1,0]
            c["direction_gap_mm_per_m"] = [gap]*6
            c["calibration_stations"] = list(knots)
            observed,_,_ = experiment(c,random.Random(1),0)
            budget = endpoint_budget(c,0)
            for r in observed:
                if r["mode"]!="interpolated":
                    continue
                pred = budget[r["layout"],r["mode"]]
                rows.append(dict(anchors="|".join(map(str,knots)),gap_mm_per_m=gap,layout=r["layout"],
                                 drift_bias_mm=pred["drift_bias_mm"],direction_bias_mm=pred["direction_bias_mm"],
                                 reconstructed_mm=r["end_error_mm"],predicted_mm=pred["predicted_mean_mm"]))
    return rows


def main():
    ap = argparse.ArgumentParser(description="六站受控研究：扫描双桩距差及内部校准点；产生表和图")
    ap.add_argument("--out",type=Path,default=Path("results/study"))
    ap.add_argument("--trials",type=int,default=2048)
    ap.add_argument("--seed",type=int,default=640)
    ap.add_argument("--noise",type=float,default=.12,help="读尺标准差，mm，须大于零")
    a=ap.parse_args()
    if a.trials<2 or not math.isfinite(a.noise) or a.noise<=0:
        ap.error("标准差检验需要至少两次试验和有限的正噪声")
    from study_figure import draw_study
    cfg = load_route(ROOT/"data/route.json")
    geom = geometry_sweep(cfg,a.noise,a.trials,a.seed)
    coverage = coverage_sweep(cfg)
    a.out.mkdir(parents=True,exist_ok=True)
    write_table(a.out/"geometry.csv",geom)
    write_table(a.out/"coverage.csv",coverage)
    draw_study(geom,coverage,a.out/"calibration.svg")
    errs=[abs(r["relative_difference"]) for r in geom if r["status"]=="estimable"]
    deviation=max(abs(r["reconstructed_mm"]-r["predicted_mm"]) for r in coverage)
    print(f"{len(GEOMETRIES)} 组非零距差，另列不可估计情形；每组 {a.trials} 次，种子 {a.seed}。")
    print(f"标准差相对理论值的最大差异 {max(errs):.2%}；24 个校准覆盖组合的重建/解析最大差 {deviation:.3g} mm。")


if __name__=="__main__":
    main()
