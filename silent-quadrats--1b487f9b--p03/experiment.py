"""重建固定种子样本、双访对照和固定工作量实验。"""
import argparse
import math
import random
import statistics
from collections import Counter
from pathlib import Path

from challenges import mixtures
from quadrats import csv_file, ever, fit, read_histories, run, summarize

ROOT = Path(__file__).resolve().parent


def simulate(n,k,psi,p,rng):
    rows = Counter()
    for _ in range(n):
        occupied = rng.random() < psi
        visits = [rng.random() for _ in range(k)]
        rows[''.join('1' if occupied and u < p else '0' for u in visits)] += 1
    return rows


def budget(path, p, seed_base):
    # Independent replicates per design; estimators in a row use identical histories.
    R, psi, total = 400, .65, 480
    rows = []
    for k in (1,2,3,4,6,8):
        rng = random.Random(seed_base+k)
        samples = {name:[] for name in ("naive","oracle","joint")}
        boundary = undetermined = 0
        for _ in range(R):
            s = summarize(simulate(total//k,k,psi,p,rng))
            a = fit(s)
            samples["naive"].append(s.seen/s.n)
            samples["oracle"].append(s.seen/s.n/ever(p,k))
            if a["psi"] is None:
                undetermined += 1
            else:
                samples["joint"].append(a["psi"])
            boundary += a["status"] == "boundary"
        theory = psi*ever(p,k)
        for method,values in samples.items():
            if values:
                mean = statistics.mean(values)
                se = statistics.stdev(values)/math.sqrt(len(values))
                bias = mean-psi
                losses = [(x-psi)**2 for x in values]
                rmse = math.sqrt(statistics.mean(losses))
                # Delta method on independent replicate squared errors.
                se_rmse = statistics.stdev(losses)/(2*rmse*math.sqrt(len(values))) if rmse else 0.
                if method == "naive" and abs(mean-theory)>4*se:
                    raise ArithmeticError(f"K={k}: 朴素基线与理论期望相差逾四个标准误")
            else:
                mean = bias = rmse = se = se_rmse = ""
            rows.append([total,total//k,k,R,seed_base+k,method,len(values),mean,bias,rmse,se,theory,boundary,undetermined,psi,p,se_rmse])
    csv_file(path,["visits","sites","k","replicates","seed","method","n_estimates","mean_psi",
        "bias_psi","rmse_psi","mcse_mean","expected_naive","joint_boundary_count","joint_unidentified_count","true_psi","true_p","mcse_rmse"],rows)


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--out",type=Path,default=ROOT/"results")
    args = arg.parse_args()
    out = args.out
    out.mkdir(parents=True,exist_ok=True)
    histories = simulate(120,4,.65,.25,random.Random(441726))
    sample_path = out/"simulated_histories.csv"
    csv_file(sample_path,["history","count"],sorted(histories.items()))
    for k in (1,2,4):
        run(sample_path,k,out/f"visit{k}",60)
    run(ROOT/"examples/low_detect.csv",None,out/"low",60)
    contrasts = []
    for name in ("two_A","two_B","same_seen_more_repeats","low_detect","all_zero","perfect"):
        for first in (1,None):
            s = summarize(read_histories(ROOT/f"examples/{name}.csv",first))
            a = fit(s)
            contrasts.append([name,s.k,s.n,s.seen,s.hits,s.seen/s.n,a["status"],a["psi"],a["p"],a["ridge"]])
    csv_file(out/"contrasts.csv",["case","k","n","seen","hits","naive","status","psi","p","ridge"],contrasts)
    budget(out/"budget.csv",.25,719338)
    budget(out/"budget_high.csv",.8,819338)
    mixtures(out/"heterogeneity")
    print(f"固定总访问次数实验与构造对照已写至 {out}")


if __name__ == "__main__":
    main()
