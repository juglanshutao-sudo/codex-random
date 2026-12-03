"""Finite S5 public-announcement rehearsal. Standard library only."""
from collections import deque
from functools import lru_cache
import argparse
import json
from pathlib import Path
import sys


class ScriptError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise ScriptError(message)


def fields(obj, names, where):
    require(isinstance(obj, dict) and set(obj) == set(names.split()),
            f"{where} 需要字段 {names}")


def label(value, where):
    require(isinstance(value, str) and 1 <= len(value) <= 180
            and value.strip() == value and value.isprintable(), f"{where} 需要 1–180 字符的文字")
    return value


def sequence(value, lo, hi, where):
    require(isinstance(value, list) and lo <= len(value) <= hi, f"{where} 需要 {lo}–{hi} 项")
    return value


def labels(values, lo, hi, where):
    result = [label(x, where) for x in sequence(values, lo, hi, where)]
    require(len(set(result)) == len(result), f"{where} 名称重复")
    return result


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f"JSON 字段重复 {key}")
        obj[key] = value
    return obj


def load(path):
    with Path(path).open("rb") as f:
        data = f.read(512_001)
    require(len(data) <= 512_000, "剧本大于 512000 bytes")
    return Stage(json.loads(data.decode("utf8"), object_pairs_hook=unique_object))


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


class Stage:
    def __init__(self, obj):
        fields(obj, "title agents facts worlds actual rounds goal", "剧本")
        self.title = label(obj["title"], "title")
        self.agents = labels(obj["agents"], 1, 12, "agents")
        facts = labels(obj["facts"], 1, 64, "facts")
        self.atoms = dict.fromkeys(facts, 0)
        worlds = sequence(obj["worlds"], 1, 128, "worlds")
        self.ids = []
        self.classes = {a: {} for a in self.agents}
        self.observations = []
        for i, world in enumerate(worlds):
            fields(world, "id true see", f"world {i}")
            self.ids.append(label(world["id"], "world.id"))
            for fact in labels(world["true"], 0, len(facts), "world.true"):
                require(fact in self.atoms, f"未知事实 {fact}")
                self.atoms[fact] |= 1 << i
            obs = world["see"]
            require(isinstance(obs, dict) and set(obs) == set(self.agents), "see 必须覆盖每个角色")
            for agent in self.agents:
                key = label(obs[agent], "观察键")
                group = self.classes[agent]
                group[key] = group.get(key, 0) | (1 << i)
            self.observations.append(obs.copy())
        require(len(set(self.ids)) == len(self.ids), "世界名重复")
        require(obj["actual"] in self.ids, "actual 不是已列世界")
        self.actual = self.ids.index(obj["actual"])
        self.full = (1 << len(self.ids)) - 1
        self.goal = self.formula(obj["goal"])
        self.lines = []
        self.rounds = []
        used = set()
        for r, rnd in enumerate(sequence(obj["rounds"], 0, 40, "rounds")):
            fields(rnd, "name lines", f"round {r+1}")
            group = []
            for line in sequence(rnd["lines"], 1, 20, "round.lines"):
                fields(line, "id text says", "line")
                key = label(line["id"], "line.id")
                require(key not in used, f"台词名重复 {key}")
                used.add(key)
                group.append(len(self.lines))
                self.lines.append((r, key, label(line["text"], "台词"), self.formula(line["says"])))
            self.rounds.append((label(rnd["name"], "轮名"), group))
        require(len(self.lines) <= 80, "排练最多 80 句")
        self.truth = lru_cache(maxsize=8192)(self._truth)

    def formula(self, f, depth=0):
        require(depth <= 12, "公式嵌套超过 12 层")
        if isinstance(f, str):
            require(f in self.atoms, f"未知事实 {f}")
            return f
        sequence(f, 2, 17, "公式")
        op, *args = f
        require(isinstance(op, str), "公式运算符须为字符串")
        if op == "K":
            require(len(args) == 2 and args[0] in self.agents, "K 需要已知角色及一个公式")
            return (op, args[0], self.formula(args[1], depth + 1))
        require((op == "not" and len(args) == 1) or op in ("and", "or"),
                f"未知运算或参数数目错误 {op}")
        return (op, *(self.formula(a, depth + 1) for a in args))

    def _truth(self, f, model):
        if isinstance(f, str):
            return model & self.atoms[f]
        op = f[0]
        if op == "not":
            return model ^ self.truth(f[1], model)
        if op == "K":
            true = self.truth(f[2], model)
            result = 0
            for group in self.classes[f[1]].values():
                live = group & model
                if not (live & ~true):
                    result |= live
            return result
        result = model if op == "and" else 0
        for sub in f[1:]:
            true = self.truth(sub, model)
            result = result & true if op == "and" else result | true
        return result

    def names(self, model):
        return [self.ids[i] for i in bits(model)]

    def local(self, agent, i, model):
        return model & self.classes[agent][self.observations[i][agent]]

    def explain(self, f, model, i):
        value = bool(self.truth(f, model) & (1 << i))
        result = {"at": self.ids[i], "formula": f, "value": value}
        if isinstance(f, str):
            return result
        if f[0] == "K":
            accessible = self.local(f[1], i, model)
            result["observation"] = self.observations[i][f[1]]
            result["accessible"] = self.names(accessible)
            if not value:
                witness = next(bits(accessible & ~self.truth(f[2], model)))
                result["witness"] = self.explain(f[2], model, witness)
        elif f[0] == "not":
            result["reason"] = self.explain(f[1], model, i)
        else:
            # For a failed conjunction or true disjunction one child suffices.
            children = f[1:]
            if (f[0] == "and") != value:
                children = [next(s for s in children if bool(self.truth(s, model) & (1 << i)) == value)]
            result["reasons"] = [self.explain(s, model, i) for s in children]
        return result

    def scene(self, model):
        cards = {}
        for agent in self.agents:
            local = self.local(agent, self.actual, model)
            cards[agent] = {"observation": self.observations[self.actual][agent],
                            "possible": self.names(local)}
        return {"worlds": self.names(model), "cards": cards,
                "goal": self.explain(self.goal, model, self.actual)}

    def rehearse(self, omit=()):
        omitted = set(omit)
        require(not omitted.difference(line[1] for line in self.lines), "删句列表中有未知 ID")
        model = self.full
        out = {"title": self.title, "actual": self.ids[self.actual],
               "initial": self.scene(model), "rounds": [], "status": "complete"}
        first = 0 if out["initial"]["goal"]["value"] else None
        for r, (name, indices) in enumerate(self.rounds, 1):
            after = model
            cues = []
            for index in indices:
                _, key, words, formula = self.lines[index]
                if key in omitted:
                    continue
                allowed = self.truth(formula, model)
                after &= allowed
                cues.append({"id": key, "text": words, "honest": bool(allowed & (1 << self.actual)),
                             "permits": self.names(allowed)})
                if not cues[-1]["honest"]:
                    cues[-1]["evidence"] = self.explain(formula, model, self.actual)
            entry = {"round": r, "name": name, "lines": cues}
            out["rounds"].append(entry)
            if not (after & (1 << self.actual)):
                out["status"] = "dishonest"
                entry["rejected"] = [cue["id"] for cue in cues if not cue["honest"]]
                break
            entry["removed"] = self.names(model ^ after)
            model = after
            entry["after"] = self.scene(model)
            if first is None and entry["after"]["goal"]["value"]:
                first = r
        out["first_reveal"] = first
        return out

    def shortest(self, budget):
        require(type(budget) is int and 1 <= budget <= 100000, "预算须为 1–100000")
        require(len(self.lines) <= 20, "最短搜索限 20 句；更长的剧本可运行排练")
        # Each node ends at the last selected cue. Keep its round's entrance model,
        # since another simultaneous cue must still be interpreted at that entrance.
        queue = deque([(-1, self.full, self.full, ())])
        seen = {(-1, self.full, self.full)}
        explored = 0
        while queue and explored < budget:
            i, entrance, model, chosen = queue.popleft()
            explored += 1
            if self.truth(self.goal, model) & (1 << self.actual):
                return {"status": "shortest", "lines": [self.lines[j][1] for j in chosen],
                        "worlds": self.names(model), "explored": explored, "budget": budget}
            for j in range(i+1, len(self.lines)):
                group, _, _, formula = self.lines[j]
                before = entrance if i >= 0 and self.lines[i][0] == group else model
                allowed = self.truth(formula, before)
                after = model & allowed
                key = (j, before, after)
                if after & (1 << self.actual) and key not in seen:
                    seen.add(key)
                    queue.append((*key, (*chosen, j)))
        return {"status": "budget" if queue else "impossible", "budget": budget, "explored": explored}


def formula_text(f):
    if isinstance(f, str):
        return f
    if f[0] == "K":
        return f"K[{f[1]}]({formula_text(f[2])})"
    if f[0] == "not":
        return "¬" + formula_text(f[1])
    return "(" + (" ∧ " if f[0] == "and" else " ∨ ").join(map(formula_text, f[1:])) + ")"


def render_evidence(e, indent="    "):
    if "witness" in e:
        w = e["witness"]
        print(f"{indent}{e['at']} → {w['at']}  {e['formula'][1]} 所见同为「{e['observation']}」，"
              f"在 {w['at']}，{formula_text(w['formula'])} 为假")
        render_evidence(w, indent + "  ")
    for sub in e.get("reasons", []):
        render_evidence(sub, indent)
    if "reason" in e:
        render_evidence(e["reason"], indent)


def render_scene(scene):
    print(f"  在场（{len(scene['worlds'])}）  " + " · ".join(scene["worlds"]))
    for agent, card in scene["cards"].items():
        print(f"  {agent} 看见「{card['observation']}」，可能世界  " + " / ".join(card["possible"]))
    goal = scene["goal"]
    print("  目标", formula_text(goal["formula"]), "成立" if goal["value"] else "未成立")
    render_evidence(goal)


def main(argv=None):
    p = argparse.ArgumentParser(description="公共宣告剧场 · 在有限世界中排练对白")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, desc in [("run", "排练一遍，按轮查看角色卡与反例"), ("shortest", "从原剧本找最短诚实子序列")]:
        parser = sub.add_parser(name, help=desc)
        parser.add_argument("script", help="UTF-8 JSON 剧本路径")
        parser.add_argument("--json", action="store_true", help="完整机器可读记录")
        if name == "run":
            parser.add_argument("--omit", action="append", default=[], metavar="ID", help="略去一句，可重复")
        else:
            parser.add_argument("--budget", type=int, default=10000, help="最多出队的状态数")
    args = p.parse_args(argv)
    try:
        stage = load(args.script)
        out = stage.rehearse(args.omit) if args.cmd == "run" else stage.shortest(args.budget)
    except (OSError, ValueError, RecursionError) as e:
        p.exit(2, f"剧本错误  {e}\n")
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    elif args.cmd == "run":
        print(f"《{stage.title}》  真实世界 {stage.ids[stage.actual]}\n\n开场")
        render_scene(out["initial"])
        for rnd in out["rounds"]:
            print(f"\n第 {rnd['round']} 轮  {rnd['name']}")
            for cue in rnd["lines"]:
                print(f"  [{cue['id']}] {cue['text']}  " + ("✓" if cue["honest"] else "✗"))
                if "evidence" in cue:
                    render_evidence(cue["evidence"])
            if "rejected" in rnd:
                print("  停演。轮前真实世界不支持  " + ", ".join(rnd["rejected"]))
            else:
                print("  退场  " + (" · ".join(rnd["removed"]) or "无"))
                render_scene(rnd["after"])
        first = out["first_reveal"]
        print("\n首次达成目标  " + ("尚未达成" if first is None else "开场" if first == 0 else f"第 {first} 轮"))
    elif out["status"] == "shortest":
        print(f"最短 {len(out['lines'])} 句  " + (" → ".join(out["lines"]) or "（无需台词）"))
        print("最后在场  " + " · ".join(out["worlds"]))
        print(f"已检查 {out['explored']} 个状态")
    else:
        print(("预算耗尽，结论未决" if out["status"] == "budget" else "穷尽原句库，无解")
              + f"（检查 {out['explored']} 个状态）")
    return int(out["status"] == "dishonest")


if __name__ == "__main__":
    sys.exit(main())
