"""Post-review paired sensitivity to reference choice and B clock quality."""
import argparse
import csv
import json
import math
import sys
from contextlib import nullcontext
from pathlib import Path

from run import exact_theory, measure, paired_loss, record_stream, reported_theory, summarize, validate


def comparison(sigma, loading, n, reference):
    return reported_theory(sigma,loading,n,0,1 if reference == "B" else 2)


def crossings(sigmas, loading, n, grid, reference):
    ref = 1 if reference == "B" else 2

    def delta(b):
        return exact_theory([sigmas[0],b,sigmas[2]],loading,n,0,ref)["loss_delta"]

    values = [delta(b) for b in grid]
    roots = [b for b, y in zip(grid, values) if y == 0]
    for lo, hi, left, right in zip(grid, grid[1:], values, values[1:]):
        if not (left < 0 < right or right < 0 < left):
            continue
        while True:
            mid = lo + (hi-lo)/2
            if mid == lo or mid == hi:
                break
            value = delta(mid)
            if value == 0:
                lo = hi = mid
                break
            if (value < 0) == (left < 0):
                lo = mid
            else:
                hi = mid
        roots.append((lo+hi)/2)
    return sorted(set(roots))


def sweep(bench, plan, raw=None):
    validate(bench)
    grid = plan["sigma_B"]
    if not isinstance(grid,list) or len(grid)<2 or any(
        type(x) not in (int,float) or not math.isfinite(x) or not 0 <= x <= 1e6
        for x in grid
    ) or sorted(set(grid)) != grid:
        raise ValueError("sigma_B 网格至少两个数，须严格递增且在 0 至一百万之间")
    n, names = plan["n"],plan["scenarios"]
    if type(n) is not int or not 2 <= n <= 20000:
        raise ValueError("n 须在 2 至 20000 之间")
    if not isinstance(names,list) or not names or any(
        not isinstance(name,str) or name not in bench["scenarios"] for name in names
    ) or len(set(names)) != len(names):
        raise ValueError("使用基准实验中互异的有效情景名")
    if bench["repeats"] * n * len(grid) * len(names) > 12_000_000:
        raise ValueError("网格超过一千二百万个三钟时刻")
    if raw is not None:
        raw.writerow(["scenario","n","sigma_B","trial","truth_A","hat_A","baseline_AB","baseline_AC",
                      "truth_residual","paired_loss_AB","paired_loss_AC"])
    result = []
    for name in names:
        loading = bench["scenarios"][name]
        cases = []
        for b in grid:
            sigma = [bench["sigma"][0], b, bench["sigma"][2]]
            rng = record_stream(bench["seed"], name, n)
            theories = [comparison(sigma,loading,n,ref) for ref in ("B","C")]
            rows = []
            for trial in range(bench["repeats"]):
                hat,pairs = measure(rng,n,sigma,loading)
                row = (hat[0],pairs[0],pairs[2])
                rows.append(row)
                if raw is not None:
                    truth = theories[0]
                    raw.writerow([name,n,b,trial,truth["truth"],*row,truth["truth_residual"],
                                  paired_loss(row[0],row[1],truth),paired_loss(row[0],row[2],truth)])
            for idx, (reference,theory) in enumerate(zip(("B","C"),theories),1):
                stats = summarize([(row[0],row[idx]) for row in rows],theory)
                cases.append({"sigma_B":b,"reference":reference,
                              "analytic_delta":theory["loss_delta"],
                              "paired_delta":stats["loss_delta"],"paired_se":stats["loss_delta_se"],
                              "ci95":stats["loss_delta_ci95"]})
        roots = {ref:crossings(bench["sigma"],loading,n,grid,ref) for ref in ("B","C")}
        result.append({"scenario":name,"cells":cases,"bracketed_crossings":roots})
    return {"n":n,"repeats":bench["repeats"],"results":result}


def main():
    parser = argparse.ArgumentParser(description="钟 A 的参考选择与钟 B 噪声敏感性")
    parser.add_argument("plan",type=Path)
    parser.add_argument("--raw",type=Path,help="追加分析逐次 CSV")
    parser.add_argument("--json",action="store_true")
    args = parser.parse_args()
    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        bench_path = args.plan.parent / plan["bench"]
        bench = json.loads(bench_path.read_text(encoding="utf-8"))
        if args.raw and args.raw.resolve() in (args.plan.resolve(),bench_path.resolve()):
            raise ValueError("记录路径须与配置路径不同")
        context = args.raw.open("w",encoding="utf-8",newline="") if args.raw else nullcontext()
        with context as handle:
            result = sweep(bench,plan,csv.writer(handle) if handle else None)
    except (ValueError,KeyError,TypeError,OSError,OverflowError) as error:
        parser.exit(2,f"输入错误 {error}\n")
    if args.json:
        json.dump(result,sys.stdout,ensure_ascii=False,indent=2,allow_nan=False)
        print()
    else:
        print("目标钟 A：帽减直接参考的平方误差差（负值有利于帽）。")
        for case in result["results"]:
            print(case["scenario"],"   B 独立标准差   参考    解析差   配对模拟差       95% 模拟区间")
            for row in case["cells"]:
                lo,hi = row["ci95"]
                print(f"{row['sigma_B']:18.3g}     {row['reference']} {row['analytic_delta']:11.6g}"
                      f" {row['paired_delta']:11.6g}  [{lo:11.6g}, {hi:11.6g}]")
            print("解析差符号交叉点（B 的标准差）",case["bracketed_crossings"])


if __name__ == "__main__":
    main()
