"""Divide Once · 分物之后，离线报价、分割、复核工具。"""
import argparse
import json
import os
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

from allocation import allocate, at_step, require_keys, shift, validate
from scenarios import compare, show_compare, scan, show_scan

SAMPLE = Path(__file__).resolve().parent / "examples" / "nyu.json"
RULES = {"higher": "报价较高", "tie": "同价，初分时优先给当前分低方；再平给第一方",
         "zero": "双方零估值，固定归第一方"}


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"JSON 字段重复 {key!r}")
        obj[key] = value
    return obj


def read(path):
    with Path(path).open(encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=unique_keys)


def save(path, obj):
    target = Path(path)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent,
                                     prefix=".divide-", delete=False) as f:
        temp = Path(f.name)
        try:
            json.dump(obj, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
            try:
                os.link(temp, target)
            except FileExistsError:
                raise ValueError(f"{target} 已存在。请换新文件名，以保留原记录。") from None
        finally:
            temp.unlink(missing_ok=True)


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False)


def replay(deed, original=None):
    if not isinstance(deed, dict) or deed.get("format") != "divide-once/deed-1" or "case" not in deed:
        raise ValueError("文件不是支持的 Divide Once 分割契据")
    if original is not None:
        validate(original)
        if canonical(original) != canonical(deed["case"]):
            raise ValueError("契据中的报价与所给原始报价不同")
    expected = allocate(deed["case"])
    if set(expected) != set(deed):
        raise ValueError("契据的字段集合有变动")
    for key, value in expected.items():
        if canonical(value) != canonical(deed[key]):
            raise ValueError(f"重算不符，检查契据字段 {key}")
    return expected


def show(deed, step=None):
    case = deed["case"]
    left, right = case["parties"]
    n = len(deed["moves"])
    if step is not None and not 0 <= step <= n:
        raise ValueError(f"步骤须为 0 至 {n} 的整数")
    print(f"{case['title']}  ·  {left} / {right}")
    print(f"初分  |  报价按 {left} / {right} 排列")
    for row, item in zip(deed["initial"], case["items"]):
        a, b = item["points"]
        print(f"  {item['name']}  {a} / {b} → {case['parties'][row['owner']]} （{RULES[row['rule']]}）")
    print(f"第 0 步  各自所得 {deed['start'][0]} / {deed['start'][1]}")
    if deed["queue"]:
        donor = deed["donor"]
        order = " → ".join(f"{row['name']}（{row['ratio']}）" for row in deed["queue"])
        print(f"候选顺序  {case['parties'][donor]} → {case['parties'][1-donor]}  |  {order}")
    else:
        print("初分已等分，无需移交。")
    end = n if step is None else step
    for i, move in enumerate(deed["moves"][:end], 1):
        kind = "整件" if move["part"] == "1" else move["part"]
        a, b = move["after"]
        print(f"第 {i} 步  移交 {move['name']} 的{kind}  |  各自所得 {a} / {b}")
    report = deed["final"] if step is None else at_step(deed, step)
    title = "终账" if end == n else f"第 {end} 步账面"
    print(f"\n{title}  |  份额和价值各列均按 {left} / {right} 排列")
    for row in report["items"]:
        f, g = row["shares"]
        a, b = row["values"]
        print(f"  {row['name']}  份额 {f} : {g}  |  {left} 看 {a[0]} : {a[1]}  |  {right} 看 {b[0]} : {b[1]}")
    for name, (v, w) in zip(case["parties"], report["values"]):
        print(f"  {name} 估 {left} 所得 {v}，估 {right} 所得 {w}，合计 {Fraction(v) + Fraction(w)} 点")
    split = [r["name"] for r in report["items"] if r["shares"][0] not in ("0", "1")]
    resource = sum(Fraction(s) for row in report["items"] for s in row["shares"])
    print(f"合计份额 {resource} 件 / 共 {len(case['items'])} 件；拆分项 {', '.join(split) if split else '无'}")


def comparison_record(before, after, external):
    return {"format": "divide-once/comparison-1", "before_case": before["case"],
            "after_case": after["case"], "external": external,
            "result": compare(before, after, external)}


def check_comparison(record):
    require_keys(record, ["format", "before_case", "after_case", "external", "result"], "对照记录")
    if record["format"] != "divide-once/comparison-1":
        raise ValueError("不支持此对照记录版本")
    verified = comparison_record(allocate(record["before_case"]), allocate(record["after_case"]), record["external"])
    if canonical(record) != canonical(verified):
        raise ValueError("对照记录与从两套报价重算的结果不一致")
    return verified


def scan_record(case, request, external):
    require_keys(request, ["party", "source", "dest", "limit", "floor"], "扫描条件")
    result = scan(case, request["party"], request["source"], request["dest"],
                  request["limit"], request["floor"], external)
    return {"format": "divide-once/sensitivity-1", "case": case, "request": request,
            "external": external, "result": result}


def check_scan(record):
    require_keys(record, ["format", "case", "request", "external", "result"], "敏感度记录")
    verified = scan_record(record["case"], record["request"], record["external"])
    if canonical(record) != canonical(verified):
        raise ValueError("敏感度记录与从初始报价逐点重算的结果不一致")
    return verified


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sample = sub.add_parser("sample", help="将可编辑的 NYU 三件物品报价另存为新文件")
    sample.add_argument("out", metavar="报价.json")
    edit = sub.add_parser("shift", help="将一方报给某件物品的点数移至另一件，另存报价")
    edit.add_argument("case", metavar="报价.json")
    edit.add_argument("party", metavar="参与者")
    edit.add_argument("source", metavar="从物品")
    edit.add_argument("dest", metavar="到物品")
    edit.add_argument("count", type=int, metavar="点数")
    edit.add_argument("--out", required=True, metavar="新报价.json")
    solve = sub.add_parser("solve", help="分割并列账，可导出可重放的 JSON 契据")
    solve.add_argument("case", metavar="报价.json")
    solve.add_argument("--out", metavar="新契据.json")
    review = sub.add_parser("replay", help="重算并核对契据，可回看任一步的双方账")
    review.add_argument("deed", metavar="契据.json")
    review.add_argument("--against", metavar="原始报价.json", help="额外核对双方与原始报价")
    review.add_argument("--step", type=int, metavar="步号", help="0 代表初分")
    comparison = sub.add_parser("compare", help="按原、新和可选外部估值核对两份契据")
    comparison.add_argument("before", metavar="原契据.json")
    comparison.add_argument("after", metavar="新契据.json")
    comparison.add_argument("--basis", metavar="外部报价.json")
    comparison.add_argument("--out", metavar="新对照记录.json")
    comparison.add_argument("--item", metavar="物品名", help="展开此物在两份所得中的价值")
    saved = sub.add_parser("report", help="重算已导出的两契据对照或敏感度记录")
    saved.add_argument("record", metavar="记录.json")
    saved.add_argument("--item", metavar="物品名", help="展开单项对照")
    saved.add_argument("--point", type=int, metavar="移点数", help="展开敏感度记录中的一个场景")
    sensitivity = sub.add_parser("scan", help="逐点重分报价，找出达到指定所得底线的所有区间")
    sensitivity.add_argument("case", metavar="初始报价.json")
    sensitivity.add_argument("party", metavar="参与者")
    sensitivity.add_argument("source", metavar="从物品")
    sensitivity.add_argument("dest", metavar="到物品")
    sensitivity.add_argument("--limit", type=int, metavar="点数", help="最大移点数，默认取转出物上的全部报价")
    sensitivity.add_argument("--floor", metavar="分数", help="固定估值下的所得底线，默认取 0 移点时自身所得")
    sensitivity.add_argument("--basis", metavar="外部报价.json", help="固定的评价依据，默认使用初始报价")
    sensitivity.add_argument("--out", metavar="新敏感度记录.json")
    args = parser.parse_args(argv)
    try:
        if args.action == "sample":
            save(args.out, read(SAMPLE))
            print(f"已保存可编辑报价 {args.out}")
        elif args.action == "shift":
            case = read(args.case)
            shift(case, args.party, args.source, args.dest, args.count)
            save(args.out, case)
            print(f"已保存报价 {args.out}，{args.party} 从 {args.source} 移 {args.count} 点至 {args.dest}")
        elif args.action == "solve":
            deed = allocate(read(args.case))
            if args.out:
                save(args.out, deed)
            show(deed)
            if args.out:
                print(f"已导出分割契据 {args.out}")
        elif args.action == "compare":
            before = replay(read(args.before))
            after = replay(read(args.after))
            external = read(args.basis) if args.basis is not None else None
            if args.basis is not None:
                validate(external)
            record = comparison_record(before, after, external)
            show_compare(record["result"], args.item)
            if args.out:
                save(args.out, record)
                print(f"已保存可重算的对照记录 {args.out}")
        elif args.action == "scan":
            external = read(args.basis) if args.basis is not None else None
            if args.basis is not None:
                validate(external)
            request = {key: getattr(args, key) for key in ("party", "source", "dest", "limit", "floor")}
            record = scan_record(read(args.case), request, external)
            show_scan(record["result"])
            if args.out:
                save(args.out, record)
                print(f"已保存可重算的敏感度记录 {args.out}")
        elif args.action == "report":
            record = read(args.record)
            if isinstance(record, dict) and record.get("format") == "divide-once/sensitivity-1":
                if args.item is not None:
                    raise ValueError("敏感度记录请用 --point 展开场景")
                record = check_scan(record)
                show_scan(record["result"], args.point)
            else:
                if args.point is not None:
                    raise ValueError("两契据对照记录请用 --item 展开物品")
                record = check_comparison(record)
                show_compare(record["result"], args.item)
            print("已从记录中的报价重新核对全部份额和价值。")
        else:
            original = read(args.against) if args.against is not None else None
            if args.against is not None:
                validate(original)
            deed = replay(read(args.deed), original)
            show(deed, args.step)
            print("已通过整份契据重算及原始报价对照。" if args.against else "已按内嵌报价重算整份契据。")
    except (OSError, ValueError, RecursionError) as exc:
        print(f"无法完成操作。{exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
