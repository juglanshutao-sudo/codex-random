"""Compare two validated single-dance reports and identify the first decision affected."""
from hashlib import sha256


def source(snapshot):
    return {"path": str(snapshot.path), "sha256": sha256(snapshot.data).hexdigest()}


def by_bib(report):
    return {bib: {"first": p["first"], "last": p["last"], "mark": p["mark"], "group": p["bibs"]}
            for p in report["placements"] for bib in p["bibs"]}


def verdict(step):
    return {k: v for k, v in step.items() if k != "tallies"}


def first_delta(before, after, *, decisions_only=False):
    for i in range(max(len(before), len(after))):
        old = before[i] if i < len(before) else None
        new = after[i] if i < len(after) else None
        if decisions_only and old is not None and new is not None and verdict(old) == verdict(new):
            continue
        if old != new:
            return {"step": i + 1, "before": old, "after": new}
    return None


def threshold_records(report):
    columns = {}
    for step in report["ledger"]:
        if step["action"] in ("column", "compare"):
            columns.setdefault(step["threshold"], []).append(step)
    return columns


def compare(before, after, roster, original, revised):
    changes = []
    for bib, old in before["marks"].items():
        for judge, was, now in zip(before["judges"], old, after["marks"][bib]):
            if was != now:
                changes.append({"judge": judge, "bib": bib, "before": was, "after": now})
    previous, current = by_bib(before), by_bib(after)
    positions = [{"bib": bib, "before": previous[bib], "after": current[bib]}
                 for bib in before["marks"] if previous[bib] != current[bib]]
    left, right = threshold_records(before), threshold_records(after)
    changed_thresholds = [k for k in sorted(left.keys() | right.keys()) if left.get(k) != right.get(k)]
    return {"event": before["event"], "roster": source(roster), "before": source(original),
            "after": source(revised), "changes": changes, "placement_changes": positions,
            "changed_thresholds": changed_thresholds,
            "first_tally_change": first_delta(before["ledger"], after["ledger"]),
            "first_decision_change": first_delta(before["ledger"], after["ledger"], decisions_only=True)}


def decision_line(step):
    if step is None:
        return "无此步"
    if step["action"] == "award":
        return f'席位 {step["first"]}–{step["last"]} 归 {", ".join(step["bibs"])}'
    if step["action"] == "compare":
        order = " > ".join("、".join(group) for group in step["ordered_groups"])
        return f'前 {step["threshold"]} 名票分组 {order}'
    members = ", ".join(step["qualified"]) or "无"
    return f'前 {step["threshold"]} 名票过半者 {members}'


def text_comparison(report):
    print(report["event"] + " · 更正复核")
    for label, key in [("名册", "roster"), ("原票", "before"), ("更正票", "after")]:
        print(f'{label}  {report[key]["path"]}  SHA-256 {report[key]["sha256"]}')
    print(f'改录 {len(report["changes"])} 票；受影响选手名次 {len(report["placement_changes"])} 个')
    for row in report["changes"]:
        print(f'  裁判 {row["judge"]}，选手 {row["bib"]}，原票 {row["before"]} → {row["after"]}')
    for row in report["placement_changes"]:
        old, new = row["before"], row["after"]
        print(f'  选手 {row["bib"]}  席位 {old["first"]}–{old["last"]}（记 {old["mark"]}）'
              f' → {new["first"]}–{new["last"]}（记 {new["mark"]}）')
    print("计数或比较过程有变化的阈值 " + (", ".join(map(str, report["changed_thresholds"])) or "无"))
    for label, key in [("首个受影响的账本步骤", "first_tally_change"), ("首个裁决变化", "first_decision_change")]:
        delta = report[key]
        if delta is None:
            print(label + "  无")
            continue
        old, new = delta["before"], delta["after"]
        print(f'{label}  第 {delta["step"]} 步  {decision_line(old)} → {decision_line(new)}')
        if key == "first_tally_change" and old and new:
            old_t, new_t = old.get("tallies", {}), new.get("tallies", {})
            for bib in dict.fromkeys([*old_t, *new_t]):
                if old_t.get(bib) != new_t.get(bib):
                    def value(t):
                        return f'{t["count"]} 票／和 {t["sum"]}' if t else "未参与"
                    print(f"  {bib}  {value(old_t.get(bib))} → {value(new_t.get(bib))}")
