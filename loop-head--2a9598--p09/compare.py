"""Compare two verified absolute solutions on the same directed topology."""
import argparse
from pathlib import Path
import sys

from check_result import check, exact
from loop_head import read


def comparison(before, first, after, second):
    for model,report in ((before,first),(after,second)):
        verification = check(model,report)
        if not verification["passed"] or not report["absolute_solution"]:
            raise ValueError("比较需要两份通过重开核验的绝对解")
    def pipes(model):
        return {e["id"]:(e["from"],e["to"]) for e in model["edges"]}
    if pipes(before) != pipes(after) or {n["id"] for n in before["nodes"]} != {n["id"] for n in after["nodes"]}:
        raise ValueError("请使用相同节点、管段及正向端点")
    def table(report,collection,field):
        return {row["id"]: exact(row,field) for c in report["components"] for row in c[collection]}
    for group,field,unit in [("edges","flow_L_s","L/s"),("nodes","head_m","m")]:
        baseline = table(first,group,field)
        changed = table(second,group,field)
        for k,v in baseline.items():
            yield k,field,float(v),float(changed[k]),float(changed[k]-v),unit


def main(argv=None):
    p = argparse.ArgumentParser(description="在两份已验算的同拓扑绝对解之间比较带符号流量与水头")
    for key in ("before_model","before_result","after_model","after_result"):
        p.add_argument(key,type=Path)
    args=p.parse_args(argv)
    try:
        rows = list(comparison(*(read(path) for path in vars(args).values())))
        print("编号        变量             原值           改后           差值")
        for k,field,a,b,delta,unit in rows:
            print(f"{k:<10} {field:<12} {a:>10.8g} {b:>14.8g} {delta:>+14.8g} {unit}")
        return 0
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        print(f"比较错误：{exc}",file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
