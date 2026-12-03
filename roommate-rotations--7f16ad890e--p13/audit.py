"""Read a proposed Irving certificate as local deductions on ordinary lists.

This module never seeks a rotation or calls the solver. Any legal choice of
free sender, exposed cycle or ordering of the simultaneous deletions is valid.
"""
from oracle import blocking_pairs
from profiles import validate


def require(test, message):
    if not test:
        raise ValueError(message)


def fields(value, keys):
    return isinstance(value, dict) and set(value) == set(keys.split())


def people(value, names, length=None):
    return (isinstance(value, list) and (length is None or len(value) == length)
            and all(isinstance(p, str) and p in names for p in value))


def edge(a, b):
    return (a, b) if a < b else (b, a)


def cutoffs(table, offers):
    """Deduce every permitted deletion and retain a reason from the pre-step table."""
    reasons = {}
    for sender, receiver in offers:
        row = table[receiver]
        for candidate in row[row.index(sender) + 1:]:
            reasons.setdefault(edge(receiver, candidate), (receiver, sender, candidate))
    return reasons


def check_rotation(event, table):
    require(fields(event, "kind tail cycle deleted"), "轮换字段不完整")
    cycle = event["cycle"]
    require(isinstance(cycle, list) and len(cycle) >= 2, "轮换至少需要两名提议人")
    require(all(people(row, table, 3) for row in cycle), "轮换三元组无效")
    xs = [row[0] for row in cycle]
    path = event["tail"]
    require(people(path, table), "入环尾段成员无效")
    require(len(set(path + xs)) == len(path) + len(xs), "尾段或环中出现重复提议人")
    for p, first, second in cycle:
        require(table[p][:2] == [first, second], f"{p} 的表头或次选不符合旧表")
    chain = path + xs + xs[:1]
    for p, next_sender in zip(chain, chain[1:]):
        require(len(table[p]) >= 2, f"{p} 缺少次选")
        second = table[p][1]
        require(table[second][-1] == next_sender,
                f"{p} 的次选 {second} 的表尾应为 {table[second][-1]}")
    return [(p, second) for p, _, second in cycle]


def audit(profile, trace, person=None):
    profile = validate(profile)
    require(fields(trace, "format profile events result") and trace["format"] == "roommates-1",
            "无法识别轨迹格式")
    require(trace["profile"] == profile, "外部原表与轨迹内嵌偏好不同")
    events, result = trace["events"], trace["result"]
    require(isinstance(events, list) and isinstance(result, dict), "轨迹动作或结论格式错误")
    if person is None and people(result.get("empty"), profile) and result["empty"]:
        person = result["empty"][0]
    require(person is None or person in profile, "溯源成员不存在")
    ranks = {p: {q: i for i, q in enumerate(row, 1)} for p, row in profile.items()}
    table = {p: row.copy() for p, row in profile.items()}
    free, held = set(profile), {}
    phase, rotations, deletions = 1, 0, 0
    empty, history = [], []
    for number, event in enumerate(events, 1):
        try:
            require(not empty, "空表出现后仍有动作")
            require(isinstance(event, dict), "动作必须是对象")
            if event.get("kind") == "phase1-complete":
                require(fields(event, "kind") and phase == 1 and not free, "第一阶段尚未完成或已结束")
                require(all(table[table[p][0]][-1] == p for p in table), "短表首尾关系不成立")
                phase = 2
                continue
            if event.get("kind") == "offer":
                require(phase == 1 and fields(event, "kind sender receiver displaced deleted"), "提议阶段或字段错误")
                sender, receiver = event["sender"], event["receiver"]
                require(people([sender, receiver], table) and sender in free, "提议人须为自由成员")
                require(table[sender][0] == receiver, f"{receiver} 不是 {sender} 的表头")
                previous = held.get(receiver)
                require(previous == event["displaced"], "被替代者与暂留记录不同")
                if previous is not None:
                    require(ranks[receiver][sender] < ranks[receiver][previous], "新提议未优于旧提议")
                    free.add(previous)
                held[receiver] = sender
                free.remove(sender)
                offers = [(sender, receiver)]
            elif event.get("kind") == "rotation":
                require(phase == 2, "第一阶段结束前出现轮换")
                offers = check_rotation(event, table)
                rotations += 1
            else:
                raise ValueError("未知动作类型")
            reasons = cutoffs(table, offers)
            listed = event["deleted"]
            require(isinstance(listed, list) and all(people(pair, table, 2) for pair in listed),
                    "删边须为成员对")
            actual = {edge(a, b) for a, b in listed}
            require(len(actual) == len(listed), "同一步有重复删边")
            missing, extra = reasons.keys() - actual, actual - reasons.keys()
            require(not missing and not extra, f"删边与旧表截点不符，缺少 {sorted(missing)}，多出 {sorted(extra)}")
            for a, b in reasons:
                table[a].remove(b)
                table[b].remove(a)
                if person in (a, b):
                    receiver, kept, cut = reasons[(a, b)]
                    history.append({"step": number, "candidate": b if person == a else a,
                                    "receiver": receiver, "kept": kept, "cut": cut,
                                    "kept_original_rank": ranks[receiver][kept],
                                    "cut_original_rank": ranks[receiver][cut]})
            deletions += len(actual)
            empty = sorted({p for pair in actual for p in pair if not table[p]})
        except ValueError as exc:
            raise ValueError(f"第 {number} 步：{exc}") from exc
    if empty:
        require(fields(result, "status phase empty") and result["status"] == "impossible"
                and type(result["phase"]) is int and result["phase"] == phase
                and result["empty"] == empty, "结论中的空表、阶段与实际终态不符")
    else:
        require(phase == 2 and all(len(row) == 1 for row in table.values()), "轨迹在配对确定前终止")
        require(fields(result, "status pairs") and result["status"] == "stable", "缺少稳定配对结论")
        require(not blocking_pairs(profile, result["pairs"]), "最终配对在原表上出现阻塞")
        require(all(table[a] == [b] and table[b] == [a] for a, b in result["pairs"]),
                "最终配对与单元素表不符")
    summary = {"status": result["status"], "steps": len(events), "rotations": rotations,
               "deleted_edges": deletions, "phase": phase, "empty": empty}
    if person is not None:
        summary["row"] = {"person": person, "remaining": table[person], "cuts": history}
    return summary
