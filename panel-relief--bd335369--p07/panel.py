"""单轮裁判替补；Python 标准库。"""
import argparse
from dataclasses import dataclass
from itertools import combinations
import json
from pathlib import Path
import sys
import unicodedata

MAX_ROOMS = 6
MAX_JUDGES = 16
MAX_BYTES = 256 * 1024
DEFAULT_BUDGET = 250_000


class InputError(ValueError):
    pass


def need(condition, message):
    if not condition:
        raise InputError(message)


def obj(x, required, allowed, path):
    need(isinstance(x, dict), f"{path} 需要对象")
    missing = set(required) - x.keys()
    unknown = x.keys() - set(required) - set(allowed)
    need(not missing, f"{path} 缺字段 {sorted(missing)}")
    need(not unknown, f"{path} 有未知字段 {sorted(unknown)}")


def label(x, path):
    need(isinstance(x, str) and 1 <= len(x) <= 80 and x.strip() == x
         and all(not unicodedata.category(c).startswith('C') and c.isprintable() for c in x),
         f"{path} 需要 1 至 80 个可打印字符，首尾无空格")
    return x


def names(x, path):
    need(isinstance(x, list), f"{path} 需要列表")
    for s in x:
        label(s, path)
    need(len(set(x)) == len(x), f"{path} 有重复值")
    return x


def indexed(x, path, maximum):
    need(isinstance(x, list) and 1 <= len(x) <= maximum,
         f"{path} 需要 1 至 {maximum} 条记录")
    records = {}
    for entry in x:
        need(isinstance(entry, dict), f"{path} 记录需要对象")
        k = label(entry.get("id"), f"{path}.id")
        need(k not in records, f"{path} 重复 ID {k}")
        records[k] = entry
    return dict(sorted(records.items()))


def parse(data, absent=()):
    obj(data, ["round", "rooms", "judges"], ["note", "school_ids"], "顶层")
    label(data["round"], "round")
    if "note" in data:
        label(data["note"], "note")
    rooms = indexed(data["rooms"], "rooms", MAX_ROOMS)
    judges = indexed(data["judges"], "judges", MAX_JUDGES)
    registry = set(names(data["school_ids"], "school_ids")) if "school_ids" in data else None
    def check_school(school, path):
        if registry is not None:
            need(school in registry, f"{path} 院校 {school} 未在 school_ids 登记；请核对 ID")
    old, team_ids = {}, set()
    for r, room in rooms.items():
        obj(room, ["id", "teams", "chair", "wings"], [], r)
        teams = indexed(room["teams"], r + ".teams", 4)
        need(len(teams) in (2, 4), f"{r} 需要 2 或 4 支队伍")
        need(team_ids.isdisjoint(teams), f"{r} 队伍跨室重复")
        team_ids.update(teams)
        for t, team in teams.items():
            obj(team, ["id", "school"], [], t)
            label(team["school"], t + ".school")
            check_school(team["school"], t + ".school")
        wings = names(room["wings"], r + ".wings")
        need(len(wings) in (0, 2), f"{r} 需要 0 或 2 名翼席")
        for role, members in (("chair", [room["chair"]]), ("wing", wings)):
            for j in members:
                label(j, r + "." + role)
                need(j in judges and j not in old, f"{r} 原席 {j} 未登记或重复占席")
                old[j] = (r, role)
    for j, judge in judges.items():
        obj(judge, ["id", "present", "can_chair"], ["schools", "avoid", "apart", "history"], j)
        for k in ("present", "can_chair"):
            need(type(judge[k]) is bool, f"{j}.{k} 需要 true/false")
        for school in names(judge.get("schools", []), j + ".schools"):
            check_school(school, j + ".schools")
        need(set(names(judge.get("avoid", []), j + ".avoid")) <= team_ids,
             f"{j}.avoid 包含本轮未登记队伍")
        apart = set(names(judge.get("apart", []), j + ".apart"))
        need(apart <= judges.keys() and j not in apart, f"{j}.apart 含未知裁判或本人")
        hist = judge.get("history", {})
        need(isinstance(hist, dict) and hist.keys() <= team_ids
             and all(type(v) is int and 0 <= v <= 10000 for v in hist.values()),
             f"{j}.history 需要本轮队伍到历史次数（0 至 10000）的映射")
    need(set(absent) <= judges.keys(), f"--absent 未登记 {sorted(set(absent) - judges.keys())}")
    people = {j: {**rec, "present": rec["present"] and j not in absent}
              for j, rec in judges.items()}
    return rooms, people, old


def disallow(room, judge, chair=False):
    reasons = []
    if not judge["present"]:
        reasons.append("本轮缺席")
    if chair and not judge["can_chair"]:
        reasons.append("无主席资格")
    for t in room["teams"]:
        if t["school"] in judge.get("schools", []):
            reasons.append(f"与 {t['id']} 同校（{t['school']}）")
        if t["id"] in judge.get("avoid", []):
            reasons.append(f"回避队伍 {t['id']}")
    return reasons


def clashes(judges, a, b):
    return b in judges[a].get("apart", []) or a in judges[b].get("apart", [])


@dataclass(frozen=True)
class Option:
    members: tuple
    mask: int
    cost: tuple


def options(r, room, judges, old, bits):
    eligible = [j for j in judges if not disallow(room, judges[j])]
    result = []
    for chair in eligible:
        if not judges[chair]["can_chair"]:
            continue
        pool = [j for j in eligible if j != chair and not clashes(judges, chair, j)]
        for wings in combinations(pool, len(room["wings"])):
            if len(wings) == 2 and clashes(judges, *wings):
                continue
            members = (chair, *wings)
            delta = repeats = switches = 0
            for i, j in enumerate(members):
                role = "wing" if i else "chair"
                # Initially count every present original occupant as having left.
                # Keeping a seat cancels one change; activating a reserve adds one.
                delta += int(j not in old) - int(old.get(j) == (r, role))
                switches += int(j in old and old[j][1] != role)
                repeats += sum(judges[j].get("history", {}).get(t["id"], 0) for t in room["teams"])
            result.append(Option(members, sum(bits[j] for j in members), (delta, repeats, switches)))
    return sorted(result, key=lambda p: (p.cost, p.members))


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def solve(data, budget=DEFAULT_BUDGET, absent=()):
    need(type(budget) is int and 1 <= budget <= 5_000_000, "budget 须在 1 至 5000000 之间")
    rooms, judges, old = parse(data, absent)
    bits = {j: 1 << i for i, j in enumerate(judges)}
    opts = {r: options(r, room, judges, old, bits) for r, room in rooms.items()}
    order = sorted(rooms, key=lambda r: (len(opts[r]), r))
    lower = [(0, 0, 0)] * (len(order) + 1)
    for i in reversed(range(len(order))):
        choices = opts[order[i]]
        if choices:
            lower[i] = add(lower[i + 1], choices[0].cost)
    used = 0
    capped = False
    best = None
    solution = []
    deepest = []

    def search(selected, mask, cost):
        nonlocal used, capped, best, solution, deepest
        i = len(selected)
        if best is not None and add(cost, lower[i]) >= best:
            return
        if i == len(order):
            best, solution = cost, list(selected)
            return
        if i > len(deepest):
            deepest = list(selected)
        for opt in opts[order[i]]:
            if used == budget:
                capped = True
                return
            used += 1
            if opt.mask & mask:
                continue
            selected.append(opt)
            search(selected, mask | opt.mask, add(cost, opt.cost))
            selected.pop()
            if capped:
                return

    if all(opts.values()):
        search([], 0, (sum(judges[j]["present"] for j in old), 0, 0))

    status = ("feasible" if best is not None else "unknown") if capped else (
        "optimal" if best is not None else "infeasible")
    result = dict(round=data["round"], status=status, budget=budget, attempts=used,
                  candidate_counts={r: len(o) for r, o in opts.items()}, absences=[],
                  direct_checks=[], diagnostics=[], panels=None, changes=None, objective=None)
    schools_in_draw = {t["school"] for room in rooms.values() for t in room["teams"]}
    if "school_ids" not in data:
        checks = [dict(judge=j, school=s) for j in judges for s in sorted(judges[j].get("schools", []))
                  if s not in schools_in_draw]
        if checks:
            result["school_check"] = dict(unmatched=checks, in_draw=sorted(schools_in_draw))
    if data.get("note"):
        result["note"] = data["note"]
    for j in sorted(old):
        r, role = old[j]
        if judges[j]["present"]:
            continue
        result["absences"].append(dict(judge=j, room=r, role=role))
        others = [k for k in old if old[k][0] == r and judges[k]["present"]]
        checks = {}
        for k in judges:
            if k not in old and judges[k]["present"]:
                reasons = disallow(rooms[r], judges[k], role == "chair")
                reasons.extend(f"与原席 {peer} 互斥" for peer in others if clashes(judges, k, peer))
                checks[k] = reasons
        result["direct_checks"].append(dict(room=r, role=role, missing=j, reserves=checks))
    if best is not None:
        result["objective"] = dict(zip(("changed_present", "repeat_encounters", "role_switches"), best))
        selection = dict(zip(order, solution))
        result["panels"] = {r: dict(chair=selection[r].members[0], wings=list(selection[r].members[1:]))
                            for r in rooms}
        now = {j: (r, "chair" if i == 0 else "wing") for r, p in selection.items()
               for i, j in enumerate(p.members)}
        def seat(loc):
            return None if loc is None else dict(room=loc[0], role=loc[1])
        result["changes"] = [dict(judge=j, before=seat(old.get(j)), after=seat(now.get(j)))
                             for j in judges if judges[j]["present"] and old.get(j) != now.get(j)]
    if status == "infeasible":
        for r in order:
            if opts[r]:
                continue
            room = rooms[r]
            eligible = [j for j in judges if not disallow(room, judges[j])]
            reasons = [f"{r} 共需 {len(room['wings']) + 1} 人，可入室 {len(eligible)} 人，"
                       f"其中主席候选 {sum(judges[j]['can_chair'] for j in eligible)} 人。"]
            for j in judges:
                why = disallow(room, judges[j], True)
                if why:
                    reasons.append(f"{j}（主席席位）：" + "、".join(why))
            if room["wings"]:
                reasons.extend(f"同组互斥：{a} / {b}" for a, b in combinations(eligible, 2) if clashes(judges, a, b))
            result["diagnostics"].extend(reasons)
        if all(opts.values()):
            blocked = order[len(deepest)]
            assigned = {j: r for r, p in zip(order, deepest) for j in p.members}
            relevant = {j for p in opts[blocked] for j in p.members if j in assigned}
            result["diagnostics"].append("各室单独均有合法小组，但穷尽所有互不重复的组合后仍无法同时覆盖。")
            prefix = "、".join(f"{r}（{' / '.join(p.members)}）" for r, p in zip(order, deepest))
            result["diagnostics"].append(f"占用示例：先排 {prefix}，则 {blocked} 的 {len(opts[blocked])} 组均被占用阻断。")
            result["diagnostics"].append("涉及已占席：" + "、".join(f"{j} 在 {assigned[j]}" for j in sorted(relevant)))
    if capped:
        result["diagnostics"].append("已用完搜索预算，可调高 --budget 再算。")
    return result


def render(x):
    state = dict(optimal="已证最优", infeasible="已证无法补齐", feasible="已找到合法表，最优性未定",
                 unknown="预算耗尽，可行性未定")[x["status"]]
    lines = [f"{x['round']} ｜ 裁判替补单", state]
    if "note" in x:
        lines.append(x["note"])
    if "school_check" in x:
        check = x["school_check"]
        lines += ["", "发布前核对院校回避", "  本轮队伍院校：" + "、".join(check["in_draw"])]
        for item in check["unmatched"]:
            lines.append(f"  {item['judge']} 的 {item['school']} 未匹配本轮任何队伍。请核对拼写或确认该校本轮未参赛。")
    roles = {"wing": "翼席", "chair": "主席"}
    def point(s):
        return f"{s['room']} · {roles[s['role']]}" if s else "待命"
    lines += ["", "缺席退出（原公布表）"]
    lines.extend(f"  {a['judge']}  {point(a)}" for a in x["absences"])
    if not x["absences"]:
        lines.append("  无原席缺席")
    if x["panels"] is not None:
        lines += ["", "逐人通知"]
        lines.extend(f"  {a['judge']}  {point(a['before'])} → {point(a['after'])}" for a in x["changes"])
        if not x["changes"]:
            lines.append("  到场人员均维持原安排")
        lines += ["", "本轮新表"]
        for r, p in x["panels"].items():
            wings = "；翼席 " + "、".join(p["wings"]) if p["wings"] else ""
            lines.append(f"  {r}  主席 {p['chair']}{wings}")
        o = x["objective"]
        lines.append(f"  到场变更 {o['changed_present']} 人 ｜ 重复执裁 {o['repeat_encounters']} 次 ｜ 升降任 {o['role_switches']} 人")
    if x["direct_checks"]:
        lines += ["", "保留其他到场原席时的直接替补检查"]
        for d in x["direct_checks"]:
            lines.append(f"  {point(d)}（{d['missing']} 的空缺）")
            if not d["reserves"]:
                lines.append("    无到场待命人员")
            for j, why in d["reserves"].items():
                lines.append(f"    {j}  " + ("、".join(why) if why else "可补本席，仍须核对全轮"))
    if x["diagnostics"]:
        lines += ["", "排障记录", *("  " + s for s in x["diagnostics"])]
    counts = "，".join(f"{r} {n}" for r, n in x["candidate_counts"].items())
    lines.append(f"\n各室合法组数：{counts} ｜ 候选尝试 {x['attempts']} / {x['budget']}")
    return "\n".join(lines)


def next_input(data, result, absent):
    """Carry the published panel and attendance forward without mutating the source."""
    rooms = [{**r, **result["panels"][r["id"]]} for r in data["rooms"]]
    judges = [{**j, "present": j["present"] and j["id"] not in absent} for j in data["judges"]]
    return {**data, "rooms": rooms, "judges": judges}


def encode_next_input(data):
    """Prefer readable UTF-8, compacting only when necessary to reopen it."""
    pretty = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if len(pretty) <= MAX_BYTES:
        return pretty
    compact = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    need(len(compact) <= MAX_BYTES,
         f"新底表紧凑编码仍有 {len(compact)} 字节，超过 256 KiB；"
         "请精简未使用的院校记录后重算。标准输出为空。")
    return compact + b"\n" if len(compact) < MAX_BYTES else compact


def notice(data, result):
    lines = [f"{data['round']} ｜ 本轮裁判表"]
    for r in sorted(data["rooms"], key=lambda r: r["id"]):
        panel = result["panels"][r["id"]]
        teams = " / ".join(t["id"] for t in r["teams"])
        lines += ["", f"{r['id']} ｜ {teams}", f"  主席  {panel['chair']}"]
        if panel["wings"]:
            lines.append("  翼席  " + "、".join(panel["wings"]))
    return "\n".join(lines)


def unique_pairs(pairs):
    d = {}
    for k, v in pairs:
        need(k not in d, f"JSON 重复字段 {k}")
        d[k] = v
    return d


def main():
    parser = argparse.ArgumentParser(description="根据原公布表与当轮缺席/回避重排裁判")
    parser.add_argument("input", help="UTF-8 JSON，- 表示标准输入")
    parser.add_argument("--absent", action="append", default=[], metavar="ID", help="临时标记缺席，可重复")
    parser.add_argument("--budget", type=int, default=DEFAULT_BUDGET, help="候选尝试上限，默认 250000")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="输出机器可读结果")
    output.add_argument("--next-input", action="store_true", help="导出更新席位和到场情况的下一份工作底表")
    output.add_argument("--notice", action="store_true", help="导出供参赛者核对的裁判表，仅含轮次、房间、队伍、裁判席位")
    args = parser.parse_args()
    try:
        if args.input == "-":
            raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        else:
            with Path(args.input).open("rb") as f:
                raw = f.read(MAX_BYTES + 1)
        need(len(raw) <= MAX_BYTES, "输入超出 256 KiB")
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_pairs)
        result = solve(data, args.budget, args.absent)
    except (ValueError, OSError, RecursionError) as err:
        parser.exit(2, f"输入错误：{err}\n")
    status = result["status"]
    code = {"optimal": 0, "infeasible": 3, "unknown": 4, "feasible": 5}[status]
    if args.next_input or args.notice:
        if result["panels"] is None:
            print(f"未生成导出文件内容（{status}）。请用默认模式查看内部排障记录。", file=sys.stderr)
            return code
        if status == "feasible":
            print("已有合法表，最优性未定。", file=sys.stderr)
        if "school_check" in result:
            print("回避名单中有未匹配本轮队伍的院校；请在内部变更单核对。", file=sys.stderr)
    if args.next_input:
        try:
            payload = encode_next_input(next_input(data, result, args.absent))
        except InputError as err:
            parser.exit(2, f"底表导出失败：{err}\n")
        sys.stdout.buffer.write(payload)
    elif args.notice:
        print(notice(data, result))
    elif args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render(result))
    return code


if __name__ == "__main__":
    sys.exit(main())
