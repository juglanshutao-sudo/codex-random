"""Stock-strength transfer for a mass-based perfume formula (Python 3.9+)."""
import argparse
import csv
import io
import json
import os
import re
import sys
import tempfile
from collections import defaultdict
from decimal import Decimal, localcontext
from fractions import Fraction as Q
from pathlib import Path

ROOT = Path(__file__).resolve().parent
UNKNOWN = "未注明"
ZERO = Q(0)


def number(value, field):
    value = str(value).strip()
    if not re.fullmatch(r"[+]?(?:\d{1,30}(?:\.\d{0,30})?|\.\d{1,30})", value):
        raise ValueError(f"{field} 需要十进制非负数（整数、小数各至多 30 位），收到 {value!r}")
    return Q(value)


def positive(value, field):
    n = number(value, field)
    if n <= 0:
        raise ValueError(f"{field} 必须大于零")
    return n


def percentage(value, field, allow_zero=False):
    n = number(value, field)
    if n > 100 or (n == 0 and not allow_zero):
        raise ValueError(f"{field} 需要 {'[0,100]' if allow_zero else '(0,100]'} 质量百分数")
    return n


def fmt(value):
    if not isinstance(value, Q):
        return str(value)
    with localcontext() as ctx:
        ctx.prec = 16
        d = Decimal(value.numerator) / Decimal(value.denominator)
        return format(d.normalize(), "f")


def exact_number(value):
    """Decimal for terminating fractions, numerator/denominator for recurring values."""
    if not isinstance(value, Q):
        return str(value)
    rest = value.denominator
    twos = fives = 0
    while rest % 2 == 0:
        rest //= 2
        twos += 1
    while rest % 5 == 0:
        rest //= 5
        fives += 1
    if rest != 1:
        return str(value)
    places = max(twos,fives)
    if not places:
        return str(value.numerator)
    scaled = abs(value.numerator)*2**(places-twos)*5**(places-fives)
    digits = str(scaled).zfill(places+1)
    return ("-" if value < 0 else "") + digits[:-places] + "." + digits[-places:]


def read_table(path, required, optional=()):
    with path.open(encoding="utf-8-sig", newline="") as f:
        lines = iter(f)
        first = next((line for line in lines if line.strip() and not line.startswith("#")), "")
        reader = csv.reader(io.StringIO(first + "".join(lines)), strict=True)
        header = [x.strip() for x in next(reader, [])]
        if len(set(header)) != len(header) or set(required) - set(header) or set(header) - set(required + optional):
            raise ValueError(f"{path.name} 表头应有 {', '.join(required)}；可选 {', '.join(optional) or '无'}")
        for i, row in enumerate(reader, 1):
            if not row or row == [""]:
                continue
            if len(row) != len(header):
                raise ValueError(f"{path.name} 数据行 {i} 列数错误")
            fields = dict(zip(header, (x.strip() for x in row)))
            if not fields["Material"]:
                raise ValueError(f"{path.name} 数据行 {i} 缺少 Material")
            yield fields


def read_formula(path):
    net = defaultdict(Q)
    carriers = defaultdict(Q)
    bottles = defaultdict(set)
    rows = []
    for row in read_table(path, ["Material", "Weight (g)", "Dilution (%)"], ["Carrier"]):
        name = row["Material"]
        weight = positive(row["Weight (g)"], f"{name} Weight (g)")
        pct = percentage(row["Dilution (%)"], f"{name} Dilution (%)", True)
        active = weight * pct / 100
        carrier = row.get("Carrier") or (name if pct == 0 else UNKNOWN)
        if active:
            net[name] += active
            bottles[name].add((pct, carrier if pct < 100 else ""))
        if weight > active:
            carriers[carrier] += weight - active
        rows.append(dict(material=name, weighed_g=weight, pct=pct, net_g=active,
                         carrier=carrier if weight > active else "", carrier_g=weight-active))
    if not net:
        raise ValueError("原配方须含至少一行净香料")
    return dict(rows=rows, net=dict(net), carriers=dict(carriers), bottles=bottles)


def stock_template(formula):
    out = io.StringIO(newline="")
    writer = csv.writer(out)
    writer.writerow(["Material", "Stock (%)", "Carrier"])
    for name, choices in formula["bottles"].items():
        pct, carrier = next(iter(choices)) if len(choices) == 1 else ("", "")
        writer.writerow([name, exact_number(pct), "" if carrier == UNKNOWN else carrier])
    return out.getvalue()


def read_stocks(path, formula):
    stocks = {}
    for r in read_table(path, ["Material", "Stock (%)"], ["Carrier"]):
        name = r["Material"]
        if name in stocks:
            raise ValueError(f"库存表重复 {name}；每种净香料选择一瓶")
        stocks[name] = (percentage(r["Stock (%)"], f"{name} Stock (%)"), r.get("Carrier") or UNKNOWN)
    missing = set(formula["net"]) - stocks.keys()
    extra = stocks.keys() - set(formula["net"])
    if missing or extra:
        raise ValueError(f"库存名称无法匹配。缺少 {', '.join(sorted(missing)) or '无'}，多出 {', '.join(sorted(extra)) or '无'}")
    return stocks


def plan(formula, stocks, batch, strength, step, top_label):
    if not top_label.strip():
        raise ValueError("为补加载体指定名称或填写“未注明”")
    old_net = sum(formula["net"].values())
    old_g = old_net + sum(formula["carriers"].values())
    target_net = batch * strength / 100
    items = []
    carriers = defaultdict(Q)
    for name, original in formula["net"].items():
        share = original / old_net
        net = target_net * share
        pct, carrier = stocks[name]
        bottle = net * 100 / pct
        amount = bottle - net
        if amount:
            carriers[carrier] += amount
        items.append(dict(material=name, share_pct=share*100, stock_pct=pct, net_g=net,
                          stock_g=bottle, carrier=carrier if amount else "", carried_g=amount))
    required = sum(r["stock_g"] for r in items)
    balance = batch - required
    result = dict(status="ready", original_rows=formula["rows"], original_total_g=old_g,
                  original_net_g=old_net, original_carriers_g=formula["carriers"],
                  target_g=batch, strength_pct=strength, target_net_g=target_net, step_g=step,
                  min_batch_for_this_net_g=required, max_strength_pct=target_net*100/required,
                  carrier_budget_g=batch-target_net, carried_g=dict(carriers),
                  balance_g=balance, top_label=top_label, items=items, reasons=[])
    if balance < 0:
        result.update(status="infeasible", reasons=["库存瓶带入的载体超出目标载体余量。"])
        return result
    reasons = result["reasons"]
    if (batch / step).denominator != 1:
        reasons.append("目标批重不在天平分度上。")
    # At exactly half a tick there are two equally near choices. Preserve positive
    # doses, then turn down only as many eligible ties as the batch capacity needs.
    ticks = [row["stock_g"] / step for row in items]
    counts = [int(q + Q(1,2)) for q in ticks]
    excess = max(0, sum(counts) - int(batch / step))
    adjusted = []
    for i,q in enumerate(ticks):
        if not excess:
            break
        if counts[i] > 1 and q.denominator == 2:
            counts[i] -= 1
            adjusted.append(items[i]["material"])
            excess -= 1
    result["ties_rounded_down"] = adjusted
    cumulative = ZERO
    net_sum = ZERO
    rounded_carriers = defaultdict(Q)
    for row, count in zip(items, counts):
        weight = count * step
        if weight == 0:
            reasons.append(f"{row['material']} 最近分度为零，会漏掉此原料。")
        cumulative += weight
        actual = weight * row["stock_pct"] / 100
        net_sum += actual
        if weight > actual:
            rounded_carriers[row["carrier"]] += weight - actual
        row.update(scale_stock_g=weight, scale_net_g=actual, net_error_mg=(actual-row["net_g"])*1000,
                   cumulative_g=cumulative)
    top = batch - cumulative
    if top < 0:
        reasons.append("逐瓶就近取整后总量超重，无法补足。")
    if reasons:
        result["status"] = "resolution_blocked"
        for row in items:
            for key in ["scale_stock_g", "scale_net_g", "net_error_mg", "cumulative_g"]:
                del row[key]
        return result
    if top:
        rounded_carriers[top_label] += top
    result.update(scale_top_g=top, scale_net_g=net_sum, scale_strength_pct=net_sum*100/batch,
                  scale_carriers_g=dict(rounded_carriers))
    for row in items:
        row["scale_share_pct"] = row["scale_net_g"]*100/net_sum
    if any(r["net_error_mg"] for r in items):
        result["status"] = "approximate"
    return result


TITLES = dict(ready="可称量 · 精确匹配", approximate="可称量 · 分度近似",
              infeasible="不可行 · 载体超量", resolution_blocked="无法按当前分度出单")


def ledger(data):
    return "，".join(f"{label} {fmt(q)} g" for label, q in data.items()) or "0 g"


def report(p):
    lines = ["调香母液换算称量单", TITLES[p["status"]],
             f"原称量 {fmt(p['original_total_g'])} g　原净香料 {fmt(p['original_net_g'])} g　原载体 {ledger(p['original_carriers_g'])}",
             f"批重 {fmt(p['target_g'])} g　净香料 {fmt(p['target_net_g'])} g（{fmt(p['strength_pct'])}% w/w）　天平分度 {fmt(p['step_g'])} g",
             f"库存组合的最高净香料占比 {fmt(p['max_strength_pct'])}%　保留目标净量至少需 {fmt(p['min_batch_for_this_net_g'])} g",
             f"目标载体余量 {fmt(p['carrier_budget_g'])} g　理论内带 {ledger(p['carried_g'])}",
             f"理论载体结余 {fmt(p['balance_g'])} g", "",
             "理论换算（g）", "原料 | 净香料占比 % | 瓶浓度 % | 净量 | 瓶重 | 内带载体"]
    for r in p["items"]:
        lines.append(" | ".join([r["material"], fmt(r["share_pct"]), fmt(r["stock_pct"]), fmt(r["net_g"]),
                                 fmt(r["stock_g"]), fmt(r["carried_g"])+" "+r["carrier"]]))
    if p["reasons"]:
        lines += [""] + p["reasons"]
        if p["status"] == "infeasible":
            lines.append(f"超出 {fmt(-p['balance_g'])} g。请调低强度或重新选择较浓库存瓶。")
        else:
            lines.append("可改用更细分度，或调整批重后重算。")
    else:
        lines += ["", "称量次序（每次去皮称本次，或连续加至累计值）", "原料 | 本次 g | 累计 g | 净量偏差 mg | 取整后净香料占比 %"]
        for r in p["items"]:
            lines.append(" | ".join([r["material"], fmt(r["scale_stock_g"]), fmt(r["cumulative_g"]),
                                     fmt(r["net_error_mg"]), fmt(r["scale_share_pct"])]))
        lines += [f"补加 {p['top_label']} | {fmt(p['scale_top_g'])} | {fmt(p['target_g'])}",
                  f"取整后净香料 {fmt(p['scale_net_g'])} g（{fmt(p['scale_strength_pct'])}%）　载体合计 {ledger(p['scale_carriers_g'])}"]
    return "\n".join(lines) + "\n"


def weigh_csv(p):
    out = io.StringIO(newline="")
    w = csv.writer(out)
    w.writerow(["Status","Operation","Material","Stock (%)","Net share (%)","Target net (g)","Ideal bottle (g)",
                "Carried (g)","Carrier","Weigh (g)","Cumulative (g)","Net error (mg)","Rounded net share (%)"])
    for r in p["items"]:
        keys = ["material","stock_pct","share_pct","net_g","stock_g","carried_g","carrier","scale_stock_g",
                "cumulative_g","net_error_mg","scale_share_pct"]
        w.writerow([p["status"], "diagnostic" if p["reasons"] else "stock"]+[fmt(r.get(k,"")) for k in keys])
    if not p["reasons"]:
        w.writerow([p["status"],"top_up",p["top_label"],0,"",0,fmt(p["balance_g"]),0,"",fmt(p["scale_top_g"]),fmt(p["target_g"]),"",""])
    else:
        w.writerow([p["status"],"diagnosis"," ".join(p["reasons"]), "", "", "", "", "", "", "", "", "", ""])
    for key in ["target_g","strength_pct","step_g","max_strength_pct","min_batch_for_this_net_g","balance_g"]:
        w.writerow([p["status"],key,fmt(p[key])] + [""]*10)
    return out.getvalue()


def output(content, path):
    if path is None:
        sys.stdout.write(content)
        return
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=path.parent,
                                         prefix=".stock-sheet-", delete=False) as f:
            name = f.name
            f.write(content)
        os.replace(name, path)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)


def main(argv=None):
    ap = argparse.ArgumentParser(description="调香母液换算称量单。无参数查看公开配方换瓶示例。")
    ap.add_argument("formula", nargs="?", type=Path, help="原配方 CSV")
    ap.add_argument("--stock", type=Path, help="所选库存瓶 CSV")
    ap.add_argument("--template", action="store_true", help="从原配方生成可编辑库存表")
    ap.add_argument("--batch", default="10", help="目标总质量 g，默认 10")
    ap.add_argument("--strength", help="目标净香料质量百分比，默认保持原配方")
    ap.add_argument("--step", default="0.001", help="天平分度 g，默认 0.001")
    ap.add_argument("--carrier", default=UNKNOWN, help="补加载体名称，默认未注明")
    ap.add_argument("--format", choices=["text","csv","json"], default="text")
    ap.add_argument("--out", type=Path, help="输出文件，默认输出到终端")
    args = ap.parse_args(argv)
    try:
        source = args.formula or ROOT / "examples/perfumate.csv"
        stock = args.stock or ROOT / "examples/stock.csv"
        if args.out and args.out.resolve() in {source.resolve(), stock.resolve()}:
            raise ValueError("输出路径与输入文件重合")
        formula = read_formula(source)
        if args.template:
            output(stock_template(formula), args.out)
            return 0
        if args.formula and not args.stock:
            raise ValueError("导入自己的配方需用 --stock 选择库存表；先用 --template 生成")
        old_net = sum(formula["net"].values())
        original = old_net + sum(formula["carriers"].values())
        pct = old_net*100/original if args.strength is None else percentage(args.strength, "--strength")
        result = plan(formula, read_stocks(stock, formula), positive(args.batch, "--batch"), pct,
                      positive(args.step, "--step"), args.carrier)
        if args.format == "text":
            content = report(result)
        elif args.format == "csv":
            content = weigh_csv(result)
        else:
            content = json.dumps(result, default=exact_number, ensure_ascii=False, indent=2)+"\n"
        output(content, args.out)
        return 3 if result["reasons"] else 0
    except (ValueError, OSError, csv.Error) as exc:
        print(f"输入或文件错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
