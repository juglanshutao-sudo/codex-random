"""Paired counts for the SAME baseline assignments in two nested graphs."""
import argparse
import csv
from pathlib import Path

from cases import nested
from experiment import FRACTIONS
from matching import Graph

FIELDS = ("left","right","family","seed","level_before","level_after","baseline_n",
          "reroutable_before","reroutable_after","continuing_n","continuing_cost_before",
          "continuing_cost_after","new_n","new_cost_after","cost_before","cost_after")


def example(trained):
    diagonal = [(i,i) for i in range(4)]
    extras = [(0,1),(1,0),(1,2),(2,3)] + ([(3,1)] if trained else [])
    return Graph(["阿岚","林越","夏禾","杨帆"],["接收","分拣","检验","包装"],
                 diagonal + extras, diagonal)


def costs(graph):
    return {edge:graph.delete(edge)["cost"] for edge in sorted(graph.baseline)}


def pair(before, after):
    if before.keys() != after.keys():
        raise ValueError("配对需要同一组基准指派。")
    old = {e for e, value in before.items() if value is not None}
    current = {e for e, value in after.items() if value is not None}
    if not old <= current or any(after[e] > before[e] for e in old):
        raise ValueError("固定基准的嵌套增边不可破坏已有替岗方案。")
    new = current - old
    def total(values, members):
        return sum(values[e] for e in members) if members else None
    return dict(baseline_n=len(before), reroutable_before=len(old),reroutable_after=len(current),
                continuing_n=len(old),continuing_cost_before=total(before,old),
                continuing_cost_after=total(after,old),new_n=len(new),new_cost_after=total(after,new),
                cost_before=total(before,old),cost_after=total(after,current))


def rows():
    for n,m in ((12,12),(12,10)):
        for family in ("random","chain","block"):
            for seed in range(8):
                previous = {}
                for level in FRACTIONS:
                    count = round(level * (n*m-min(n,m)))
                    values = costs(nested(n,m,family,seed,count))
                    if previous:
                        yield dict(left=n,right=m,family=family,seed=seed,level_before=old_level,
                                   level_after=level,**pair(previous,values))
                    previous,old_level = values,level


def write(path):
    with path.open("w",newline="",encoding="utf-8") as out:
        writer = csv.DictWriter(out,fieldnames=FIELDS,lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="同一批原岗的两期资格撤销对照。")
    parser.add_argument("--out",type=Path,default=Path("cohorts.csv"))
    args = parser.parse_args()
    write(args.out)
    print(pair(costs(example(False)),costs(example(True))))
