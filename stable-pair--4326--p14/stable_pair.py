#!/usr/bin/env python3
"""稳配证词 · strict two-sided matching with checkable certificates."""
import argparse
from collections import deque
import hashlib
import json
import sys
from pathlib import Path


def unique_object(items):
    obj = {}
    for key, value in items:
        if key in obj:
            raise ValueError(f"重复 JSON 键 {key!r}")
        obj[key] = value
    return obj


def bad_constant(token):
    raise ValueError(f"非法 JSON 常量 {token}")


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_object,
                          parse_constant=bad_constant)
    except (OSError, ValueError) as error:
        raise ValueError(f"{path}：{error}") from error


def valid_id(name):
    return isinstance(name, str) and name.strip() != "" and name.isprintable()


def validate_profile(profile):
    if not isinstance(profile, dict) or set(profile) != {"left", "right"}:
        raise ValueError("偏好表必须恰含 left 与 right 两个对象")
    if not all(isinstance(side, dict) for side in profile.values()):
        raise ValueError("每侧必须是对象，以参与者名字为键")
    for side, other in (("left", "right"), ("right", "left")):
        for person, prefs in profile[side].items():
            if not valid_id(person):
                raise ValueError(f"{side} 名字须为非空可打印字符串")
            if not isinstance(prefs, list):
                raise ValueError(f"{side}.{person} 需要一个严格排序数组")
            seen = set()
            for index, partner in enumerate(prefs, 1):
                if not valid_id(partner) or partner not in profile[other]:
                    raise ValueError(f"{side}.{person} 第 {index} 志愿不是已知对侧参与者")
                if partner in seen:
                    raise ValueError(f"{side}.{person} 重复列出 {partner}")
                seen.add(partner)
    return profile


def ranks(table):
    return {person: {other: rank for rank, other in enumerate(prefs, 1)}
            for person, prefs in table.items()}


def orientation(profile, side):
    opposite = "right" if side == "left" else "left"
    return profile[side], profile[opposite]


def left_first(held, side):
    pairs = ([p, r] if side == "left" else [r, p] for r, p in held.items())
    return sorted(pairs)


def digest(profile):
    encoded = json.dumps(profile, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def solve(profile, side):
    proposals, responses = orientation(profile, side)
    order = ranks(responses)
    free = deque(sorted(proposals))
    cursor = dict.fromkeys(proposals, 0)
    held = {}
    events = []
    while free:
        person = free.popleft()
        if cursor[person] == len(proposals[person]):
            continue
        receiver = proposals[person][cursor[person]]
        cursor[person] += 1
        old = held.get(receiver)
        preferences = order[receiver]
        if person not in preferences:
            decision = "unlisted"
            free.append(person)
        elif old is None:
            decision = "hold"
            held[receiver] = person
        elif preferences[person] < preferences[old]:
            decision = "replace"
            held[receiver] = person
            free.append(old)
        else:
            decision = "reject"
            free.append(person)
        events.append({"from": person, "to": receiver, "previous": old, "decision": decision})
    return {"format": "stable-pair/1", "profile_sha256": digest(profile), "side": side,
            "events": events, "pairs": left_first(held, side)}


def assignment(profile, pairs):
    if not isinstance(pairs, list):
        raise ValueError("分配须为 [左名, 右名] 的数组")
    left = {}
    right = {}
    for index, pair in enumerate(pairs, 1):
        if not isinstance(pair, list) or len(pair) != 2 or not all(valid_id(a) for a in pair):
            raise ValueError(f"第 {index} 对需要两个名字，顺序为左、右")
        a, b = pair
        if a not in profile["left"] or b not in profile["right"]:
            raise ValueError(f"第 {index} 对含未知名字")
        if a in left or b in right:
            raise ValueError(f"第 {index} 对重复占用参与者")
        if b not in profile["left"][a] or a not in profile["right"][b]:
            raise ValueError(f"第 {index} 对 {a}、{b} 未获双方列名")
        left[a], right[b] = b, a
    return left, right


def audit(profile, pairs):
    left, right = assignment(profile, pairs)
    left_ranks, right_ranks = ranks(profile["left"]), ranks(profile["right"])
    witnesses = []
    for a in sorted(profile["left"]):
        current_left = left.get(a)
        for b, left_rank in left_ranks[a].items():
            if b == current_left:
                break
            right_rank = right_ranks[b].get(a)
            if right_rank is None:
                continue
            current_right = right.get(b)
            current_right_rank = right_ranks[b].get(current_right)
            if current_right_rank is None or right_rank < current_right_rank:
                witnesses.append({
                    "pair": [a, b],
                    "left": {"current": current_left, "current_rank": left_ranks[a].get(current_left),
                             "witness_rank": left_rank},
                    "right": {"current": current_right, "current_rank": current_right_rank,
                              "witness_rank": right_rank}
                })
    return {"stable": not witnesses, "blocking_pairs": witnesses,
            "unmatched_left": sorted(profile["left"].keys() - left.keys()),
            "unmatched_right": sorted(profile["right"].keys() - right.keys())}


def compare(profile):
    left_run = solve(profile, "left")
    right_run = solve(profile, "right")
    left_maps = assignment(profile, left_run["pairs"])
    right_maps = assignment(profile, right_run["pairs"])
    people = {}
    for index, side in enumerate(("left", "right")):
        order = ranks(profile[side])
        people[side] = []
        for person in sorted(profile[side]):
            a, b = left_maps[index].get(person), right_maps[index].get(person)
            people[side].append({"person": person,
                                 "left_proposes": {"partner": a, "rank": order[person].get(a)},
                                 "right_proposes": {"partner": b, "rank": order[person].get(b)}})
    return {"unique": left_run["pairs"] == right_run["pairs"],
            "left_proposes": left_run["pairs"], "right_proposes": right_run["pairs"],
            "by_participant": people}


def reduced_side(table, keep_out, other_target, would_tempt):
    """Remove the fixed endpoints and impose a cutoff on potential blocking partners."""
    required = []
    reduced = {}
    for person, prefs in table.items():
        if person == keep_out:
            continue
        if person in would_tempt and other_target in prefs:
            required.append(person)
            reduced[person] = prefs[:prefs.index(other_target)]
        else:
            reduced[person] = [p for p in prefs if p != other_target]
    return reduced, required


def partner_options(profile, side, name):
    focal, opposite = orientation(profile, side)
    if name not in focal:
        raise ValueError(f"{side} 没有参与者 {name!r}")
    baseline = solve(profile, side)["pairs"]
    initial_partners = dict(baseline)
    side_index = 0 if side == "left" else 1
    unmatched = all(pair[side_index] != name for pair in baseline)
    rows = []
    for rank, other in enumerate(focal[name], 1):
        row = {"partner": other, "rank": rank}
        rows.append(row)
        if name not in opposite[other]:
            row.update(status="unlisted_by_partner")
            continue
        # In any stable extension of the fixed pair, each mutually acceptable
        # person preferred by either endpoint must obtain someone even better.
        preferred_by_other = set(opposite[other][:opposite[other].index(name)])
        preferred_by_name = set(focal[name][:rank - 1])
        partial_focal, need_focal = reduced_side(focal, name, other, preferred_by_other)
        partial_other, need_other = reduced_side(opposite, other, name, preferred_by_name)
        reduced = {"left": partial_focal, "right": partial_other}
        residual = solve(reduced, "left")["pairs"]
        matched_focal, matched_other = assignment(reduced, residual)
        missing_focal = sorted(set(need_focal) - matched_focal.keys())
        missing_other = sorted(set(need_other) - matched_other.keys())
        if missing_focal or missing_other:
            missing = {side: missing_focal, "right" if side == "left" else "left": missing_other}
            row.update(status="unattainable", unmatched_required=missing)
            continue
        extended = residual + [[name, other]]
        witness = sorted(extended if side == "left" else [[b, a] for a, b in extended])
        if not audit(profile, witness)["stable"]:
            raise RuntimeError("固定配对的证词与原表稳定性不符")
        final_partners = dict(witness)
        changes = [{"left": person, "before": initial_partners.get(person), "after": final_partners.get(person)}
                   for person in sorted(profile["left"])
                   if initial_partners.get(person) != final_partners.get(person)]
        row.update(status="attainable", witness=witness, changed_left=changes)
    return {"side": side, "person": name, "options": rows, "can_be_unmatched": unmatched,
            "unmatched_witness": baseline if unmatched else None}


def replay(profile, run, step=None):
    """Check all decisions with a separately maintained set of engagements and next choices."""
    fields = {"format", "profile_sha256", "side", "events", "pairs"}
    if not isinstance(run, dict) or set(run) != fields or run["format"] != "stable-pair/1":
        raise ValueError("证书格式错误")
    if run["profile_sha256"] != digest(profile):
        raise ValueError("偏好表指纹与证书不符")
    side, events = run["side"], run["events"]
    if side not in ("left", "right") or not isinstance(events, list):
        raise ValueError("提案方或事件数组无效")
    target = len(events) if step is None else step
    if not 0 <= target <= len(events):
        raise ValueError(f"步数须在 0 到 {len(events)} 之间")
    requests, reviews = orientation(profile, side)
    remaining = {p: deque(options) for p, options in requests.items()}
    queue = deque(p for p in sorted(requests) if remaining[p])
    held = {}
    snapshot = []
    for number, event in enumerate(events, 1):
        if not isinstance(event, dict) or set(event) != {"from", "to", "previous", "decision"}:
            raise ValueError(f"第 {number} 步字段不完整")
        if not queue:
            raise ValueError(f"第 {number} 步没有可提案者")
        person = queue.popleft()
        receiver = remaining[person].popleft()
        old = held.get(receiver)
        if (event["from"], event["to"], event["previous"]) != (person, receiver, old):
            raise ValueError(f"第 {number} 步与队列、志愿或暂配冲突")
        # Scan this reviewer's strict list to select between the two contenders.
        winner = next((p for p in reviews[receiver] if p in (person, old)), None)
        if winner == person:
            expected = "hold" if old is None else "replace"
            held[receiver] = person
            displaced = old
        else:
            expected = "unlisted" if person not in reviews[receiver] else "reject"
            displaced = person
        if event["decision"] != expected:
            raise ValueError(f"第 {number} 步决定应为 {expected}")
        if displaced is not None and remaining[displaced]:
            queue.append(displaced)
        if number == target:
            snapshot = left_first(held, side)
    if queue:
        raise ValueError("轨迹提前结束，仍有可提案者")
    if run["pairs"] != left_first(held, side):
        raise ValueError("终局分配与轨迹不符")
    return {"verified": True, "side": side, "step": target, "total_steps": len(events),
            "event": events[target - 1] if target else None, "held_pairs": snapshot}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    descriptions = {"compare": "比较两端及每人的名次", "solve": "导出单侧提案轨迹证书",
                    "audit": "核查分配，列出所有阻塞对", "replay": "验证证书并查看指定步",
                    "partners": "查某人哪些志愿可在稳定解中实现",
                    "enumerate": "穷举小实例全部稳定解"}
    for name, help_text in descriptions.items():
        command = commands.add_parser(name, help=help_text, description=help_text)
        command.add_argument("profile", help="双边偏好 JSON 文件")
        if name in ("solve", "partners"):
            if name == "partners":
                command.add_argument("person", help="所选侧的参与者名字")
            command.add_argument("--side", choices=("left", "right"), required=True)
        elif name == "audit":
            command.add_argument("candidate", help="分配 JSON 文件")
        elif name == "replay":
            command.add_argument("certificate", help="由 solve 写出的 JSON 文件")
            command.add_argument("--step", type=int, help="0 表示开始，默认终局")
    args = parser.parse_args(argv)
    try:
        profile = validate_profile(read_json(args.profile))
        if args.command == "solve":
            report = solve(profile, args.side)
        elif args.command == "audit":
            report = audit(profile, read_json(args.candidate))
        elif args.command == "replay":
            report = replay(profile, read_json(args.certificate), args.step)
        elif args.command == "partners":
            report = partner_options(profile, args.side, args.person)
        elif args.command == "compare":
            report = compare(profile)
        else:
            from oracle import enumerate_stable
            report = enumerate_stable(profile)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1 if args.command == "audit" and not report["stable"] else 0
    except (ValueError, RecursionError) as error:
        print(f"输入错误：{error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
