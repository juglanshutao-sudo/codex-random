"""Draw measured controls for hash order and word identity. Matplotlib required."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read_csv(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def plot(source, output):
    orders = read_csv(source / "order.csv")
    orders = sorted(orders, key=lambda row: float(row["density"]))
    names = sorted(read_csv(source / "names-means.csv"), key=lambda row: float(row["rank_fraction"]))
    fig, (left,right) = plt.subplots(1, 2, figsize=(10,4.3), layout="constrained")
    fig.suptitle("What changes when the word counts stay fixed?", ha="left", x=.015,
                 fontsize=16, weight="bold")
    left.barh([r["order"] for r in orders],[float(r["density"])*100 for r in orders],
              color=["#25837c","#6d82a3","#6d82a3"])
    left.set(title="Same 1,024 distinct words", xlabel="Selected positions (%)", xlim=(0,110))
    for i,row in enumerate(orders):
        left.text(100*float(row["density"])+1,i,row["anchors"],va="center",size=9)
    counts = [float(r["verified"]) for r in names]
    right.bar([r["name"] for r in names],counts,color="#96744a")
    right.set_yscale("log")
    right.set(title="Same 50% common-word mask",ylabel="Verified position pairs (log scale)",
              xlabel="Common word, by increasing 3-gram hash")
    for ax in (left,right):
        ax.spines[["top","right"]].set_visible(False)
    fig.text(.015,-.065,"Order control: k=1, w=7, one shuffle (seed 44843).    Word control: k=3, w=7, 16 paired seeds.    Both: 64-bit rank and join.",fontsize=8)
    with output.open("xb") as f:
        fig.savefig(f,format="png",dpi=140,bbox_inches="tight")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    plot(args.directory,args.output)
