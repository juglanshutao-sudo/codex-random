"""Post-review equal-mean case. Run in the project directory."""
import argparse
import csv
from decimal import Decimal as D
from fractions import Fraction as F
from itertools import zip_longest
import json
from pathlib import Path
import subprocess
import sys

INPUT = "examples/rank-reversal.json"


def exported(n):
    args = [sys.executable, "-B", "lineage.py", "compare", INPUT,
            "--founders", str(n), "--generations", "20", "--format", "json"]
    return json.loads(subprocess.check_output(args, text=True))["laws"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plot", action="store_true", help="redraw the optional PNG")
    args = parser.parse_args()
    a, x = F(0), F(0)
    exact = [(a,x)]
    for _ in range(4):
        a = (2 + 3*a*a)/5
        x = (3 + 5*x + x**3 + x**4)/10
        exact.append((a,x))
    assert all(a>x for a,x in exact[1:4]) and exact[4][1]>exact[4][0]
    # Positive then negative signs bracket the unique interior fixed point.
    lo, hi = F("0.74295920"), F("0.74295921")
    def residual(s):
        return (3+5*s+s**3+s**4)/10 - s
    assert residual(lo)>0>residual(hi) and lo>F(2,3)
    # Coefficient identity makes the induction valid at every later generation.
    laws = json.loads(Path(INPUT).read_text(), parse_float=F)["laws"]
    A, X = [law["probabilities"] for law in laws]
    coeff = [10*(y-z) for y,z in zip_longest(X,A,fillvalue=0)]
    factored = [0]*5
    for j,u in enumerate([1,-2,1]):
        for k,v in enumerate([-1,3,1]):
            factored[j+k] += u*v
    assert coeff == factored and exact[4][0]**2 + 3*exact[4][0]-1>0
    points = []
    for n in (1,2,5):
        public = exported(n)
        assert public["A"]["mean"] == public["X"]["mean"] == "6/5"
        assert lo**n < F(public["X"]["eventual"]) < hi**n
        assert abs(F(public["A"]["eventual"]) - F(2,3)**n) < F(1,10**17)
        for t,(ra,rx) in enumerate(zip(public["A"]["rows"],public["X"]["rows"])):
            ac, xc = D(ra["by"]), D(rx["by"])
            if t<=4:
                for estimate,oracle in zip((ac,xc),exact[t]):
                    assert abs(F(estimate)-oracle**n) < F(1,10**17)
            assert (xc>ac) == (t>=4) and (ac>xc) == (1<=t<=3)
            points.append([n,t,ra["by"],rx["by"],str(100*(xc-ac))])
    with Path("demo/reversal.csv").open("w",newline="") as target:
        out = csv.writer(target,lineterminator="\n")
        out.writerow(["founders","t","A_cumulative","X_cumulative","X_minus_A_pp"])
        out.writerows(points)
    print("Equal means verified: 6/5. Both laws have positive extinction risk.")
    print("Generation 0 tie; generations 1..3 A > X; generation 4 X > A.")
    print("Public results match exact rational recurrence at t=0..4 for founders 1, 2, 5.")
    print("Factored PGF difference: 10*(G_X-G_A)=(1-s)^2*(s^2+3s-1).")
    print(f"Root bracket signs: G_X(lo)-lo={residual(lo)}, G_X(hi)-hi={residual(hi)}.")
    print("0.74295920 < q_X < 0.74295921; q_A=2/3.")
    if args.plot:
        plot(points)


def plot(points):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8,4.6))
    ink, muted = "#18292b", "#52686b"
    fig.subplots_adjust(left=.13,right=.96,bottom=.18,top=.78)
    ax.set_facecolor("#faf8f3")
    fig.patch.set_facecolor("#faf8f3")
    series = [float(row[4]) for row in points if row[0] == 1]
    ax.axhline(0,color=muted,linewidth=1)
    ax.plot(range(len(series)),series,color="#5b4c80",lw=2.6)
    ax.scatter([3,4],series[3:5],color="#5b4c80",zorder=3)
    ax.annotate("First positive gap",xy=(4,series[4]),xytext=(6,-4),
                arrowprops=dict(arrowstyle="->",color=muted),color=ink)
    ax.set_xlim(0,20)
    ax.set_ylim(-11,9)
    ax.set_xticks([0,2,4,6,8,10,12,14,16,18,20])
    ax.set_xlabel("Generation",color=muted,labelpad=8)
    ax.set_ylabel("X minus A (percentage points)",color=muted,labelpad=9)
    ax.tick_params(length=0,pad=6,labelcolor=muted)
    ax.grid(axis="y",color="#deded6",zorder=0)
    ax.spines[["right","top","left"]].set_visible(False)
    ax.spines["bottom"].set_color("#adbab4")
    fig.text(.13,.92,"The extinction ranking reverses in generation 4",size=17,weight="bold",color=ink)
    fig.text(.13,.84,"Cumulative extinction risk, one founder, two offspring laws with mean 1.2",size=10,color=muted)
    fig.savefig("demo/reversal.png",dpi=135)
    plt.close(fig)


if __name__ == "__main__":
    main()
