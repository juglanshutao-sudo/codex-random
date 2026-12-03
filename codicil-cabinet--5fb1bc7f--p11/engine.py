"""Deterministic codicil simulation, evidence and replay validation."""
from functools import lru_cache
from itertools import product


class GameError(ValueError):
    pass


def routes(case):
    return ["".join(x) for x in product("AB", repeat=len(case["rounds"]))]


def execute(case, route):
    if route not in routes(case):
        raise GameError("补遗编号无效。")
    holdings = list(case["initial"])
    log = []
    for letter, variants in zip(route, case["rounds"]):
        rule = variants["AB".index(letter)]
        before = holdings.copy()
        cond = rule.get("if")
        active = cond is None or holdings[cond[0]] == cond[1]
        op, i, j = rule["op"]
        if active:
            if op == "give":
                holdings[i] = j
            elif op == "swap":
                holdings[i], holdings[j] = holdings[j], holdings[i]
            else:
                raise GameError("未知条款操作。")
        log.append({"before": before, "after": holdings.copy(), "active": active, "op": op})
    return log


def observe(trace, query):
    step, kind, *arg = query
    row = trace[step]
    if kind in ("before", "after"):
        return row[kind][arg[0]]
    if kind == "changed":
        i = arg[0]
        return row["before"][i] != row["after"][i]
    if kind == "active":
        return row["active"]
    if kind == "op":
        return row["op"]
    if kind == "count":
        return row["after"].count(arg[0])
    raise GameError("未知物证类型。")


def finding(case, clue, trace):
    value = observe(trace, clue["query"])
    kind = clue["query"][1]
    if kind in ("before", "after"):
        return case["people"][value]
    if kind == "op":
        return {"give": "单件赠予", "swap": "双件互换"}[value]
    if kind == "count":
        return f"{value} 件"
    if kind == "active":
        return "已经执行" if value else "条件落空"
    return "发生转移" if value else "留在原处"


def candidates(case, revealed):
    target = execute(case, case["truth"])
    return [r for r in routes(case) if all(
        observe(execute(case, r), case["clues"][i]["query"]) ==
        observe(target, case["clues"][i]["query"]) for i in revealed)]


def best_query(case, pool, used=()):
    """Minimax cost to prove any route in pool. Returns worst cost and first clue."""
    traces = {r: execute(case, r) for r in pool}

    @lru_cache(None)
    def search(group, remaining):
        if len(group) <= 1:
            return 0, None
        best = (10**6, None)
        for i in remaining:
            clue = case["clues"][i]
            buckets = {}
            for r in group:
                buckets.setdefault(observe(traces[r], clue["query"]), []).append(r)
            if len(buckets) == 1:
                continue
            rest = tuple(j for j in remaining if j != i)
            cost = clue["cost"] + max(search(tuple(b), rest)[0] for b in buckets.values())
            if cost < best[0]:
                best = cost, i
        return best
    return search(tuple(pool), tuple(i for i in range(len(case["clues"])) if i not in used))


def initial(case):
    return {"case": case["id"], "version": 1, "events": []}


def play(case, save):
    if not isinstance(save, dict) or save.get("case") != case["id"] or type(save.get("version")) is not int or save["version"] != 1:
        raise GameError("卷宗案号或存档版本不匹配。")
    events = save.get("events")
    if not isinstance(events, list) or len(events) > 1500:
        raise GameError("操作记录格式错误或过长。")
    left, reveals, crossed, verdict = case["budget"], [], set(), None
    transcript = []
    truth = execute(case, case["truth"])
    hints = 0
    for e in events:
        if not isinstance(e, dict) or verdict is not None:
            raise GameError("结案后的调查记录无效。")
        kind = e.get("kind")
        if kind == "open":
            i = e.get("clue")
            if type(i) is not int or not 0 <= i < len(case["clues"]) or i in reveals:
                raise GameError("物证编号错误或已调取。")
            clue = case["clues"][i]
            if clue["cost"] > left:
                raise GameError("调查印章不足。")
            left -= clue["cost"]
            reveals.append(i)
            transcript.append(f'调取《{clue["name"]}》 · {finding(case, clue, truth)}（余 {left} 印）')
        elif kind == "mark":
            r = e.get("route")
            if r not in routes(case):
                raise GameError("标记的底稿编号无效。")
            if r in crossed:
                crossed.remove(r)
            else:
                crossed.add(r)
            transcript.append(("排除 " if r in crossed else "恢复 ") + r)
        elif kind == "hint":
            hints += 1
            pool = candidates(case, reveals)
            cost, i = best_query(case, pool, reveals)
            if i is None:
                msg = "这些物证已经足以锁定一份底稿。逐轮抄下三件物品的持有人，再填写结案书。"
            elif cost > left:
                msg = f'现余 {left} 印，保证区分所有剩余底稿至少需要 {cost} 印。可据现有记录排除部分方案，然后判断或重开。'
            else:
                msg = f'建议调取《{case["clues"][i]["name"]}》。先比较该记录在余下底稿中会出现哪些不同结果。'
            transcript.append("书记员提示 · " + msg)
        elif kind == "verdict":
            route, owners = e.get("route"), e.get("owners")
            if route not in routes(case) or not isinstance(owners, list) or len(owners) != len(case["items"]) or not all(type(n) is int and 0 <= n < len(case["people"]) for n in owners):
                raise GameError("请填写完整底稿与全部物件的归属。")
            verdict = {"won": route == case["truth"] and owners == truth[-1]["after"],
                       "route": route, "owners": owners, "correctRoute": case["truth"],
                       "correctOwners": truth[-1]["after"], "trace": truth}
            transcript.append("封卷 · " + ("判决成立" if verdict["won"] else "判决驳回"))
        else:
            raise GameError("未知操作。")
    return {"left": left, "reveals": {str(i): finding(case, case["clues"][i], truth) for i in reveals},
            "crossed": sorted(crossed), "hints": hints, "verdict": verdict, "transcript": transcript}
