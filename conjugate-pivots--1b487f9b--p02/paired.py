"""Nested-hole experiment with identical timing observations on shared holes."""
import csv
import json
import math
import random
from statistics import fmean
from pivots import TAU, analyze, make_grid, radial_scale


def thin(rows):
    # One row per integer hole index, excluding the center.
    return [row for row in rows if round(row[0]/.005) % 4 == 0]


def run_paired(out, g, first_seed=4102, seeds=256, timer_ms=10):
    if not 1 <= seeds <= 10000:
        raise ValueError("种子数须在 1 到 10000 内")
    if not math.isfinite(timer_ms) or timer_ms < 0:
        raise ValueError("计时半宽须有限且非负")
    columns = ["seed","offset_m","step_mm","status","n_pairs","crossings",
               "g_left_inner","g_left_outer","mean_abs_rel_error_pct","fit_g"]
    groups = {}
    changes = {}
    with (out/"paired-trials.csv").open("w",encoding="utf-8",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(columns)
        for seed in range(first_seed,first_seed+seeds):
            rows = make_grid(1,.005,g,10,timer_ms/1000,random.Random(seed))
            grids = [(5,rows),(20,thin(rows))]
            for offset in (.0005,.060):
                target = TAU*math.sqrt((2*radial_scale(1)+offset)/g)
                common_full = {}
                for spacing,grid in grids:
                    result = analyze([(x,t/n) for x,n,t in grid],1,target)
                    values = [pair["g_m_s2"] for pair in result["pairs"]]
                    by_branch = {abs(p["left_x_m"]) < radial_scale(1):p["g_m_s2"] for p in result["pairs"]}
                    err = fmean(abs(v/g-1)*100 for v in values) if values else None
                    status = result["status"]
                    writer.writerow((seed,offset,spacing,status,len(values),len(result["crossings_x_m"]),
                                     by_branch.get(True),by_branch.get(False),err,result["fit_g_m_s2"]))
                    groups.setdefault((offset,spacing),[]).append((status,len(values),err))
                    if status == "two_pairs":
                        common_full[spacing] = err
                if len(common_full) == 2:
                    changes.setdefault(offset,[]).append(common_full[5]-common_full[20])
    summaries = []
    for (offset,step), group in groups.items():
        errors = [err for status,n,err in group if n]
        summaries.append({"offset_m":offset,"step_mm":step,"n":len(group),
                          "ambiguous":sum(s=="ambiguous" for s,_,_ in group),
                          "no_usable_pair":sum(n==0 for _,n,_ in group),
                          "complete_two":sum(s=="two_pairs" for s,_,_ in group),
                          "any_pair_n":len(errors),"conditional_mean_abs_rel_error_pct":fmean(errors) if errors else None})
    result = {"first_seed":first_seed,"seeds":seeds,"total_timer_halfwidth_ms":timer_ms,
              "cycles":10,"length_m":1,"g_m_s2":g,"conditions":summaries,"paired_error_differences":[
        {"offset_m":offset,"both_complete_n":len(changes.get(offset,[])),
         "mean_5mm_minus_20mm_pct_points":fmean(changes[offset]) if changes.get(offset) else None}
        for offset in (.0005,.060)]}
    (out/"paired-summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    return result
