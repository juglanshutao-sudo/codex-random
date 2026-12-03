"""Reopen a pair of files; verify primary head and flow tables using exact fractions."""
import argparse
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
import sys

from hydraulics import validate
from loop_head import read, save


def exact(row, key):
    value = row.get(key)
    if type(value) not in (int, Decimal, float):
        raise ValueError(f"缺少有效数值 {key}")
    d = Decimal(str(value))
    if not d.is_finite() or (d and not -1500 <= d.adjusted() <= 100):
        raise ValueError(f"{key} 数值超出报告范围")
    return Fraction(d)


def keyed(rows, expected, label):
    if not isinstance(rows, list) or not all(isinstance(x, dict) and isinstance(x.get("id"), str) for x in rows):
        raise ValueError(f"{label} 需要含 id 的记录数组")
    by_id = {x["id"]: x for x in rows}
    if len(by_id) != len(rows) or set(by_id) != set(expected):
        raise ValueError(f"{label} 标识重复、缺失或多余")
    return by_id


def topology(nodes, edges):
    graph = {k: [] for k in nodes}
    for k,e in edges.items():
        a,b = e["from"], e["to"]
        graph[a].append((b,k,1))
        graph[b].append((a,k,-1))
    remaining = set(nodes)
    for root in nodes:
        if root not in remaining:
            continue
        seen = {root: []}
        stack = [root]
        branches = set()
        while stack:
            a = stack.pop()
            for b,k,s in reversed(graph[a]):
                if b not in seen:
                    seen[b] = seen[a] + [(k,s)]
                    branches.add(k)
                    stack.append(b)
        remaining.difference_update(seen)
        pipes = {k:e for k,e in edges.items() if e["from"] in seen}
        loops = []
        for k,e in pipes.items():
            if k in branches:
                continue
            lhs,rhs = seen[e["from"]],seen[e["to"]]
            common = 0
            while common < min(len(lhs),len(rhs)) and lhs[common] == rhs[common]:
                common += 1
            loops.append(lhs[common:] + [(k,1)] + [(i,-s) for i,s in reversed(rhs[common:])])
        yield seen.keys(), pipes, loops


def check(model, report):
    validate(model)
    if not isinstance(report, dict) or report.get("format") != "loop-head/1" or not isinstance(report.get("components"),list):
        raise ValueError("需要 loop-head/1 结果档")
    nodes = {n["id"]: n for n in model["nodes"]}
    edges = {e["id"]: e for e in model["edges"]}
    by_group = {}
    for part in report["components"]:
        if not isinstance(part,dict) or not isinstance(part.get("members"),list) or not all(isinstance(x,str) for x in part["members"]):
            raise ValueError("分量成员清单无效")
        key = frozenset(part["members"])
        if key in by_group or len(key) != len(part["members"]):
            raise ValueError("重复分量或分量成员")
        by_group[key] = part
    checks = []

    def record(kind, label, error, tol, unit):
        # Tolerances belong to this checker; the report cannot enlarge them.
        checks.append({"kind": kind, "entity": label, "residual": float(error), "unit": unit,
                       "passed": abs(error) <= tol})

    def require(condition, label):
        if not condition:
            checks.append({"kind":"structure", "entity":label, "passed":False})

    ft = Fraction(1,10**9)
    ht = Fraction(1,10**8)
    all_absolute = True
    group_count = 0
    for members,pipes,loops in topology(nodes,edges):
        group_count += 1
        part = by_group.pop(frozenset(members), None)
        if part is None:
            raise ValueError("报告缺少原模型的连通分量")
        anchors = [v for v in members if "head" in nodes[v]]
        net_demand = sum((exact(nodes[v],"demand") for v in members if v not in anchors), Fraction())
        no_solution = not anchors and bool(net_demand)
        all_absolute &= bool(anchors)
        status = "infeasible" if no_solution else ("solved" if anchors else "relative")
        require(part.get("status") == status, "分量状态 " + ",".join(members))
        if no_solution:
            require("edges" not in part and "nodes" not in part, "无解分量附有候选解")
            checks.append({"kind":"infeasible", "entity":",".join(members),
                           "net_demand_fraction_L_s":str(net_demand), "passed":True})
            continue
        nn = keyed(part.get("nodes"),members,"节点")
        ee = keyed(part.get("edges"),pipes,"管段")
        heads = {v:exact(row,"head_m") for v,row in nn.items()}
        net = dict.fromkeys(members,Fraction(0))
        drops = {}
        for k,e in pipes.items():
            a,b = e["from"],e["to"]
            require(ee[k].get("from")==a and ee[k].get("to")==b, "箭头 "+k)
            q = exact(ee[k],"flow_L_s")
            drops[k] = exact(e,"r")*q*abs(q)
            net[a] -= q
            net[b] += q
            record("pipe", k, heads[a]-heads[b]-drops[k], ht, "m")
        for v in members:
            if v in anchors:
                record("fixed_head", v, heads[v]-exact(nodes[v],"head"), ht, "m")
            else:
                record("mass", v, net[v]-exact(nodes[v],"demand"), ft, "L/s")
        if not anchors:
            ref = part.get("reference")
            if ref not in heads:
                raise ValueError("相对水头分量缺少参考节点")
            record("datum",ref,heads[ref],ht,"m")
        for path in loops:
            label = " ".join(("+" if s>0 else "-")+k for k,s in path)
            record("cycle",label,sum(s*drops[k] for k,s in path),ht,"m")
    require(not by_group, "报告多出未知分量")
    require(report.get("absolute_solution") is all_absolute, "absolute_solution")
    require(report.get("disconnected") is (group_count > 1), "disconnected")
    return {"passed": all(x["passed"] for x in checks), "checks": checks}


def main(argv=None):
    p = argparse.ArgumentParser(description="独立重开原模型与结果，用十进制有理数核验水头/流量")
    p.add_argument("model",type=Path)
    p.add_argument("report",type=Path)
    p.add_argument("--json",type=Path,metavar="FILE",help="导出逐项复算表")
    args = p.parse_args(argv)
    try:
        if args.json and args.json.resolve() in (args.model.resolve(),args.report.resolve()):
            raise ValueError("验算输出需要独立的文件路径")
        results = check(read(args.model),read(args.report))
        if args.json:
            save(args.json,results)
        for row in results["checks"]:
            status = "通过" if row["passed"] else "失败"
            detail = (f"{row['residual']:+.8g} {row['unit']}" if "residual" in row
                      else row.get("net_demand_fraction_L_s",""))
            print(f"{status}  {row['kind']:12} {row['entity']}  {detail}")
        return 0 if results["passed"] else 2
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        print(f"验算输入错误：{exc}",file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
