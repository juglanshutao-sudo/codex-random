"""Post-review teaching extension: generate equal-budget run sheets and refit from CSV."""
import argparse
import csv
from itertools import product
import json
from pathlib import Path
from attribution import attribution


def generate(directory):
    directory.mkdir(parents=True,exist_ok=True)
    full = slice(None)
    first = slice(4)
    plans = {
        "repeat_twice": [("",full),("",full)],
        "repeat_A": [("A",full),("A",full)],
        "separate": [("A",full),("B",full)],
        "mixed_prefix": [("A",first),("B",first)],
        "mixed_parity": [("A",slice(0,8,2)),("B",slice(1,8,2))],
    }
    combinations = list(product((-1,1),repeat=3))
    summary = []
    for name,plan in plans.items():
        path = directory/(name+".csv")
        with path.open("w",encoding="utf8",newline="") as stream:
            writer = csv.writer(stream,lineterminator="\n")
            writer.writerow(["block","A","B","C","D","E","y"])
            for stage,(flip,subset) in enumerate([("",full),*plan]):
                for a,b,c in combinations[subset]:
                    levels = [a,b,c,a*b,a*c]
                    for i,f in enumerate("ABCDE"):
                        if f in flip:
                            levels[i] *= -1
                    av,bv,cv,dv,ev = levels
                    # Synthetic raw responses; no true coefficients are passed to attribution.
                    y = 5 + 2*bv*dv - 0.5*cv*ev
                    writer.writerow([f"{stage}-"+(flip or "original"),*levels,y])
        report = attribution(path,["A","BD","CE"])
        (directory/(name+".json")).write_text(json.dumps(report,indent=2)+"\n")
        for stage in report["stages"]:
            summary.append({"plan":name,"block":stage["block"],"runs":stage["total_runs"],
                            "rank":stage["rank"],**stage["cumulative_ols"]})
    with (directory/"budget.csv").open("w",encoding="utf8",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=summary[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary)
    print(f"wrote five 16/24-run sheets, stage reports and budget.csv to {directory}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("results/followup"))
    generate(parser.parse_args().out)
