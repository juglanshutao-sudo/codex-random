#!/usr/bin/env python3
"""均匀杆支点与重力测量；使用 python3 lab.py -h 查看命令。"""
import argparse
import csv
import json
import math
from pathlib import Path
import random
import statistics
from pivots import TAU, analyze, inversion, make_grid, model_pair, period, radial_scale, read_measurements, two_period_gravity

G = 9.80665


def write_csv(path, header, rows):
    with open(path, "w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def json_text(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2)


def study(out):
    length, k = 1.0, radial_scale(1.0)
    rng = random.Random(4102)
    perturb = [rng.uniform(-.001,.001) for _ in range(1000)]
    trials, summary = [], []
    for name, offset in (("near",.0005),("far",.060)):
        span = 2*k+offset
        target = TAU*math.sqrt(span/G)
        _, truth = inversion(length,target,G)
        root_errors, g_errors, counts = [], [], {}
        for i, delta in enumerate(perturb,1):
            t = target+delta
            status, roots = inversion(length,t,G)
            counts[status] = counts.get(status,0)+1
            err = None
            if status == "two_on_rod":
                err = statistics.fmean(abs(x-y) for x,y in zip(roots,truth))
                root_errors.append(err)
            g_rel = (span*(TAU/t)**2/G)-1
            g_errors.append(abs(g_rel))
            trials.append([name,i,delta,t,status,*((roots+[None,None])[:2]),err,g_rel])
        summary.append({"case":name,"target_period_s":target,"counts":counts,
                        "mean_abs_radius_error_mm_valid":1000*statistics.mean(root_errors),
                        "mean_abs_g_error_percent_all":100*statistics.mean(g_errors)})
    write_csv(out/"trials.csv",("case","draw","delta_s","period_s","root_status","inner_m","outer_m",
                                "mean_abs_radius_error_m","fixed_span_g_relative_error"),trials)
    return summary


def grid_study(out):
    table = []
    from paired import thin
    for step in (.005,.020):
        for width in (0,.010):
            file = f"holes-{int(step*1000)}mm-{int(width*1000)}ms.csv"
            rows = make_grid(1,.005,G,10,width,random.Random(4102))
            if step == .020:
                rows = thin(rows)
            write_csv(out/file,("x_m","cycles","elapsed_s"),rows)
            data = read_measurements(out/file,1)
            for offset in (.0005,.060):
                target = TAU*math.sqrt((2*radial_scale(1)+offset)/G)
                res = analyze(data,1,target)
                table.append({"input":file,"offset_m":offset,**res})
    return table


def run():
    p = argparse.ArgumentParser(description="两刃之间 · 均匀细杆支点实验")
    sub = p.add_subparsers(dest="cmd",required=True)
    demo = sub.add_parser("demo",help="离线生成逐次仿真、孔位、配对与 SVG 图")
    demo.add_argument("--out",type=Path,default=Path("demo"))
    paired = sub.add_parser("paired",help="在共用孔位上比较两档孔距，输出逐种子误差表")
    paired.add_argument("--seed",type=int,default=4102,help="首个种子")
    paired.add_argument("--seeds",type=int,default=256,help="连续种子数")
    paired.add_argument("--timer-ms",type=float,default=10,help="十周期总计时的误差半宽 (ms)")
    paired.add_argument("--out",type=Path,default=Path("paired-output"))
    roots = sub.add_parser("roots",help="给定参考重力，反推观测周期的连续半径")
    roots.add_argument("--period",type=float,required=True)
    pair = sub.add_parser("pair",help="给定两个带符号孔位，校验几何与朴素间距法")
    pair.add_argument("points",nargs=2,type=float)
    clocks = sub.add_parser("two-clock",help="由两孔的独立周期求重力及计时误差界")
    clocks.add_argument("x1",type=float)
    clocks.add_argument("t1",type=float)
    clocks.add_argument("x2",type=float)
    clocks.add_argument("t2",type=float)
    clocks.add_argument("--error-ms",type=float,default=0,help="每个单周期的独立绝对误差上界 (ms)")
    fit = sub.add_parser("analyze",help="由孔位与总计时 CSV 的水平交点及全局拟合求重力")
    fit.add_argument("csv",type=Path)
    fit.add_argument("--period",type=float,required=True)
    sim = sub.add_parser("simulate",help="模拟均匀孔距的计时，写入 CSV")
    sim.add_argument("csv",type=Path)
    sim.add_argument("--step",type=float,default=.02)
    sim.add_argument("--cycles",type=int,default=10)
    sim.add_argument("--timer-ms",type=float,default=10,help="整个计时段的均匀误差半宽，毫秒")
    sim.add_argument("--seed",type=int,default=4102)
    for cmd in (roots,pair,fit,sim,clocks):
        cmd.add_argument("--length",type=float,default=1,help="杆长 (m)")
    for cmd in (roots,pair,sim):
        cmd.add_argument("--g",type=float,default=G,help="参考重力 (m/s²)")
    a = p.parse_args()
    try:
        if a.cmd == "roots":
            status, radii = inversion(a.length,a.period,a.g)
            result = {"status":status,"radii_m":radii,
                      "physical_pivots_x_m":sorted(s*r for s in (-1,1) for j,r in enumerate(radii)
                                                  if status != "outer_off_rod" or j==0)}
        elif a.cmd == "pair":
            x,y = a.points
            status = model_pair(a.length,x,y)
            tx,ty = [period(a.length,abs(z),a.g) for z in (x,y)]
            naive = abs(x-y)*(TAU/tx)**2
            result = {"status":status,"periods_s":[tx,ty],"naive_first_period_g_m_s2":naive,
                      "naive_relative_error_percent":100*(naive/a.g-1)}
        elif a.cmd == "paired":
            from paired import run_paired
            a.out.mkdir(parents=True,exist_ok=True)
            result = run_paired(a.out,G,a.seed,a.seeds,a.timer_ms)
        elif a.cmd == "two-clock":
            result = two_period_gravity(a.length,a.x1,a.x2,a.t1,a.t2,a.error_ms/1000)
        elif a.cmd == "analyze":
            result = analyze(read_measurements(a.csv,a.length),a.length,a.period)
        elif a.cmd == "simulate":
            rows = make_grid(a.length,a.step,a.g,a.cycles,a.timer_ms/1000,random.Random(a.seed))
            write_csv(a.csv,("x_m","cycles","elapsed_s"),rows)
            result = {"file":str(a.csv),"rows":len(rows)}
        else:
            from plot import figure, outcome_figure
            a.out.mkdir(parents=True,exist_ok=True)
            from paired import run_paired
            result = {"experiment":study(a.out),"grid":grid_study(a.out)}
            paired_result = run_paired(a.out,G)
            outcome_figure(a.out/"paired-outcomes.svg",paired_result)
            (a.out/"summary.json").write_text(json_text(result)+"\n",encoding="utf-8")
            figure(a.out/"curve.svg")
            result = {"out":str(a.out),"experiment":result["experiment"],"grid_conditions":len(result["grid"])}
        print(json_text(result))
    except (ValueError, OSError, OverflowError) as exc:
        p.exit(2,f"输入或输出错误：{exc}\n")


if __name__ == "__main__":
    run()
