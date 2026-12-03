"""Reproduce the protocol, CSV evidence, and optional reference plot from this folder."""
import argparse
import csv
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import json

from lineage import decimal, exact_distribution, mean, number, read_laws, trajectory

HORIZONS = {0, 1, 2, 5, 10, 20, 50, 100, 500}
FOUNDERS = (1, 2, 5)
EPS = D("1e-12")


def require(ok, name):
    if not ok:
        raise AssertionError(name)


def invalid_cases():
    cases = {
        "negative": {"laws":[{"name":"x","probabilities":[-1,2]}]},
        "empty_array": {"laws":[{"name":"x","probabilities":[]}]},
        "non_normalized": {"laws":[{"name":"x","probabilities":[0.9]}]},
        "nan": {"laws":[{"name":"x","probabilities":[float("nan")]}]},
        "extra_precision": {"laws":[{"name":"x","probabilities":["0.0000000000001",1]}]},
    }
    commands = []
    with tempfile.TemporaryDirectory(dir=".") as folder:
        for label, data in cases.items():
            path = Path(folder) / f"{label}.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            commands.append((label, ["compare", str(path)]))
        for label, flags in [
            ("founders_zero", ["compare","--founders","0"]),
            ("horizon_negative", ["compare","--generations","-1"]),
            ("support_above_128", ["distribution","--generation","8"])]:
            commands.append((label, [*flags,"examples/equal-mean.json"]))
        out = []
        for label, args in commands:
            run = subprocess.run([sys.executable, "lineage.py", *args],
                                 capture_output=True, text=True, check=False)
            require(run.returncode == 2 and run.stderr.startswith("input error:"), label)
            out.append(f"{label}: exit {run.returncode}, {run.stderr.strip()}")
    return out


def run():
    laws = read_laws("examples/controls.json")
    sweep, crossings, checks = io.StringIO(), io.StringIO(), []
    sw, cw = csv.writer(sweep, lineterminator="\n"), csv.writer(crossings, lineterminator="\n")
    sw.writerow(["law","founders","mean","t","by","new","later","never","expected","eventual"])
    cw.writerow(["law","founders","threshold","first_generation","status"])
    exact_count = 0
    max_delta = D(0)
    max_balance = D(0)
    charts = {}
    for n in FOUNDERS:
        for name, p in laws.items():
            _, eventual, rows = trajectory(p, n, 500)
            if n == 1:
                charts[name[0]] = rows
            cutoff = next((r["t"] for r in rows if r["later"] <= D(".01")), None)
            cw.writerow([name,n,"0.01",cutoff,"reached" if cutoff is not None else "right_censored"])
            previous = D(0)
            for r in rows:
                scale = abs(r["by"]+r["later"]+r["never"]-1)
                max_balance = max(max_balance, scale)
                require(scale <= EPS and min(r[k] for k in ("by","new","later","never")) >= 0,
                        f"partition {name} n={n} t={r['t']}")
                require(abs(r["by"]-previous-r["new"]) <= EPS, "first extinction mass")
                previous = r["by"]
                if r["t"] in HORIZONS:
                    sw.writerow([name, n, str(mean(p)), r["t"],
                                 *(number(r[k]) for k in ("by","new","later","never","expected")),
                                 number(eventual)])
                if r["t"] <= 3:
                    pmf = exact_distribution(p, n, r["t"])
                    require(sum(pmf.values()) == 1, "exact total")
                    actual = sum(k * v for k,v in pmf.items())
                    require(actual == n * mean(p)**r["t"], "exact first moment")
                    delta = max(abs(decimal(pmf.get(0,F(0)))-r["by"]), abs(decimal(actual)-r["expected"]))
                    require(delta <= EPS, "convolution mismatch")
                    max_delta = max(delta, max_delta)
                    exact_count += 1
            analytic = {"A": F(2,3), "B": F(0), "C": F(1), "D": F(1), "E": F(0), "F": F(1)}
            require(abs(decimal(analytic[name[0]]**n)-eventual) <= EPS, "analytic fixed point")
    require(charts["A"][50]["expected"] == charts["B"][50]["expected"], "matched mean")
    require(charts["A"][0]["later"]-charts["B"][0]["later"] > D(".5"), "effect size")
    require(charts["C"][100]["later"] > D(".01") and charts["E"][100]["later"] == 0, "critical baseline")
    near = [F("0.499999999999"),F(0),F("0.500000000001")]
    _, val, _ = trajectory(near, 1, 10)
    require(abs(val-decimal(near[0]/near[2])) < D("1e-55") and val < 1, "near-critical root")
    # A geometric death time supplies an exact positive tail even after the CDF rounds to one.
    _, _, long = trajectory([F(9,10),F(1,10)],1,500)
    require(long[-1]["later"] == D("1e-500"), "late tail vanished")
    checks += [f"Validated {len(laws)*len(FOUNDERS)*501} generation rows and {exact_count} complete distributions",
               f"Max probability-partition discrepancy = {max_balance}",
               f"Max exact vs. decimal discrepancy on zero mass or mean = {max_delta}",
               "Analytic roots for all six laws and n=1,2,5: passed",
               f"Near-critical quadratic root = {number(val)}",
               f"Geometric survival after 500 generations = {number(long[-1]['later'])}"]
    checks += invalid_cases()
    Path("demo/sweep.csv").write_text(sweep.getvalue(), encoding="utf-8")
    Path("demo/thresholds.csv").write_text(crossings.getvalue(), encoding="utf-8")
    Path("evidence/verification.txt").write_text("\n".join(checks)+"\n", encoding="utf-8")
    print("\n".join(checks))
    return charts


def plot(charts):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    paper, ink, muted = "#faf8f3", "#18292b", "#52686b"
    fig, (left, right) = plt.subplots(1,2,figsize=(11,5.4))
    fig.patch.set_facecolor(paper)
    fig.subplots_adjust(left=.079, right=.97, top=.71, bottom=.19, wspace=.30)
    fig.text(.078,.905,"Extinction across generations",size=24,weight="bold",color=ink)
    fig.text(.08,.828,"One founder  /  independent offspring  /  exact probability recurrences",
             size=11,color=muted)
    for ax in (left,right):
        ax.set_facecolor(paper)
        ax.grid(axis="y",color="#dfdfd8",linewidth=.8)
        ax.set_axisbelow(True)
        ax.spines[["top","right","left"]].set_visible(False)
        ax.spines["bottom"].set_color("#bcc6bf")
        ax.tick_params(length=0,pad=7,labelcolor=muted)
        ax.set_xlabel("Generation", color=muted, labelpad=8)
        ax.yaxis.set_major_formatter(PercentFormatter(1))
    left.set_title("Same mean, different fates", loc="left",pad=14,color=ink,weight="bold")
    left.set_ylabel("Extinct by generation",color=muted)
    for law, color, label in [("A","#a34d34","A   0 or 2 offspring"),("B","#2e7774","B   1 or 2 offspring")]:
        left.plot(range(31),[float(r["by"]) for r in charts[law][:31]],color=color,lw=2.6,label=label)
    left.axhline(2/3,color="#a34d34",linestyle=":",lw=1.3)
    left.text(21,.705,"Limit  2/3",color="#91442e",size=9)
    left.set(xlim=(0,30),ylim=(-.03,.80))
    left.legend(loc="center right",fontsize=9,frameon=False)
    right.set_title("Critical families can outlast follow-up",loc="left",pad=14,color=ink,weight="bold")
    right.set_ylabel("Extinction still to come",color=muted)
    right.plot(range(1,251),[float(r["later"]) for r in charts["C"][1:251]],color="#6a538e",lw=2.5)
    right.axhline(.01,color=muted,ls=":",lw=1.3)
    cross=next(r for r in charts["C"] if r["later"]<=D(".01"))
    right.scatter([cross["t"]],[float(cross["later"])],color="#6a538e",s=36,zorder=4)
    right.annotate(f"First ≤ 1%: generation {cross['t']}",(cross["t"],.01),xytext=(45,.06),
                   arrowprops=dict(arrowstyle="-",color=muted),fontsize=9,color=ink)
    right.set_yscale("log")
    right.set(xlim=(0,250),ylim=(.006,.55),yticks=[.01,.05,.10,.50])
    right.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    fig.text(.08,.048,"A and B both average 1.2 children. The critical law on the right assigns equal probability to 0 and 2.",
             size=9,color=muted)
    fig.savefig("demo/horizon.png",dpi=135)
    plt.close(fig)


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--plot",action="store_true",help="also render PNG (requires matplotlib)")
    flags = args.parse_args()
    with localcontext() as ctx:
        ctx.prec = 64
        results = run()
    if flags.plot:
        plot(results)
