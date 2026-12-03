"""双人 Adjusted Winner 的精确计算。JSON 结果中的一切份额均为最简分数字符串。"""
from fractions import Fraction


def require_keys(obj, keys, label):
    if type(obj) is not dict or set(obj) != set(keys):
        raise ValueError(f"{label} 必须含且只含 {', '.join(keys)}")


def check_name(value, label):
    if type(value) is not str or not value or value.strip() != value or not value.isprintable():
        raise ValueError(f"{label} 应为非空可打印文字，首尾不得有空格")


def validate(case):
    require_keys(case, ["title", "parties", "items"], "报价")
    check_name(case["title"], "标题")
    parties, items = case["parties"], case["items"]
    if type(parties) is not list or len(parties) != 2:
        raise ValueError("请填写两位参与者")
    for party in parties:
        check_name(party, "参与者姓名")
    if parties[0] == parties[1]:
        raise ValueError("两位参与者应使用不同的名字")
    if type(items) is not list or not items:
        raise ValueError("至少需一件物品")
    names = set()
    totals = [0, 0]
    for i, item in enumerate(items, 1):
        require_keys(item, ["name", "points"], f"第 {i} 件物品")
        name, points = item["name"], item["points"]
        check_name(name, f"第 {i} 件物品的名称")
        if name in names:
            raise ValueError(f"物品重名 {name}")
        names.add(name)
        if (type(points) is not list or len(points) != 2 or
                any(type(p) is not int or not 0 <= p <= 100 for p in points)):
            raise ValueError(f"{name} 需双方各一个 0 至 100 的整数报价")
        for p in range(2):
            totals[p] += points[p]
    if totals != [100, 100]:
        raise ValueError(f"每方须报满 100 点，目前 {parties[0]}={totals[0]}、{parties[1]}={totals[1]}")


def initial_owners(items):
    owners = []
    reasons = []
    own = [0, 0]
    for item in items:
        a, b = item["points"]
        owner = (0 if a > b else 1) if a != b else None
        owners.append(owner)
        reasons.append("higher" if owner is not None else "tie")
        if owner is not None:
            own[owner] += item["points"][owner]
    for i, item in enumerate(items):
        if owners[i] is None:
            points = item["points"][0]
            if points == 0:
                owner = 0
                reasons[i] = "zero"
            else:
                owner = 0 if own[0] <= own[1] else 1
            owners[i] = owner
            own[owner] += points
    return owners, reasons, own


def ledger(items, first_shares):
    rows = []
    values = [[Fraction(0), Fraction(0)] for _ in range(2)]
    for item, first in zip(items, first_shares):
        shares = [first, 1 - first]
        # 每行对应一方的报价，每列对应一方的所得。
        contributions = [[v * share for share in shares] for v in item["points"]]
        for viewer in range(2):
            for holder in range(2):
                values[viewer][holder] += contributions[viewer][holder]
        rows.append({"name": item["name"], "shares": list(map(str, shares)),
                     "values": [list(map(str, row)) for row in contributions]})
    return {"items": rows, "values": [list(map(str, row)) for row in values]}


def allocate(case):
    validate(case)
    items = case["items"]
    owners, reasons, own = initial_owners(items)
    shares = [Fraction(owner == 0) for owner in owners]
    initial = [{"name": item["name"], "owner": owner, "rule": reason}
               for item, owner, reason in zip(items, owners, reasons)]
    start = list(map(str, own))
    queue = []
    moves = []
    donor = None
    if own[0] != own[1]:
        donor = 0 if own[0] > own[1] else 1
        recipient = 1 - donor
        candidates = []
        for i, (item, owner) in enumerate(zip(items, owners)):
            a, b = item["points"][donor], item["points"][recipient]
            if owner == donor and a > 0:
                # 有限比值在前，无穷在后。同档采用输入行次。
                candidates.append((b == 0, Fraction(a, b) if b else Fraction(0), i))
        candidates.sort()
        for infinite, ratio, i in candidates:
            item = items[i]
            queue.append({"name": item["name"], "ratio": "∞" if infinite else str(ratio)})
            if own[donor] == own[recipient]:
                continue
            a, b = item["points"][donor], item["points"][recipient]
            gap = own[donor] - own[recipient]
            part = min(Fraction(1), Fraction(gap, a + b))
            before = list(map(str, own))
            own[donor] -= part * a
            own[recipient] += part * b
            shares[i] += part if recipient == 0 else -part
            moves.append({"name": item["name"], "part": str(part), "before": before,
                          "after": list(map(str, own))})
    final = ledger(items, shares)
    return {"format": "divide-once/deed-1", "case": case, "initial": initial, "start": start,
            "donor": donor, "queue": queue, "moves": moves, "final": final}


def at_step(deed, step):
    if step < 0 or step > len(deed["moves"]):
        raise ValueError(f"步骤须为 0 至 {len(deed['moves'])} 的整数")
    shares = {row["name"]: Fraction(row["owner"] == 0) for row in deed["initial"]}
    for move in deed["moves"][:step]:
        part = Fraction(move["part"])
        shares[move["name"]] += part if deed["donor"] == 1 else -part
    return ledger(deed["case"]["items"], shares.values())


def shift(case, party, source, dest, count):
    validate(case)
    if party not in case["parties"]:
        raise ValueError(f"找不到参与者 {party}")
    items = {item["name"]: item["points"] for item in case["items"]}
    if source not in items or dest not in items or source == dest:
        raise ValueError("请指定两个已列出且不同的物品名")
    p = case["parties"].index(party)
    if not 0 < count <= items[source][p]:
        raise ValueError(f"移动点数须为正整数且不得超过 {party} 给 {source} 的 {items[source][p]} 点")
    items[source][p] -= count
    items[dest][p] += count
