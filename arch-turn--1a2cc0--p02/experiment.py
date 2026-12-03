"""Run a single geometry or the preregistered deterministic matrix."""
import argparse
import csv
import json
from pathlib import Path
from energy import LEVELS, barrier_curve, energy_figure, stationary_points
from arch import Arch, arc_path, load_sequence, newton, true_roots


def save_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def chart(folder, arch, curve, arc, load, ds, fraction):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.ticker import MultipleLocator
    fig, ax = plt.subplots(figsize=(9, 5), layout="constrained")
    fig.set_facecolor("#faf8f1")
    ax.set_facecolor("#faf8f1")
    ax.axhline(0, color="#b1b3ac", lw=.8)
    ax.plot([q["x"] for q in curve], [q["p"] for q in curve], color="#252c30",
            lw=2.8, label="Displacement control")
    ax.scatter([q["x"] for q in arc if q["status"] == "converged"],
               [q["p"] for q in arc if q["status"] == "converged"],
               s=14, color="#007c76", label=f"Pseudo-arclength  ·  ds={ds:g}", zorder=3)
    ok = [dict(x=0, p=0, status="converged")] + [q for q in load if q["status"]=="converged"]
    ax.plot([q["x"] for q in ok], [q["p"] for q in ok], ls="--", marker="o", lw=1,
            ms=4, color="#c15322", label=f"Load control  ·  increment={fraction:g} × peak")
    for label, x in [("Peak", arch.peak_x), ("Trough", 2-arch.peak_x)]:
        p = arch.load(x)
        ax.scatter(x,p,facecolors="#faf8f1",edgecolors="#252c30",s=60,zorder=5)
        ax.annotate(f"{label} ({x:.3f}, {p:+.3f})", (x,p), xytext=(8,9 if p>0 else -14),
                    textcoords="offset points",size=9)
    ax.set(xlabel="Downward displacement   u / h", ylabel="Downward load   P / (EA r³)",
           title=f"Equilibrium through two folds     ·     rise/span = {arch.rise_span:g}")
    ax.margins(y=.12)
    ax.xaxis.set_major_locator(MultipleLocator(.25))
    ax.grid(axis="y",alpha=.18)
    ax.spines[["top","right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0,1.01), fontsize=8)
    fig.savefig(folder/"equilibrium.png",dpi=160)
    plt.close(fig)


def run(folder, height, steps, fractions, make_chart, energy_factor=.75):
    arch = Arch(height)
    peak = arch.load(arch.peak_x)
    curve = [dict(x=i/100, p=arch.load(i/100)) for i in range(233)]
    save_csv(folder/"displacement.csv", curve)
    seeds = [("start", 0.), ("flat", 1.), ("inverted", 2.4), ("fold", arch.peak_x)]
    roots, attempts = [], []
    for factor in [0.95, 1., 1.05]:
        target = factor*peak
        for x in true_roots(arch,target):
            roots.append(dict(factor=factor,p=target,x=x,residual=abs(arch.load(x)-target)))
        for label, initial in seeds:
            result = newton(arch,target,initial)
            attempts.append(dict(factor=factor,seed=label,initial=initial,**result))
    save_csv(folder/"roots.csv", roots)
    save_csv(folder/"initial_guesses.csv", attempts)
    arc_rows, load_rows = [], []
    paths, histories = [], []
    for ds in steps:
        path = arc_path(arch,ds)
        arc_rows.extend(dict(ds=ds,**q) for q in path)
        crossings = []
        for xfold in [arch.peak_x,2-arch.peak_x]:
            for a,b in zip(path,path[1:]):
                if a["x"] < xfold <= b["x"] and b["status"]=="converged":
                    crossings.append([a["step"],b["step"]])
        paths.append(dict(ds=ds,status=path[-1]["status"],end_x=path[-1]["x"],
                          brackets=crossings,max_residual=max(q["residual"] for q in path),
                          max_plane=max(q["plane"] for q in path)))
    for fraction in fractions:
        loading = load_sequence(arch,fraction)
        load_rows.extend(dict(increment=fraction,**q) for q in loading)
        end = loading[-1]
        histories.append(dict(increment=fraction,attempts=len(loading),
                              terminal_factor=end["fraction"],status=end["status"],
                              jumps=[q["step"] for q in loading if q["jump"]]))
    save_csv(folder/"continuation.csv",arc_rows)
    save_csv(folder/"load_steps.csv",load_rows)
    result=dict(rise_span=height, fold_x=arch.peak_x, fold_p=peak, paths=paths, loading=histories,
                roots_per_level=[sum(q["factor"]==f for q in roots) for f in [.95,1.,1.05]])
    levels = sorted(set(LEVELS) | {energy_factor})
    energies = {f: stationary_points(height,f) for f in levels}
    save_csv(folder/"energy.csv", [state for states in energies.values() for state in states])
    barriers = barrier_curve(height)
    save_csv(folder/"barriers.csv", barriers)
    result["energy_factor"] = energy_factor
    if make_chart:
        energy_figure(folder/"energy.png", arch, energy_factor, energies[energy_factor],barriers)
        chart(folder,arch,curve,path,loading,ds,fraction)
    (folder/"summary.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rise-span",type=float,default=.075,help="h/(2a), range .005 to .25")
    parser.add_argument("--arc-step",type=float,default=.07,help="step in normalized (x,p) plane")
    parser.add_argument("--load-step",type=float,default=.12,help="fraction of first peak per step")
    parser.add_argument("--matrix",action="store_true",help="use all preregistered parameter levels")
    parser.add_argument("--energy-factor",type=float,default=.75,help="dead load / positive peak, range [-1.25,1.25]")
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    if not (.005 <= args.rise_span <= .25 and .005 <= args.arc_step <= .25
            and .01 <= args.load_step <= .5):
        parser.error("require .005 ≤ rise-span ≤ .25, .005 ≤ arc-step ≤ .25, .01 ≤ load-step ≤ .5")
    if not -1.25 <= args.energy_factor <= 1.25:
        parser.error("require -1.25 ≤ energy-factor ≤ 1.25")
    if args.matrix:
        jobs=[(h,[.025,.07,.14],[.05,.12,.27]) for h in [.025,.075,.15]]
    else:
        jobs=[(args.rise_span,[args.arc_step],[args.load_step])]
    for height,steps,fractions in jobs:
        folder=args.out/(f"rise-{height:g}" if args.matrix else "")
        folder.mkdir(parents=True,exist_ok=True)
        result=run(folder,height,steps,fractions,True,args.energy_factor)
        print(f"{folder}  peak=({result['fold_x']:.6f}, {result['fold_p']:.6f}) "
              f"roots={result['roots_per_level']}  last load={result['loading'][-1]['status']}")


if __name__ == "__main__":
    main()
