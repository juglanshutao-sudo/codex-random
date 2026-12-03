"""Three-cornered hat bench for iid synchronous fractional-frequency residuals."""
import argparse
import csv
import hashlib
import json
import math
import random
import statistics
import sys
from fractions import Fraction
from pathlib import Path

from v0.check import witness

LABELS = "ABC"


def vector(values, positive=False):
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError("每个钟参数必须是三个数")
    for value in values:
        if type(value) not in (int, float) or not math.isfinite(value) or abs(value) > 1e6:
            raise ValueError("钟参数必须是有限数，绝对值不超过一百万")
        if positive and value < 0:
            raise ValueError("独立噪声标准差必须非负")
    return values


def validate(config):
    if not isinstance(config, dict):
        raise ValueError("输入应为 JSON 对象")
    vector(config["sigma"], positive=True)
    reps, lengths, loads = config["repeats"], config["lengths"], config["scenarios"]
    if type(config["seed"]) is not int or type(reps) is not int or not 2 <= reps <= 5000:
        raise ValueError("种子须为整数，重复数在 2 至 5000 之间")
    if not isinstance(lengths, list) or not lengths or any(
        type(n) is not int or not 2 <= n <= 20000 for n in lengths
    ) or len(set(lengths)) != len(lengths):
        raise ValueError("记录长度须为互异的 2 至 20000 整数")
    if not isinstance(loads, dict) or not loads:
        raise ValueError("至少指定一种载荷")
    for name, values in loads.items():
        if not name.strip():
            raise ValueError("情景名称不能为空")
        vector(values)
    if reps * sum(lengths) * len(loads) > 12_000_000:
        raise ValueError("一次实验最多合成一千二百万个三钟时刻")


def exact_theory(sigma, loading, n, pivot, reference):
    """Use exact arithmetic on the supplied parameters; only a few cells per run."""
    other = 3 - pivot - reference
    s = [Fraction(x)**2 for x in sigma]
    load = [Fraction(x) for x in loading]
    a = load[pivot] - load[reference]
    b = load[pivot] - load[other]
    truth = s[pivot] + load[pivot]**2
    p, q = s[pivot]+s[reference]+a*a, s[pivot]+s[other]+b*b
    h = s[pivot] + a*b
    hat_var = (p*q + h*h)/(n-1)
    base_var = 2*p*p/(n-1)
    # Difference of squares retains the difference of biases even with huge common noise.
    delta = hat_var-base_var + (h-p)*(h+p-2*truth)
    return {"truth":truth, "hat_expectation":h, "base_expectation":p,
            "hat_mse":hat_var+(h-truth)**2, "base_mse":base_var+(p-truth)**2,
            "loss_delta":delta}


def reported_theory(sigma, loading, n, pivot, reference):
    exact = exact_theory(sigma, loading, n, pivot, reference)
    report = {key:float(value) for key,value in exact.items()}
    # A rounded absolute variance may hide a small term. Keep its rounding residual.
    report["truth_residual"] = float(exact["truth"] - Fraction(report["truth"]))
    return report


def population(sigma, loading, n):
    return [reported_theory(sigma,loading,n,i,(i+1)%3) for i in range(3)]


def measure(rng, n, sigma, loading):
    # Work in contrast space. A common carrier may dwarf every local noise term.
    # AB, BC, CA form a cycle; for pivot A we pair AB with minus CA.
    gain = [loading[i] - loading[(i+1)%3] for i in range(3)]
    means = [0., 0., 0.]
    sums = [0., 0., 0.]
    products = [0., 0., 0.]
    for t in range(1, n+1):
        common = rng.gauss(0, 1)
        noise = [rng.gauss(0, s) for s in sigma]
        contrast = [(noise[i] - noise[(i+1)%3]) + gain[i]*common for i in range(3)]
        delta = [value - mean for value, mean in zip(contrast, means)]
        for i in range(3):
            means[i] += delta[i] / t
        for i in range(3):
            k = (i+2)%3
            sums[i] += delta[i] * (contrast[i] - means[i])
            products[i] -= delta[i] * (contrast[k] - means[k])
    return [s/(n-1) for s in products], [s/(n-1) for s in sums]


def paired_loss(hat, base, theory):
    signed_sum = math.fsum((hat,base,-2*theory["truth"],-2*theory["truth_residual"]))
    return (hat-base)*signed_sum


def summarize(rows, theory):
    h, b = zip(*rows)
    truth = theory["truth"]
    residual = theory["truth_residual"]
    diffs = [paired_loss(hat,base,theory) for hat,base in rows]
    delta = statistics.mean(diffs)
    se = statistics.stdev(diffs) / math.sqrt(len(diffs))
    result = {"analytic":theory,"loss_delta":delta,"loss_delta_se":se,
              "loss_delta_ci95":[delta-1.96*se, delta+1.96*se]}
    for key, estimates in (("hat",h), ("base",b)):
        result[key] = {
            "bias": statistics.mean(math.fsum((x,-truth,-residual)) for x in estimates),
            "mse": statistics.mean(math.fsum((x,-truth,-residual))**2 for x in estimates),
            "negative_fraction": sum(x < 0 for x in estimates)/len(estimates),
            "mean_se": statistics.stdev(estimates)/math.sqrt(len(estimates))
        }
    return result


def record_stream(seed, name, n):
    key = json.dumps([seed,name,n]).encode()
    return random.Random(int.from_bytes(hashlib.sha256(key).digest(),"big"))


def experiment(config, raw=None):
    validate(config)
    results = []
    if raw is not None:
        raw.writerow(["scenario","n","trial","clock","true_variance","hat","baseline",
                      "truth_residual","paired_loss_delta"])
    for name, loading in config["scenarios"].items():
        for n in config["lengths"]:
            # Named, stable streams make case order immaterial.
            rng = record_stream(config["seed"], name, n)
            theory = population(config["sigma"], loading, n)
            rows = [[], [], []]
            for trial in range(config["repeats"]):
                hat, base = measure(rng, n, config["sigma"], loading)
                for i in range(3):
                    rows[i].append((hat[i],base[i]))
                    if raw is not None:
                        raw.writerow([name,n,trial,LABELS[i],theory[i]["truth"],hat[i],base[i],
                                      theory[i]["truth_residual"],paired_loss(hat[i],base[i],theory[i])])
            results.append({"scenario":name,"n":n,"clocks":{
                LABELS[i]:summarize(rows[i], theory[i]) for i in range(3)}})
    return {"config":config,"results":results,"identifiability":witness()}


def main():
    parser = argparse.ArgumentParser(description="三角帽与参考钟差分的可复现实验")
    parser.add_argument("config", type=Path, help="实验配置 JSON")
    parser.add_argument("--raw", type=Path, help="逐试次估计 CSV")
    parser.add_argument("--json", action="store_true", help="输出完整统计与整数证书")
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text(encoding="utf-8"))
        validate(config)
        if args.raw is None:
            report = experiment(config)
        else:
            if args.raw.resolve() == args.config.resolve():
                raise ValueError("记录路径须与配置路径不同")
            with args.raw.open("w",newline="",encoding="utf-8") as output:
                report = experiment(config,csv.writer(output))
    except (OSError, ValueError, KeyError, OverflowError) as error:
        parser.exit(2, f"输入错误 {error}\n")
    if args.json:
        json.dump(report,sys.stdout,ensure_ascii=False,indent=2,allow_nan=False)
        print()
    else:
        print("A 钟的配对平方损失差（帽 − 基线），负值表示帽估计误差较小。")
        print("情景            n    样本差       95% 模拟区间         解析差     帽负值率")
        for case in report["results"]:
            a = case["clocks"]["A"]
            lo,hi = a["loss_delta_ci95"]
            th = a["analytic"]
            print(f"{case['scenario']:13} {case['n']:4} {a['loss_delta']:11.6g} "
                  f"[{lo:11.6g}, {hi:11.6g}] {th['loss_delta']:11.6g}"
                  f" {a['hat']['negative_fraction']:10.1%}")
        w = report["identifiability"]
        print("整数证书：相同的三条差分序列，样本方差从",w["world_1_sample_variances"],
              "变为",w["world_2_sample_variances"])


if __name__ == "__main__":
    main()
