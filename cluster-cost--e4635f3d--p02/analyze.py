"""Convert fixed-transition block moments into autocorrelation-adjusted sampling costs."""
import argparse
import csv
import json
import math
import os
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import t as student

from experiment import COLUMNS, TC, exact


def csv_file(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)


def autocorr(x):
    y = x-x.mean()
    n = len(y)
    power = np.fft.rfft(y, n=2*n)
    cov = np.fft.irfft(power.conj()*power, n=2*n)[:65] / np.arange(n,n-65,-1)
    if cov[0]<=0:
        raise ValueError("observable has zero variance; use a longer chain or a higher temperature")
    return cov/cov[0]


def log_ratio(a,b):
    """W/M efficiency equals C_M/C_W. Independent log-cost means, Welch t."""
    x,y=np.log(a),np.log(b)
    vx,vy=x.var(ddof=1)/len(x),y.var(ddof=1)/len(y)
    se=math.sqrt(vx+vy)
    delta=x.mean()-y.mean()
    if not se:
        return tuple([math.exp(delta)]*3)
    df=(vx+vy)**2/(vx*vx/(len(x)-1)+vy*vy/(len(y)-1))
    margin=se*student.ppf(.975,df)
    return tuple(np.exp([delta,delta-margin,delta+margin]))


def split_rhat(x):
    # Classical split-Rhat of block means. This is an auxiliary mean diagnostic.
    half=x.shape[1]//2
    s=x[:,:2*half].reshape(-1,half)
    w=s.var(axis=1,ddof=1).mean()
    return math.sqrt(((half-1)*w/half+s.mean(1).var(ddof=1))/w)


WIDTHS = (32, 64, 128, 256, 512, 1024, 2048, 4096)


def eligible_widths(n):
    """Keep complete equal batches, with at least eight variance replicates."""
    return [w for w in WIDTHS if n % w == 0 and n // w >= 8]


def primary_width(n):
    choices = eligible_widths(n)
    return max((w for w in choices if n//w >= 32), default=min(choices))


def analysis(study, out, budget, precision):
    meta=json.loads((study/"manifest.json").read_text())
    if meta["schema"]!=1 or meta["columns"]!=COLUMNS or meta["blocks"]<512 or meta["blocks"]%512:
        raise ValueError("unsupported study format")
    chain_rows=[]; cost_rows=[]; acf_rows=[]; summaries=[]; ratios=[]
    curves=defaultdict(list); cluster=defaultdict(list); detail=defaultdict(list)
    costs=defaultdict(list)
    with np.load(study/"blocks.npz",allow_pickle=False) as store:
        for rec in meta["chains"]:
            L,T,method=rec["L"],rec["T"],rec["method"]
            stride,blocks=rec["stride"],meta["blocks"]
            raw=store[rec["key"]].T
            if raw.shape!=(blocks,len(COLUMNS)):
                raise ValueError("block archive does not match manifest")
            expected=4*raw[:,5] if method=="wolff" else 4*stride
            if not np.all(raw[:,4]==expected):
                raise ValueError("inconsistent neighbor counters")
            work=raw[:,4].mean()
            transitions=blocks*stride
            chain_rows.append(dict(key=rec["key"],L=L,T=T,method=method,rep=rec["replicate"],
                                   start=rec["start"],stride=stride,production_transitions=transitions,
                                   production_slots=raw[:,4].sum(),mean_flips_per_transition=raw[:,5].sum()/transitions,
                                   mean_rng_per_transition=raw[:,6].sum()/transitions,
                                   warm_slots=rec["warm_slots"],production_cpu_seconds=rec["production_cpu_seconds"]))
            if method=="wolff":
                cluster[(L,T)].append(raw[:,5]/stride)
            for obs,col in (("energy",0),("abs_m",2)):
                x=raw[:,col].astype(float)/(stride*L*L)
                x2=raw[:,col+1].astype(float)/(stride*L**4)
                g=(L,T,obs,method)
                curves[g].append(autocorr(x)); detail[g].append(x)
                for fraction,n in (("first_half",blocks//2),("full",blocks)):
                    marginal=x2[:n].mean()-x[:n].mean()**2
                    if marginal<=0:
                        raise ValueError("zero observable variance; use more data")
                    for width in eligible_widths(n):
                        batch=x[:n].reshape(-1,width).mean(axis=1)
                        vb=batch.var(ddof=1)
                        if vb<=0:
                            raise ValueError("no between-batch variation")
                        ineff=width*stride*vb/marginal
                        slots_per_ess=ineff*raw[:n,4].mean()/stride
                        costs[(L,T,obs,method,fraction,width)].append(slots_per_ess)
                        if fraction=="full" and width==primary_width(blocks):
                            cost_rows.append(dict(key=rec["key"],L=L,T=T,method=method,rep=rec["replicate"],obs=obs,
                                  mean=x.mean(),marginal_sd=math.sqrt(marginal),mcse=math.sqrt(vb/len(batch)),
                                  ineff_transitions=ineff,neighbor_slots_per_ess=slots_per_ess,
                                  flips_per_ess=ineff*raw[:,5].mean()/stride,
                                  cpu_seconds_per_ess=rec["production_cpu_seconds"]*slots_per_ess/(blocks*work)))
    for g, series in detail.items():
        L,T,obs,method=g
        arr=np.asarray(series); means=arr.mean(axis=1)
        se=means.std(ddof=1)/math.sqrt(len(means))
        ref=exact(4,T)[obs] if L==4 else None
        z = None
        if ref is not None:
            delta = float(means.mean() - ref)
            z = delta/se if se > 0 else (0.0 if delta == 0 else math.copysign(math.inf,delta))
        rows=[r for r in cost_rows if (r["L"],r["T"],r["obs"],r["method"])==g]
        cost=math.exp(np.mean(np.log([r["neighbor_slots_per_ess"] for r in rows])))
        variance=np.mean([r["marginal_sd"]**2 for r in rows])
        geom=lambda vals: float(np.exp(np.mean(np.log(vals))))
        summaries.append(dict(L=L,T=T,observation=obs,method=method,chains=len(means),
                    mean=means.mean(),chain_mean_se=se,split_rhat=split_rhat(arr),exact=ref,z=z,
                    within_four_se=bool(abs(z)<=4) if z is not None else None,
                    batch_width=primary_width(meta["blocks"]), marginal_variance=variance,
                    slots_per_ess=cost,ess_per_million=1e6/cost,ess_for_budget=budget/cost,
                    expected_mcse=math.sqrt(variance*cost/budget),slots_for_target_mcse=math.ceil(variance*cost/precision**2),
                    flips_per_ess=geom([r["flips_per_ess"] for r in rows]),
                    cpu_seconds_per_ess=np.mean([r["cpu_seconds_per_ess"] for r in rows])))
        curve=np.mean(curves[g],axis=0)
        acf_rows.extend(dict(L=L,T=T,obs=obs,method=method,lag_blocks=k,acf=v) for k,v in enumerate(curve))
    scale_rows=[]
    for group in costs:
        L,T,obs,method,frac,width=group
        batches=(meta["blocks"] if frac=="full" else meta["blocks"]//2)//width
        cost=float(np.exp(np.mean(np.log(costs[group]))))
        scale_rows.append(dict(L=L,T=T,obs=obs,method=method,length=frac,batch_width=width,
                               batches_per_chain=batches,slots_per_ess=cost,ess_per_million=1e6/cost))
        if method!="metro":
            continue
        ratio,lo,hi=log_ratio(costs[group],costs[(L,T,obs,"wolff",frac,width)])
        ratios.append(dict(L=L,T=T,obs=obs,length=frac,batch_width=width,
                           batches_per_chain=batches,primary=(frac=="full" and width==primary_width(meta["blocks"])),
                           ratio=ratio,lower_95=lo,upper_95=hi))
    out.mkdir(parents=True,exist_ok=True)
    for name,rows in (("chains",chain_rows),("chain_errors",cost_rows),("cost",summaries),("ratios",ratios),("scales",scale_rows),("acf",acf_rows)):
        csv_file(out/(name+".csv"),rows)
    return meta,summaries,ratios,detail,curves,cluster


def chart(out,summaries,ratios,detail,curves,cluster):
    # Use an ephemeral writable cache on machines without a writable home.
    with tempfile.TemporaryDirectory() as cache:
        os.environ.setdefault("MPLCONFIGDIR",cache)
        os.environ.setdefault("XDG_CACHE_HOME",cache)
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.ticker import ScalarFormatter
        fig, axes=plt.subplots(2,2,figsize=(10.8,7.4),layout="constrained")
        colors=["#195d73","#b44c2b","#79528d","#5c722c"]
        temperatures=sorted(set(r["T"] for r in summaries))
        for ax,obs,name in zip(axes[0],("energy","abs_m"),("Energy per spin","Absolute magnetization per spin")):
            for j,T in enumerate(temperatures):
                r=sorted((s for s in ratios if s["obs"]==obs and s["T"]==T and s["primary"]),key=lambda s:s["L"])
                x=[s["L"] for s in r]; y=np.array([s["ratio"] for s in r])
                ax.errorbar(x,y,yerr=[y-np.array([s["lower_95"] for s in r]),np.array([s["upper_95"] for s in r])-y],
                           capsize=3,marker="o",label=f"T = {T:.3f}",color=colors[j%len(colors)])
            ax.axhline(1,color=".4",ls="--",lw=1)
            ax.set(yscale="log",title=name,xlabel="Lattice width L",ylabel="Wolff / Metropolis ESS per edge check",xticks=sorted(set(s["L"] for s in ratios)))
            ax.yaxis.set_major_formatter(ScalarFormatter())
            ax.legend()
        L=max(r["L"] for r in ratios)
        T=min(temperatures,key=lambda t:abs(t-TC))
        for j,m in enumerate(("metro","wolff")):
            ac=np.mean(curves[(L,T,"abs_m",m)],axis=0)
            axes[1,0].plot(np.arange(len(ac)),ac,label=m,color=colors[j],lw=1.8)
            vals=detail[(L,T,"abs_m",m)][0][:128]
            axes[1,1].plot(np.arange(len(vals)),vals,label=m,color=colors[j],lw=1.1,alpha=.85)
        axes[1,0].set(title=f"Block-mean autocorrelation  |  L={L}, T={T:.3f}",xlabel="Lag (method-specific fixed blocks)",ylabel="ACF of |m|")
        axes[1,1].set(title="One ordered-start chain after warm-up",xlabel="Recorded block (method-specific)",ylabel="Block mean |m|")
        for ax in axes.flat:
            ax.grid(axis="y",alpha=.2); ax.spines[["top","right"]].set_visible(False)
        axes[1,0].legend(); axes[1,1].legend()
        fig.suptitle("Equilibrium sampling cost on a periodic Ising square",fontsize=16,fontweight="bold")
        fig.savefig(out/"efficiency.png",dpi=155)
        plt.close(fig)


def report(study,out,budget,precision):
    meta,summary,ratios,detail,curves,cluster=analysis(study,out,budget,precision)
    chart(out,summary,ratios,detail,curves,cluster)
    rows=[r for r in ratios if r["primary"]]
    text=["# 邻边检查预算的实测结果","",
          f"每格每算法 {min(r['chains'] for r in summary)} 条链，每链 {meta['blocks']} 个生产块，主批宽 {primary_width(meta['blocks'])}。每一行的效率比为 Wolff / Metropolis，大于 1 代表相同邻边检查预算下 Wolff 给出更多有效样本。区间为跨种子的逐格近似 95% Welch 区间。","",
          "| L | T | 观测量 | 效率比 | 95% 区间 |","|---:|---:|---|---:|---:|"]
    for r in rows:
        name="E/N" if r["obs"]=="energy" else "abs(m)"
        text.append(f"| {r['L']} | {r['T']:.4f} | {name} | {r['ratio']:.2f} | {r['lower_95']:.2f}–{r['upper_95']:.2f} |")
    refs=[r for r in summary if r["within_four_se"] is not None]
    failures=[r for r in refs if not r["within_four_se"]]
    text+=["","## 小晶格校准","",f"L=4 共 {len(refs)} 个算法 × 温度 × 观测量组合完成枚举对照，四倍独立链标准误之外有 {len(failures)} 项。详情见 cost.csv 的 exact、z 与 within_four_se 列。","","## 预算换算","",f"cost.csv 按生产阶段 {budget:,} 次近邻检查和目标标准误 {precision:g} 换算。预热另计。小预算或有效样本很少时，大样本近似的预测可能不稳定。"]
    if not refs:
        text[text.index("## 小晶格校准")+2]="本次输入没有 L=4 链；请用含 L=4 的网格独立执行枚举对照。"
    if failures:
        text.extend(["","### 超过阈值的条件",""])
        text.extend(f"- {r['method']}, T={r['T']:.6f}, {r['observation']}: z={r['z']:+.2f}" for r in failures)
    spec=next((r for r in rows if r["L"]==24 and abs(r["T"]-TC)<1e-10 and r["obs"]=="abs_m"),None)
    if spec:
        verdict="支持" if spec["lower_95"]>1 else "反证" if spec["upper_95"]<=1 else "证据不足"
        text+=["","## 预先指定的判断","",f"L=24 临界点的绝对磁化效率比为 {spec['ratio']:.2f}，95% 区间 {spec['lower_95']:.2f}–{spec['upper_95']:.2f}。按立项判据记为“{verdict}”。"]
    if spec:
        text+=["","### 批宽与链长对照","",
               "表中为同一 L=24 临界绝对磁化的效率比。区间仅涵盖各自固定宽度的种子波动。","",
               "| 每批块数 | 前半链 | 全链 | 全链 95% 区间 |","|---:|---:|---:|---:|"]
        critical=[r for r in ratios if r["L"]==24 and abs(r["T"]-TC)<1e-10 and r["obs"]=="abs_m"]
        half={r["batch_width"]:r["ratio"] for r in critical if r["length"]=="first_half"}
        for r in critical:
            if r["length"]=="full":
                w=r["batch_width"]
                h=f"{half[w]:.2f}" if w in half else "—"
                text.append(f"| {w} | {h} | {r['ratio']:.2f} | {r['lower_95']:.2f}–{r['upper_95']:.2f} |")
    (out/"report.md").write_text("\n".join(text)+"\n")
    if failures:
        raise ValueError(f"{len(failures)} L=4 checks exceed four independent-chain standard errors; see cost.csv")
    print(out/"report.md")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("study",type=Path)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--budget",type=int,default=1000000)
    p.add_argument("--target-se",type=float,default=.01)
    a=p.parse_args()
    try:
        if a.budget<=0 or a.target_se<=0 or not math.isfinite(a.target_se):
            raise ValueError("budget and target-se must be positive and finite")
        report(a.study,a.out,a.budget,a.target_se)
    except (KeyError, OSError,ValueError) as error:
        p.exit(2,f"error: {error}\n")
