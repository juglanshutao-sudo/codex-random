"""在相同资产和参与者之间比较实际份额，并用指定的报价评估所得。"""
from copy import deepcopy
from fractions import Fraction

from allocation import allocate, check_name, ledger, shift, validate


def compatible(reference, candidate):
    parties = reference["parties"]
    if set(parties) != set(candidate["parties"]):
        raise ValueError("参与者姓名不匹配，无法对照两份分配")
    expected = {x["name"] for x in reference["items"]}
    actual = {x["name"] for x in candidate["items"]}
    if expected != actual:
        raise ValueError(f"物品名称不匹配。缺少 {sorted(expected-actual)}；另有 {sorted(actual-expected)}")


def aligned_points(reference, basis):
    compatible(reference, basis)
    lookup = {item["name"]: item["points"] for item in basis["items"]}
    indices = [basis["parties"].index(party) for party in reference["parties"]]
    return [{"name": item["name"], "points": [lookup[item["name"]][j] for j in indices]}
            for item in reference["items"]]


def aligned_shares(reference, deed):
    case = deed["case"]
    compatible(reference, case)
    column = case["parties"].index(reference["parties"][0])
    shares = {row["name"]: Fraction(row["shares"][column]) for row in deed["final"]["items"]}
    return [shares[item["name"]] for item in reference["items"]]


def difference(before, after):
    return [[str(Fraction(new)-Fraction(old)) for old, new in zip(a, b)]
            for a, b in zip(before, after)]


def vector_shares(first):
    return [str(first), str(1-first)]


def compare(before, after, external=None):
    reference = before["case"]
    first = aligned_shares(reference, before)
    second = aligned_shares(reference, after)
    bases = [("before", reference), ("after", after["case"])]
    if external is not None:
        validate(external)
        bases.append(("external", external))
    assessments = []
    for key, basis in bases:
        items = aligned_points(reference, basis)
        old = ledger(items, first)
        new = ledger(items, second)
        assessments.append({
            "basis": key, "title": basis["title"], "points": items,
            "before": old["values"], "after": new["values"],
            "delta": difference(old["values"], new["values"]),
            "contributions": [
                {"name": a["name"], "before": a["values"], "after": b["values"]}
                for a, b in zip(old["items"], new["items"])
            ]
        })
    return {
        "parties": reference["parties"],
        "shares": [{"name": item["name"], "before": vector_shares(a), "after": vector_shares(b)}
                   for item, a, b in zip(reference["items"], first, second)],
        "assessments": assessments
    }


def show_compare(result, item=None):
    parties = result["parties"]
    if item is not None and item not in {row["name"] for row in result["shares"]}:
        raise ValueError(f"找不到物品 {item}")
    print(f"实物份额（每对数依次为 {parties[0]}、{parties[1]}）")
    for row in result["shares"]:
        if item is None or item == row["name"]:
            print(f"  {row['name']}  原分配 {' : '.join(row['before'])} → 新分配 {' : '.join(row['after'])}")
    labels = {"before": "原申报", "after": "新申报", "external": "外部估值"}
    print("\n同一套点数看两种分配（各列均为点数）")
    for account in result["assessments"]:
        print(f"{labels[account['basis']]} · {account['title']}  |  原分配 → 新分配（变化）")
        for i, viewer in enumerate(parties):
            for j, holder in enumerate(parties):
                a, b, d = (account[k][i][j] for k in ("before", "after", "delta"))
                print(f"  {viewer} 估 {holder} 的整份所得  {a} → {b}（{d}）")
        if item is not None:
            idx = next(i for i, row in enumerate(account["points"]) if row["name"] == item)
            row = account["contributions"][idx]
            for i, viewer in enumerate(parties):
                points = account["points"][idx]["points"][i]
                old = " : ".join(row["before"][i])
                new = " : ".join(row["after"][i])
                print(f"  其中 {item}，{viewer} 整件估 {points}，折成两方所得 {old} → {new}")


def scan(case, party, source, dest, limit=None, floor=None, external=None):
    """沿一条报价转移方向逐点穷举。估值表全程固定，调用者的报价不作改动。"""
    validate(case)
    for value in (party, source, dest):
        check_name(value, "扫描对象名称")
    basis = case if external is None else external
    validate(basis)
    points = aligned_points(case, basis)
    items = {item["name"]: item["points"] for item in case["items"]}
    if party not in case["parties"]:
        raise ValueError(f"找不到参与者 {party}")
    if source not in items or dest not in items or source == dest:
        raise ValueError("敏感度分析须指定两个已列出且不同的物品")
    idx = case["parties"].index(party)
    available = items[source][idx]
    if limit is None:
        limit = available
    if type(limit) is not int or not 0 <= limit <= available:
        raise ValueError(f"扫描上限须为 0 至 {available} 的整数")
    if floor is not None:
        if not isinstance(floor, str):
            raise ValueError("底线应为点数、十进制数或分数")
        try:
            floor = Fraction(floor)
        except (ValueError, ZeroDivisionError):
            raise ValueError("请输入 0 至 100 的有效底线，如 65 或 131/2") from None
        if not 0 <= floor <= 100:
            raise ValueError("底线须在 0 至 100 之间")
    revised = deepcopy(case)
    rows = []
    intervals = []
    first_change = None
    low = high = None
    for k in range(limit + 1):
        if k:
            shift(revised, party, source, dest, 1)
        deed = allocate(revised)
        shares = aligned_shares(case, deed)
        matrix = ledger(points, shares)["values"]
        own = Fraction(matrix[idx][idx])
        if floor is None:
            floor = own
        if low is None or own < low[0]:
            low = (own, k)
        if high is None or own > high[0]:
            high = (own, k)
        owners = tuple(0 if x == 1 else 1 if x == 0 else 2 for x in shares)
        if k == 0:
            initial = owners
        elif first_change is None and owners != initial:
            first_change = k
        ok = own >= floor
        if ok and intervals and intervals[-1][1] == k - 1:
            intervals[-1][1] = k
        elif ok:
            intervals.append([k, k])
        rows.append({
            "shift": k, "shares": [vector_shares(x) for x in shares], "matrix": matrix,
            "declared_own": deed["final"]["values"][idx][idx], "meets_floor": ok,
        })
    return {
        "items": list(items), "parties": case["parties"], "party": party,
        "source": source, "destination": dest, "floor": str(floor),
        "valuation": "external" if external is not None else "original",
        "first_ownership_change": first_change, "qualifying_ranges": intervals,
        "min": {"score": str(low[0]), "first_shift": low[1]},
        "max": {"score": str(high[0]), "first_shift": high[1]}, "rows": rows
    }


def show_scan(result, point=None):
    rows = result["rows"]
    if point is not None and not 0 <= point < len(rows):
        raise ValueError(f"查看点数须为 0 至 {len(rows)-1} 的整数")
    party, parties = result["party"], result["parties"]
    idx = parties.index(party)
    basis = "原报价" if result["valuation"] == "original" else "外部估值"
    print(f"{party} 从 {result['source']} 向 {result['destination']} 移 0 至 {len(rows)-1} 点")
    print(f"固定评价依据为{basis}，{party} 的所得底线为 {result['floor']} 点（含）。")
    text = "、".join(str(a) if a == b else f"{a}–{b}" for a, b in result["qualifying_ranges"])
    print(f"达到底线的移点范围  {text or '无'}")
    low, high = result["min"], result["max"]
    print(f"最低 {low['score']}（首见移 {low['first_shift']} 点），最高 {high['score']}（首见移 {high['first_shift']} 点）")
    change = result["first_ownership_change"]
    print(f"首个改变整件归属或拆分状态的移点数  {change if change is not None else '范围内无'}")
    print(f"\n移点  |  {basis}下自身所得  |  当次申报下自身所得  |  拆分物  |  达到底线")
    selected = rows if point is None else [rows[point]]
    for row in selected:
        split = [name for name, (a, _) in zip(result["items"], row["shares"]) if a not in ("0", "1")]
        print(f"{row['shift']:>4}  |  {row['matrix'][idx][idx]}  |  {row['declared_own']}  |  "
              f"{', '.join(split) or '无'}  |  {'是' if row['meets_floor'] else '否'}")
    if point is not None:
        row = rows[point]
        print(f"移 {point} 点的实物份额与固定估值矩阵（列序 {parties[0]}、{parties[1]}）")
        for name, pair in zip(result["items"], row["shares"]):
            print(f"  {name} 的份额  {' : '.join(pair)}")
        for name, pair in zip(parties, row["matrix"]):
            print(f"  {name} 估两方所得  {' : '.join(pair)} 点")
