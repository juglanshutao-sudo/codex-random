"""Simulation design, paired estimators and reproducible exports."""
import csv
import gzip
import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import random
from statistics import fmean, median

from model import Scatter, UndefinedSlope, deming, ols, scatter


def load_design(path):
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    required = {"seeds","sample_sizes","slopes","sigma_x","sigma_y","ratio_factors","repeats"}
    if not isinstance(config, dict) or set(config) != required:
        raise ValueError("design must contain exactly: " + ", ".join(sorted(required)))
    for key in sorted(required):
        seq = config[key] if key != "repeats" else [config[key]]
        if not isinstance(seq, list) or not seq:
            raise ValueError(f"{key}: expected nonempty numeric array")
        for v in seq:
            if type(v) not in (int, float) or not math.isfinite(v):
                raise ValueError(f"{key}: expected finite numbers")
            if key in ("seeds","sample_sizes","repeats") and type(v) is not int:
                raise ValueError(f"{key}: expected integers")
            if key in ("sigma_x","sigma_y","ratio_factors","repeats") and v <= 0:
                raise ValueError(f"{key}: values must be positive")
            if key == "sample_sizes" and v < 3:
                raise ValueError("sample_sizes: minimum is 3")
        if len(set(seq)) != len(seq):
            raise ValueError(f"{key}: repeated levels")
    if 1 not in config["ratio_factors"]:
        raise ValueError("ratio_factors must include 1 (known ratio)")
    return config


def trial_seed(seed,n,trial):
    key = f"axis-noise/v1|{seed}|{n}|{trial}".encode("ascii")
    return int.from_bytes(hashlib.sha256(key).digest()[:8], "big")


def draw(rng_seed, n):
    rng = random.Random(rng_seed)
    return [(rng.gauss(0,1),rng.gauss(0,1),rng.gauss(0,1)) for _ in range(n)]


def observations(draws,beta,sx,sy):
    return [(t, t+sx*u, 2+beta*t+sy*v) for t,u,v in draws]


def export_sample(stream, rows):
    writer = csv.writer(stream)
    writer.writerow(("latent","x","y"))
    writer.writerows(rows)


def method_name(factor):
    return f"deming_x{factor}"


def metrics(slopes, base, beta):
    errors = [s-beta for s in slopes]
    ae = [abs(e) for e in errors]
    paired = [abs(e)-abs(b-beta) for e,b in zip(errors,base)]
    return dict(bias=fmean(errors),mae=fmean(ae),
                rmse=math.sqrt(fmean([e*e for e in errors])),
                median_ae=median(ae),paired_mae_delta=fmean(paired),
                win_fraction=sum(d<0 for d in paired)/len(paired),
                tie_fraction=sum(d==0 for d in paired)/len(paired))


def summary_report(config, summaries, case):
    high = max(config["sigma_x"])
    primary = [r for r in summaries if r["factor"] == 1 and r["sx"] == high]
    lines = ["# 配对标定实验", "",
             f"每个条件 {config['repeats']} 次重复。ΔMAE 为真比 Deming 与同一批次 OLS 的绝对误差之差的平均值。", "",
             f"## 最高横轴噪声 sx={high:g} 的分层判决", "",
             "| 种子 | 样本数 | 真斜率 | sy | ΔMAE | Deming 胜率 |",
             "|---:|---:|---:|---:|---:|---:|"]
    for r in primary:
        lines.append(f"| {r['seed']} | {r['n']} | {r['beta']:g} | {r['sy']:g} | {r['paired_mae_delta']:+.5f} | {r['win_fraction']:.1%} |")
    for seed in config["seeds"]:
        passed = all(r["paired_mae_delta"] < 0 for r in primary if r["seed"] == seed)
        lines += ["", f"种子 {seed} 的各层判决合计为 **{'支持' if passed else '驳回'}**。"]
    lines += ["", "## 预设低噪声条件的首个反例", ""]
    if case:
        lines.append(f"种子 {case['seed']}，n={case['n']}，重复号 {case['trial']}，β={case['beta']:g}，sx={case['sx']:g}，sy={case['sy']:g}。OLS 斜率 {case['ols']:.8f}，真比 Deming 斜率 {case['deming']:.8f}。逐项观测在 counterexample.csv。")
    else:
        lines.append("该条件下没有观测到符合规则的反例。")
    lines += ["", "summary.csv 包含每个错设倍率与 OLS 的分层指标、总体目标及配对胜率。trials.csv.gz 保存逐次样本矩和系数。分层判决描述这些重复的结果，近零协方差可能产生极端有限斜率。", ""]
    missing = [r for r in summaries if r["population_slope"] is None]
    if missing:
        lines += ["## 总体目标的退化方向", "",
                  "summary.csv 对应行的 population_slope 留空。vertical 表示主轴竖直，isotropic 表示白化后各方向等价。其余方法的有限目标和所有逐次样本误差仍可读取。", "",
                  "| 种子 | n | β | sx | sy | 方法 | 总体方向 |", "|---|---:|---:|---:|---:|---|---|"]
        for r in missing:
            lines.append(f"| {r['seed']} | {r['n']} | {r['beta']} | {r['sx']} | {r['sy']} | {r['method']} | {r['population_status']} |")
        lines.append("")
    return "\n".join(lines)


def study(config, out):
    out.joinpath("design.json").write_text(json.dumps(config,indent=2)+"\n")
    factors = config["ratio_factors"]
    summaries, case = [], None
    base_fields = ["seed","n","beta","sx","sy"]
    selected = (config["seeds"][0], min(config["sample_sizes"]), max(config["slopes"]),
                min(config["sigma_x"]), min(config["sigma_y"]))
    grid = list(itertools.product(config["slopes"],config["sigma_x"],config["sigma_y"]))
    with (out/"trials.csv.gz").open("wb") as f, gzip.GzipFile(filename="", fileobj=f, mode="wb",mtime=0) as gz, io.TextIOWrapper(gz,encoding="utf-8",newline="") as raw:
        writer = csv.writer(raw)
        writer.writerow(base_fields + ["trial","trial_seed","mx","my","xx","xy","yy","ols"] +
                        [method_name(k) for k in factors])
        for seed,n in itertools.product(config["seeds"],config["sample_sizes"]):
            store = {cell: [[] for _ in range(1+len(factors))] for cell in grid}
            for trial in range(config["repeats"]):
                local = trial_seed(seed,n,trial)
                draws = draw(local,n)
                for beta,sx,sy in grid:
                    rows = observations(draws,beta,sx,sy)
                    s = scatter([v[1] for v in rows],[v[2] for v in rows])
                    ratio = (sy/sx)**2
                    fits = [ols(s)] + [deming(s,ratio*k) for k in factors]
                    identity = (seed,n,beta,sx,sy)
                    writer.writerow([*identity,trial,local,s.mx,s.my,s.xx,s.xy,s.yy,*fits])
                    for dest, b in zip(store[beta,sx,sy], fits):
                        dest.append(b)
                    known = fits[1+factors.index(1)]
                    if case is None and identity == selected and abs(known-beta)>abs(fits[0]-beta):
                        case = dict(zip(base_fields,identity),trial=trial,ols=fits[0],deming=known)
                        with (out/"counterexample.csv").open("w",newline="") as sample:
                            export_sample(sample,rows)
            for (beta,sx,sy), slopelists in store.items():
                pop = Scatter(0,2,1+sx*sx,beta,beta*beta+sy*sy)
                for k,slopes in zip([None,*factors],slopelists):
                    ratio = (sy/sx)**2*k if k is not None else None
                    try:
                        target = {"population_slope": ols(pop) if k is None else deming(pop,ratio)}
                    except UndefinedSlope as exc:
                        target = {"population_slope": None, "population_status": exc.status}
                    summaries.append(dict(seed=seed,n=n,beta=beta,sx=sx,sy=sy,
                        method="ols" if k is None else method_name(k),
                        factor=k,lambda_y_over_x=ratio,
                        **target,
                        **metrics(slopes,slopelists[0],beta)))
    with (out/"summary.csv").open("w",newline="") as f:
        fields = list(summaries[0])
        if any("population_status" in row for row in summaries):
            if "population_status" not in fields:
                fields.append("population_status")
            for row in summaries:
                row.setdefault("population_status","finite")
        writer = csv.DictWriter(f,fieldnames=fields)
        writer.writeheader()
        writer.writerows(summaries)
    (out/"report.md").write_text(summary_report(config,summaries,case),encoding="utf-8")
