"""Write the same-moment policy comparison and the ordered-prefix boundary study."""
import argparse
import csv
from pathlib import Path

from experiment import grid
from model import Scenario, cross_scores, solve

ROOT = Path(__file__).resolve().parent
CROSS_COLS = ("p","group","rho","empty","excess","true_family","chosen_family","chosen_bookings",
              "true_best_bookings","executed_loss","true_minimum","regret")
ORDER_COLS = ("order","groups","bookings","accepted_groups","loss","prob_over")
ORDERED = {"large_first":(6,1,1,1,1), "large_last":(1,1,1,1,6)}


def run(dest):
    dest.mkdir(parents=True,exist_ok=True)
    with (dest/"family-cross.csv").open("w",newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CROSS_COLS, lineterminator="\n")
        writer.writeheader()
        for s in grid():
            context = {key:getattr(s,key) for key in CROSS_COLS[:5]}
            for comparison in cross_scores(s):
                writer.writerow({**context, **comparison})
    with (dest/"group-order.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=ORDER_COLS,lineterminator="\n")
        writer.writeheader()
        for name,groups in ORDERED.items():
            s=Scenario(capacity=4,low=0,high=10,p=.6,rho=1,empty=1,excess=3,groups=groups)
            for row in solve(s)["rows"]:
                writer.writerow(dict(order=name,groups="|".join(map(str,groups)),bookings=row["bookings"],
                                     accepted_groups="|".join(map(str,row["sizes"])),
                                     loss=row["loss"],prob_over=row["prob_over"]))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description="重算同矩机制及团序对照")
    parser.add_argument("--out",type=Path,default=ROOT/"data")
    run(parser.parse_args().out)
