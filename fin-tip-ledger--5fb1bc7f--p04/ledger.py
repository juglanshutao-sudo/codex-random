#!/usr/bin/env python3
"""命令行入口。运行 python ledger.py -h。"""
import argparse
import csv
import json
import math
import os
import shutil
import sys
import tempfile
from itertools import product
from pathlib import Path

from fin_model import Case, compute


ROOT = Path(__file__).resolve().parent


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf8")


def write_rows(path, records):
    with path.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)


def case_bundle(out, c):
    row, series = compute(c)
    write_json(out/"case.json", c.input_record())
    write_json(out/"summary.json", row)
    write_rows(out/"profile.csv", series)
    return f"Robin {row['q_robin_W']:.9g} W，有限体积 {row['q_fvm_W']:.9g} W，收支差 {row['balance_W']:.3g} W"


def scan_case(fixture, length_group, bi, ratio, n):
    d, k = fixture["diameter_m"], fixture["k_W_mK"]
    h = 4*bi*k/d
    m = math.sqrt(4*h/(k*d))
    return Case.parse(dict(fixture, length_m=length_group/m, h_side_W_m2K=h, h_tip_W_m2K=h*ratio, cells=n))


def scan_bundle(out):
    plan = read_json(ROOT/"protocol.json")
    physical, grid = [], []
    violations = []
    fixture = plan["fixture"]
    cutoff = plan["threshold_abs_relative_error"]
    for i, (length_group, bi, ratio) in enumerate(product(plan["mL"],plan["Bi_side"],plan["tip_to_side_h"]), 1):
        condition = dict(condition=f"C{i:02}", mL=length_group, Bi_side=bi, tip_to_side_h=ratio)
        previous = None
        for n in plan["cells"]:
            c = scan_case(fixture, length_group, bi, ratio, n)
            row, _ = compute(c, profile=False)
            err = abs(row["err_fvm"])
            order = math.log2(previous/err) if previous and err else None
            grid.append(dict(**condition, cells=n, q_fvm_W=row["q_fvm_W"], err_fvm=row["err_fvm"],
                             q_side_W=row["q_fvm_side_W"], q_tip_W=row["q_fvm_tip_W"],
                             balance_W=row["balance_W"], balance_abs_fraction=row["balance_abs_fraction"],
                             order_previous=order))
            previous = err
        physical.append(dict(**condition, length_m=c.length_m, h_side_W_m2K=c.h_side_W_m2K,
                             h_tip_W_m2K=c.h_tip_W_m2K, **{k:row[k] for k in
                             ("q_robin_W","q_adiabatic_W","q_corrected_W","err_adiabatic","err_corrected")}))
        for method in ("adiabatic","corrected"):
            if abs(row["err_"+method])>cutoff:
                violations.append(dict(**condition, method=method, signed_error=row["err_"+method]))
    metrics = {}
    for key, data in [("adiabatic",physical),("corrected",physical),("fvm",grid)]:
        name = "err_"+key
        worst = max(data, key=lambda r:abs(r[name]))
        metrics[key] = {"worst":worst, "above_threshold":sum(abs(r[name])>cutoff for r in data),
                        "total":len(data)}
    orders = [r["order_previous"] for r in grid if r["order_previous"] is not None]
    metrics["orders_range"] = [min(orders), max(orders)]
    metrics["max_abs_energy_residual_fraction"] = max(r["balance_abs_fraction"] for r in grid)
    metrics["by_tip_ratio"] = [
        dict(tip_to_side_h=ratio, total=len(group),
             corrected_closer=sum(abs(r["err_corrected"])<abs(r["err_adiabatic"]) for r in group),
             corrected_positive=sum(r["err_corrected"]>0 for r in group),
             adiabatic_exact=sum(abs(r["err_adiabatic"])<1e-12 for r in group),
             corrected_above_threshold=sum(abs(r["err_corrected"])>cutoff for r in group),
             adiabatic_above_threshold=sum(abs(r["err_adiabatic"])>cutoff for r in group))
        for ratio in plan["tip_to_side_h"]
        for group in [[r for r in physical if r["tip_to_side_h"]==ratio]]]
    write_json(out/"protocol.json", plan)
    write_json(out/"results.json", metrics)
    write_rows(out/"models.csv", physical)
    write_rows(out/"grids.csv", grid)
    write_rows(out/"threshold.csv", violations)
    return f"{len(physical)} 个物理条件，{len(grid)} 次网格求解，修正长度法在 {metrics['corrected']['above_threshold']} 个条件的误差超过 {cutoff:.0%}"


def export(target, producer):
    target = Path(target)
    if target.exists() or target.is_symlink():
        raise ValueError(f"输出路径已存在，请选用新目录：{target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".fin-", dir=target.parent))
    try:
        message = producer(tmp)
        os.rename(tmp, target)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    print(message)
    print(target)


def replay(target):
    root = Path(target)
    with tempfile.TemporaryDirectory() as temp:
        expected = Path(temp)
        if (root/"case.json").is_file():
            case_bundle(expected, Case.parse(read_json(root/"case.json")))
        elif (root/"protocol.json").is_file():
            scan_bundle(expected)
        else:
            raise ValueError("目录缺少 case.json 或 protocol.json")
        names = sorted(p.name for p in expected.iterdir())
        failed = [n for n in names if not (root/n).is_file() or (root/n).read_bytes()!=(expected/n).read_bytes()]
        if failed:
            raise ValueError("与重算结果不一致："+"、".join(failed))
    print("重新打开并从输入重算一致："+"、".join(names))


def main(argv=None):
    parser = argparse.ArgumentParser(description="有限翅片尖端热流与网格误差账本")
    subs = parser.add_subparsers(required=True, dest="cmd")
    solve = subs.add_parser("solve",help="计算一个 JSON 算例，导出温度剖面与收支")
    solve.add_argument("case",type=Path)
    solve.add_argument("--out",required=True,type=Path,help="新输出目录")
    sweep = subs.add_parser("sweep",help="执行完整预注册扫描并列出超过 1% 的参数")
    sweep.add_argument("--out",required=True,type=Path,help="新输出目录")
    check = subs.add_parser("replay",help="重新读取一个导出包并逐文件重算核验")
    check.add_argument("directory",type=Path)
    args = parser.parse_args(argv)
    try:
        if args.cmd == "solve":
            c = Case.parse(read_json(args.case))
            export(args.out,lambda out:case_bundle(out,c))
        elif args.cmd == "sweep":
            export(args.out,scan_bundle)
        else:
            replay(args.directory)
    except (OSError, ValueError, ArithmeticError) as error:
        print(f"错误：{error}",file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
