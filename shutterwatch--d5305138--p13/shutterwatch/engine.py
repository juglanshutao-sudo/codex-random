"""Deterministic campaign simulation; all accepted mutations enter the action ledger."""
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import shlex

from .ai import Observation, decide, make_guard
from .content import CATALOG, mission
from .perception import (DIRS, MATERIALS, add, brightness, distance, in_cone, key,
                         line_of_sight, navigation, smoke_blocks, sound_field, tile)

STOCK = {"coin": 6, "cloth": 3, "smoke": 2, "wedge": 2}
PRICES = {"coin": 1, "cloth": 2, "smoke": 3, "wedge": 2}
ALIASES = {"n": "n", "north": "n", "up": "n", "k": "n",
           "e": "e", "east": "e", "right": "e", "l": "e",
           "s": "s", "south": "s", "down": "s", "j": "s",
           "w": "w", "west": "w", "left": "w", "h": "w"}


class GameError(ValueError):
    pass


@dataclass
class Reply:
    ok: bool
    text: str
    recorded: bool = False
    elapsed: int = 0


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def coord(p):
    return f"({p[0]},{p[1]})"


class Session:
    def __init__(self, seed=13, practice=None):
        if type(seed) is not int or not 0 <= seed <= 2**32-1:
            raise GameError("seed 须为 0–4294967295 的整数。")
        if practice is not None and (type(practice) is not int or not 0 <= practice <= 7):
            raise GameError("练习任务编号须为 0–7。")
        self.config = {"seed": seed, "practice": practice}
        self.campaign = {"stock": deepcopy(STOCK), "credits": 4, "support": 0,
                         "completed": [], "archive": [], "outcomes": [], "finished": False}
        self.world = None
        self.history = []

    def state_dict(self):
        return deepcopy({"config": self.config, "campaign": self.campaign, "world": self.world})

    def restore(self, state):
        self.config = deepcopy(state["config"])
        self.campaign = deepcopy(state["campaign"])
        self.world = deepcopy(state["world"])

    def digest(self):
        return hashlib.sha256(canonical(self.state_dict()).encode()).hexdigest()

    @property
    def active(self):
        return self.world is not None and self.world["status"] == "active"

    def available(self):
        if self.config["practice"] is not None:
            return list(range(len(CATALOG)))
        done = self.campaign["completed"]
        return [m["id"] for m in CATALOG if m["id"] not in done and all(p in done for p in m["requires"])]

    def start(self, number):
        if self.active:
            raise GameError("先完成任务，或回入口 retreat。restart 可重来本关。")
        if number not in self.available():
            raise GameError("该任务尚未解锁或已经完成；campaign 查看路线。单关重玩用 --practice N。")
        m = mission(number)
        seed = self.config["seed"] + number*101
        self.world = dict(mission=number, tick=0, status="active", reason="", player=list(m["start"]),
            stance="creep", inventory=deepcopy(self.campaign["stock"]),
            doors={key(d["pos"]): d for d in m["doors"]}, lights=m["lights"], circuits=m["circuits"],
            guards=[make_guard(g["id"], g["pos"], g["facing"], g["patrol"],
                               seed=0 if number == 0 else seed+i*7, pace=g["pace"], team=[o["id"] for o in m["guards"]])
                    for i, g in enumerate(m["guards"])],
            objects=m["objects"], flags=[], smoke=[], reports=[], log=[], sounds=[], heard_reports=[], memory={}, visible=[],
            known_doors={key(d["pos"]): d["open"] for d in m["doors"]}, peek=None,
            last_exposure="尚无目击证据。", last_action=None, deadline=m["deadline"],
            stats={"alerts": 0, "coins": 0, "steps": 0, "assignments": 0}, entry_campaign=deepcopy(self.campaign))
        self.say(m["brief"], "brief")
        self.say(m["hint"], "hint")
        self._visibility()

    def say(self, text, kind="event"):
        if self.world is not None:
            self.world["log"].append({"tick": self.world["tick"], "kind": kind, "text": text})
            self.world["log"] = self.world["log"][-24:]

    def definition(self):
        if self.world is None:
            raise GameError("当前在任务间。用 start N 或 next 出发。")
        return CATALOG[self.world["mission"]]

    def require_active(self):
        if not self.active:
            raise GameError("当前没有进行中的任务。用 campaign、next、start N 或 restart。")

    def weight(self):
        return sum(o["weight"] for o in self.world["objects"] if o["carried"]) if self.world else 0

    def goals_met(self):
        m = self.definition()
        return (sum(o["main"] and o["carried"] for o in self.world["objects"]) >= m["required"]
                and (not m.get("required_flag") or m["required_flag"] in self.world["flags"]))

    def lit(self, p):
        w = self.world
        return brightness(self.definition()["grid"], w["doors"], w["lights"], w["circuits"],
                          w["smoke"], p, w["tick"])

    def guard_sees(self, guard, p=None, stance=None):
        w = self.world
        p = tuple(w["player"] if p is None else p)
        stance = stance or w["stance"]
        light = self.lit(p)
        radius = 7 if light == 2 else 5 if light == 1 else {"creep": 2, "walk": 3, "run": 4}[stance]
        if tile(self.definition()["grid"], p) == "v":
            radius = 1
        return (in_cone(guard["pos"], guard["facing"], p, radius)
                and line_of_sight(self.definition()["grid"], w["doors"], guard["pos"], p)
                and not smoke_blocks(w["smoke"], guard["pos"], p, w["tick"]))

    def _visibility(self):
        w = self.world
        if w is None:
            return
        grid = self.definition()["grid"]
        origin = w["peek"] or w["player"]
        visible = []
        for y, row in enumerate(grid):
            for x in range(len(row)):
                p = (x, y)
                if (distance(origin, p) <= 9 and line_of_sight(grid, w["doors"], origin, p)
                    and (distance(origin, p) <= 1 or not smoke_blocks(w["smoke"], origin, p, w["tick"]))):
                    visible.append([x, y])
        w["visible"] = visible
        seen = {tuple(p) for p in visible}
        for k, d in w["doors"].items():
            if tuple(d["pos"]) in seen:
                w["known_doors"][k] = d["open"]
        for g in w["guards"]:
            if tuple(g["pos"]) in seen:
                w["memory"][g["id"]] = dict(pos=list(g["pos"]), facing=g["facing"], mode=g["mode"],
                    suspicion=g["suspicion"], seen=w["tick"], role=g["role"],
                    target=deepcopy(g["target"]) if g["mode"] != "patrol" else None)

    def _hear(self, origin, loudness, description, kind="sound"):
        w = self.world
        energy = sound_field(self.definition()["grid"], w["doors"], origin, loudness).get(tuple(w["player"]), 0)
        if energy > 0:
            event = {"pos": list(origin), "energy": energy, "text": description, "tick": w["tick"]}
            w["sounds"].append(event)
            w["sounds"] = w["sounds"][-8:]
            self.say(f"听见 {coord(origin)}：{description}（抵达强度 {energy}）。", kind)
            return True
        return False

    def _case_announcement(self, guard, role, description):
        """Only an actually audible historical statement enters player intel."""
        case = guard["case"]
        if case and self._hear(guard["pos"], 24, description, "report"):
            self.world["heard_reports"].append(dict(tick=self.world["tick"], speaker=guard["id"], role=role,
                anchor=list(case["anchor"]), evidence_tick=case["evidence_tick"], expires=case["expires"],
                post=deepcopy(guard["post"]), kind=case["kind"]))
            self.world["heard_reports"] = self.world["heard_reports"][-8:]

    def _advance(self, duration, noises=(), stance=None):
        w = self.world
        m = self.definition()
        w["peek"] = None
        if stance:
            w["stance"] = stance
        w["last_action"] = dict(duration=duration, noise=max((n["loudness"] for n in noises), default=0), stance=w["stance"])
        for offset in range(duration):
            if not self.active:
                break
            w["tick"] += 1
            tick = w["tick"]
            w["smoke"] = [s for s in w["smoke"] if s["until"] > tick]
            occupied = {tuple(w["player"])} | {tuple(g["pos"]) for g in w["guards"]}
            for d in w["doors"].values():
                if d.get("power") and not w["circuits"][d["power"]] and d["open"] and tuple(d["pos"]) not in occupied:
                    d["open"] = False
                    self._hear(d["pos"], 7, "断电卷门落下")
            if w["deadline"] is not None and tick >= w["deadline"]:
                if m["id"] == 5 and "emergency" in w["flags"]:
                    w["deadline"] = None
                    self.say("接应车已经驶离。机械解锁的货梯仍然可用。", "deadline")
                else:
                    self._finish("failed", "接应车驶离，撤离窗口关闭。" if m["id"] == 5 else "广播后的封锁抵达，所有出口关闭。")
                    break
            if w["deadline"] is not None and w["deadline"]-tick in (30, 10):
                self.say(f"期限还剩 {w['deadline']-tick} 拍；extract 需要一拍。", "deadline")
            active_noises = noises if offset == 0 else []
            fields = [(n, sound_field(m["grid"], w["doors"], n["pos"], n["loudness"])) for n in active_noises]
            due = [r for r in w["reports"] if r["deliver"] <= tick]
            w["reports"] = [r for r in w["reports"] if r["deliver"] > tick]
            self._visibility()
            player_visible = {tuple(p) for p in w["visible"]}
            starts = {g["id"]: tuple(g["pos"]) for g in w["guards"]}
            acoustic_doors = deepcopy(w["doors"])
            observations = {}
            amounts = {2: {"creep": 22, "walk": 30, "run": 40},
                       1: {"creep": 16, "walk": 24, "run": 32},
                       0: {"creep": 10, "walk": 18, "run": 26}}
            # Sample every guard before any guard moves or opens a door this tick.
            for g in w["guards"]:
                seen = self.guard_sees(g)
                heard = [dict(pos=list(n["pos"]), energy=f[starts[g["id"]]], kind=n.get("kind", "sound"))
                         for n, f in fields if f.get(starts[g["id"]], 0) >= 2]
                observations[g["id"]] = Observation(tuple(w["player"]) if seen else None,
                    amounts[self.lit(w["player"])][w["stance"]], heard,
                    [r for r in due if g["id"] in r["recipients"]], tuple(m["grid"]))
            for g in sorted(w["guards"], key=lambda guard: guard["id"]):
                old_mode = g["mode"]
                observed_facing = g["facing"]
                old_assignment = g["assignment_count"]
                old_role, old_post = g["role"], deepcopy(g["post"])
                observation = observations[g["id"]]
                seen = observation.seen is not None
                blocked = {pos for ident, pos in starts.items() if ident != g["id"]}
                # The callback captures geometry and occupied terrain only, never Session/player.
                nav = lambda a, b, grid=m["grid"], doors=w["doors"], occupied=blocked: navigation(grid, doors, b, a, occupied, guard=True)
                step, report = decide(g, observation, nav, tick)
                w["stats"]["assignments"] += g["assignment_count"]-old_assignment
                if g["role"] == "perimeter" and (old_role != g["role"] or old_post != g["post"] or old_assignment != g["assignment_count"]):
                    case = g["case"]
                    place = coord(g["post"]) if g["post"] else "就地"
                    self._case_announcement(g, "perimeter", f"{g['id']} 接应 {case['source']}：守外围 {place}；"
                        f"线索已 {tick-case['evidence_tick']} 拍，至 t{case['expires']} 失效")
                if seen:
                    w["last_exposure"] = (f"t{tick}：{g['id']} 朝 {observed_facing}，光照 {self.lit(w['player'])}/2，"
                                          f"看见 {coord(w['player'])}，疑心 {g['suspicion']}。")
                    if old_mode not in ("suspicious", "chase"):
                        self.say(f"{g['id']} 的视线落在你身上；{w['last_exposure']}", "sight")
                if g["mode"] == "chase" and old_mode != "chase":
                    w["stats"]["alerts"] += 1
                    self.say(f"{g['id']} 确认入侵，追向最后看见的位置！", "alarm")
                elif old_mode != g["mode"] and tuple(g["pos"]) in player_visible:
                    self.say(f"你看到 {g['id']}：{old_mode} → {g['mode']}。", "guard")
                if report:
                    voice = sound_field(m["grid"], acoustic_doors, starts[g["id"]], 24)
                    recipients = sorted(ident for ident, pos in starts.items() if ident != g["id"] and voice.get(pos, 0) >= 2)
                    if recipients:
                        report["recipients"] = recipients
                        w["reports"].append(report)
                    self._case_announcement(g, "investigator", f"{g['id']} 通报：我查 t{report['evidence_tick']} 的线索 "
                        f"{coord(report['target'])}，接报同伴两拍后守外围；至 t{report['expires']} 失效")
                if step:
                    d = w["doors"].get(key(step))
                    if d and not d["open"]:
                        if d["jam"] > 0:
                            d["jam"] -= 1
                            self._hear(d["pos"], 7, f"{g['id']} 推动被楔住的门（还需 {d['jam']} 次）")
                        else:
                            d["open"] = True
                            self._hear(d["pos"], 7, f"{g['id']} 打开门 {d['id']}")
                    elif tuple(step) not in {tuple(other["pos"]) for other in w["guards"] if other is not g}:
                        g["pos"] = list(step)
                        if list(step) == w["player"]:
                            self._finish("captured", f"{g['id']} 在 {coord(step)} 找到了你。最后的视线证据：{w['last_exposure']}")
                            break
                        self._hear(step, 6 if tile(m["grid"], step) == "=" else 4, f"{g['id']} 的脚步")
            self._visibility()

    def _finish(self, status, reason):
        if not self.active:
            return
        w, c, m = self.world, self.campaign, self.definition()
        w["status"], w["reason"] = status, reason
        c["stock"] = deepcopy(w["inventory"])
        optional = [o for o in w["objects"] if o["carried"] and not o["main"]]
        main = sum(o["carried"] and o["main"] for o in w["objects"])
        earned = 0
        if status == "won":
            if m["id"] not in c["completed"]:
                earned = sum(o["reward"] for o in optional) + max(0, main-m["required"])
                c["completed"] = sorted(c["completed"]+[m["id"]])
                c["credits"] += 2+earned
                c["support"] += earned
                c["archive"] += [o["name"] for o in w["objects"] if o["carried"]]
            if m["id"] == 7:
                c["finished"] = True
            self.say(m["ending"], "story")
            self.say(f"任务完成。公共支持 +{earned}；当前 {c['support']}。补给额度 {c['credits']}。", "result")
            self.say("campaign 查看解锁；next 或 start N 继续；hub 进入补给。", "hint")
        else:
            self.say(reason, "result")
            self.say("restart 恢复本关出发时的物资并重来；hub 保留已消耗物资返回任务间。", "hint")
        c["outcomes"].append(dict(mission=m["id"], result=status, ticks=w["tick"], main=main,
                                  optional=[o["id"] for o in optional], support=earned, alerts=w["stats"]["alerts"],
                                  assignments=w["stats"]["assignments"]))

    def _direction(self, word):
        if word not in ALIASES:
            raise GameError("方向用 n / e / s / w。")
        return ALIASES[word]

    def _noise(self, pos, loudness, kind="sound"):
        return [dict(pos=list(pos), loudness=loudness, kind=kind)] if loudness > 0 else []

    def _move(self, direction, stance):
        self.require_active()
        w, grid = self.world, self.definition()["grid"]
        q = add(w["player"], DIRS[self._direction(direction)])
        material = tile(grid, q)
        if material == "#":
            raise GameError("那是墙。没有消耗时间。")
        d = w["doors"].get(key(q))
        if d and not d["open"]:
            raise GameError(f"门 {d['id']} 关闭；相邻时 use {d['id']}。")
        if material == "v" and self.weight() >= 3:
            raise GameError("负重至少 3，无法钻入通风道；先放下重物或走检修门。")
        if any(g["pos"] == list(q) for g in w["guards"]):
            w["player"] = list(q)
            self._finish("captured", f"你在 {coord(q)} 与守卫迎面相撞。")
            return "迎面接触，被捕。"
        load = self.weight()//3 if self.weight() < 5 else 2
        duration = {"creep": 3, "walk": 2, "run": 1}[stance]+load
        noise = max(0, MATERIALS[material]["step"]+{"creep": -4, "walk": 0, "run": 5}[stance])+load*2
        w["player"] = list(q)
        w["stats"]["steps"] += 1
        self._advance(duration, self._noise(q, noise, "footstep"), stance)
        return f"{stance} 至 {coord(q)}：{duration} 拍，噪声 {noise}，{MATERIALS[material]['name']}。"

    def _near(self, entities, token=None):
        near = [o for o in entities if distance(o["pos"], self.world["player"]) <= 1]
        if token:
            # Explicit IDs take priority: a door called 'east' must not become a direction.
            if any(o["id"] == token for o in entities):
                near = [o for o in near if o["id"] == token]
            elif token in ALIASES:
                q = add(self.world["player"], DIRS[ALIASES[token]])
                near = [o for o in near if tuple(o["pos"]) == q]
            else:
                near = [o for o in near if o["id"] == token]
        if not near:
            raise GameError("身旁没有该对象。须站在对象上或四向相邻；inspect x y 查看 ID。")
        if len(near) != 1:
            raise GameError("有多个相邻对象，请指定 ID："+", ".join(o["id"] for o in near))
        return near[0]

    def _use(self, token=None):
        w, m = self.world, self.definition()
        targets = [dict(d, effect="door") for d in w["doors"].values()] + m["consoles"]
        targets += [dict(light, id=f"lamp{i}", effect="lamp", index=i) for i, light in enumerate(w["lights"])]
        target = self._near(targets, token)
        effect = target["effect"]
        if effect == "door":
            d = w["doors"][key(target["pos"])]
            if d.get("power") and not w["circuits"][d["power"]]:
                raise GameError("电动门没有供电。")
            if d["locked"]:
                raise GameError("检修门仍锁住。需要释放对应安全销。")
            if d["jam"] and not d["open"]:
                raise GameError("门被楔住，暂时无法打开。")
            occupied = [w["player"]]+[g["pos"] for g in w["guards"]]
            if d["open"] and d["pos"] in occupied:
                raise GameError("门槛有人，不能关门。先离开门格。")
            d["open"] = not d["open"]
            self._advance(1, self._noise(d["pos"], 4, "door"))
            return f"门 {d['id']} {'打开' if d['open'] else '关闭'}。"
        if effect in ("toggle", "lamp"):
            group = target["group"]
            w["circuits"][group] = not w["circuits"][group]
            occupied = [w["player"]]+[g["pos"] for g in w["guards"]]
            for d in w["doors"].values():
                if d.get("power") == group:
                    d["locked"] = not w["circuits"][group]
                    if d["locked"] and d["pos"] not in occupied:
                        d["open"] = False
            self._advance(1, self._noise(target["pos"], 3, "switch"))
            return f"电路 {group}：{'通电' if w['circuits'][group] else '断电'}。"
        marker = target.get("flag", target["id"])
        if marker in w["flags"]:
            raise GameError("这项操作已经完成。")
        if effect == "broadcast":
            if sum(f.startswith("copy-") for f in w["flags"]) < 2:
                raise GameError("必须先复制任意两个数据库。")
            if not w["circuits"].get(target["power"], False):
                raise GameError("公共传输台需要恢复供电。")
        self.say(f"开始 {target['name']}，需要 {target['cost']} 拍。", "work")
        self._advance(target["cost"], self._noise(target["pos"], 8 if effect == "broadcast" else 4, "work"))
        if self.active:
            w["flags"].append(marker)
            for d in w["doors"].values():
                if d.get("flag") == marker:
                    d["locked"] = False
            if effect == "broadcast":
                w["deadline"] = w["tick"]+120
                self.say("广播完成。封锁将在 120 拍后抵达。", "deadline")
            return f"完成：{target['name']}。"
        return f"{target['name']} 被中断。"

    def _exit_ready(self, exit_):
        w = self.world
        if exit_.get("power") and not w["circuits"].get(exit_["power"], False):
            return "需要供电"
        if exit_.get("flag") and exit_["flag"] not in w["flags"]:
            return "需要先完成 "+exit_["flag"]
        if exit_.get("support", 0) > self.campaign["support"]:
            return f"需要公共支持 {exit_['support']}"
        if w["tick"] < exit_.get("opens", 0):
            return f"第 {exit_['opens']} 拍才到达"
        if w["tick"] >= exit_.get("closes", 10**12):
            return "已经离开"
        if w["tick"]+1 >= exit_.get("closes", 10**12):
            return "extract 需一拍，已经来不及"
        if self.definition()["id"] == 7 and w["deadline"] is not None and w["tick"]+1 >= w["deadline"]:
            return "extract 需一拍，已经来不及"
        return ""

    def _apply(self, words):
        cmd, args = words[0], words[1:]
        if cmd in ("start", "next"):
            if (cmd == "start" and len(args) != 1) or (cmd == "next" and args):
                raise GameError("用 start N 或 next。")
            if cmd == "next" and not self.available():
                raise GameError("没有未完成的可用任务。campaign 查看战役。")
            number = int(args[0]) if cmd == "start" else self.available()[0]
            self.start(number)
            return f"进入 {number} · {self.definition()['title']}。"
        if cmd in ("restart", "retry"):
            if args or self.world is None:
                raise GameError("restart 需要一项当前任务，且不接受参数。")
            number = self.world["mission"]
            self.campaign = deepcopy(self.world["entry_campaign"])
            self.world = None
            self.start(number)
            return "恢复本关出发时的物资、奖励与时间，重新进入。"
        if cmd == "hub":
            if self.active or args:
                raise GameError("先完成或 retreat，再用 hub。")
            self.world = None
            return "回到任务间；campaign 查看任务，buy 购买补给。"
        if cmd == "buy":
            if self.active:
                raise GameError("补给只在任务间购买。")
            if not 1 <= len(args) <= 2 or args[0] not in PRICES:
                raise GameError("buy coin|cloth|smoke|wedge [数量]，价格 1/2/3/2。")
            item, count = args[0], int(args[1]) if len(args) == 2 else 1
            if not 1 <= count <= 20:
                raise GameError("购买数量须为 1–20。")
            price = count*PRICES[item]
            if self.campaign["credits"] < price:
                raise GameError("补给额度不足。")
            self.campaign["credits"] -= price
            self.campaign["stock"][item] += count
            return f"补给 {item} +{count}，花费 {price}。"

        self.require_active()
        w, m = self.world, self.definition()
        if cmd in ALIASES and not args:
            return self._move(cmd, w["stance"])
        if cmd in ("creep", "walk", "run", "move") and len(args) == 1:
            return self._move(args[0], w["stance"] if cmd == "move" else cmd)
        if cmd == "stance" and len(args) == 1 and args[0] in ("creep", "walk", "run"):
            w["stance"] = args[0]
            return "步态改为 "+args[0]+"；切换不消耗时间。"
        if cmd in ("wait", ".", "listen") and len(args) <= 1:
            count = int(args[0]) if args else 1
            if not 1 <= count <= 30 or (cmd == "listen" and args):
                raise GameError("wait 的拍数须为 1–30；listen 不接受参数。")
            self._advance(count)
            return f"静候 {count} 拍。"
        if cmd == "peek" and len(args) == 1:
            q = add(w["player"], DIRS[self._direction(args[0])])
            if tile(m["grid"], q) == "#":
                raise GameError("不能透过墙观察。")
            self._advance(1, self._noise(w["player"], 2 if key(q) in w["doors"] else 0, "peek"))
            if self.active:
                w["peek"] = list(q)
                self._visibility()
            return "探看一拍；身体位置未改变。下一次耗时动作收回视线。"
        if cmd == "use" and len(args) <= 1:
            return self._use(args[0] if args else None)
        if cmd == "take" and len(args) <= 1:
            target = self._near([o for o in w["objects"] if not o["carried"]], args[0] if args else None)
            target["carried"] = True
            self.say(target["text"], "document")
            self._advance(2+int(target["weight"] > 0), self._noise(target["pos"], 2, "paper"))
            return f"收起 {target['name']}；总负重 {self.weight()}。"
        if cmd == "drop" and len(args) == 1:
            target = next((o for o in w["objects"] if o["carried"] and o["id"] == args[0]), None)
            if target is None:
                raise GameError("没有携带该档案。inventory 查看 ID。")
            target["carried"], target["pos"] = False, list(w["player"])
            self._advance(1, self._noise(w["player"], 2, "paper"))
            return f"暂放 {target['name']} 于 {coord(target['pos'])}，可以再取回。"
        if cmd == "throw" and len(args) == 2:
            q = (int(args[0]), int(args[1]))
            if w["inventory"]["coin"] <= 0:
                raise GameError("没有硬币。")
            if (tile(m["grid"], q) == "#" or distance(w["player"], q) > 6
                or not line_of_sight(m["grid"], w["doors"], w["player"], q)
                or (key(q) in w["doors"] and not w["doors"][key(q)]["open"])):
                raise GameError("投掷目标须在 6 格内且无遮挡，不能投进墙或关闭的门。")
            w["inventory"]["coin"] -= 1
            w["stats"]["coins"] += 1
            self._advance(1, self._noise(q, 16, "coin"))
            return f"硬币落在 {coord(q)}；噪声 16。守卫只听见落点。"
        if cmd == "smoke" and not args:
            if w["inventory"]["smoke"] <= 0:
                raise GameError("没有烟雾。")
            w["inventory"]["smoke"] -= 1
            w["smoke"].append(dict(pos=list(w["player"]), radius=2, until=w["tick"]+9))
            self._advance(1, self._noise(w["player"], 3, "smoke"))
            return "烟雾遮断双方视线；部署后余下 8 拍，声音仍然传播。"
        if cmd in ("cover", "jam") and len(args) <= 1:
            resource = "cloth" if cmd == "cover" else "wedge"
            if w["inventory"][resource] <= 0:
                raise GameError("没有 "+resource+"。")
            if cmd == "cover":
                entities = [dict(light, id=f"lamp{i}", index=i) for i, light in enumerate(w["lights"])]
                target = self._near(entities, args[0] if args else None)
                lamp_ = w["lights"][target["index"]]
                if lamp_["covered"]:
                    raise GameError("这盏灯已遮盖。")
                lamp_["covered"] = True
                result = "遮盖这一盏灯；共享电路的其他设备仍然供电。"
            else:
                target = self._near(list(w["doors"].values()), args[0] if args else None)
                if target["open"] or target["jam"] or target["pos"] == w["player"]:
                    raise GameError("只能楔住关闭且没有人的门。")
                target["jam"] = 4
                result = "门楔就位。守卫需要四次推动，再花一次行动打开门。"
            w["inventory"][resource] -= 1
            self._advance(1, self._noise(target["pos"], 1, resource))
            return result
        if cmd in ("extract", "retreat") and not args:
            if cmd == "retreat" and w["player"] == m["start"]:
                self._advance(1)
                if self.active:
                    self._finish("retreated", "你从入口撤退；没有带回任务结果，已经使用的装备记入消耗。")
                return "撤退结束。"
            exit_ = next((e for e in m["exits"] if e["pos"] == w["player"]), None)
            if exit_ is None:
                raise GameError("须站在出口 E 上；goals 查看出口坐标与条件。")
            reason = self._exit_ready(exit_)
            if reason:
                raise GameError(reason+"。")
            if cmd == "extract" and not self.goals_met():
                raise GameError("主目标尚未完成。goals 查看条件；放弃可用 retreat。")
            self._advance(1)
            if self.active:
                self._finish("won" if cmd == "extract" else "retreated",
                             "证据已经离开这座楼。" if cmd == "extract" else "任务中止；已消耗装备保留。")
            return "成功撤离。" if cmd == "extract" else "撤退结束。"
        raise GameError("未知命令或参数格式不对。help 查看完整帮助；错误输入不耗时。")

    def command(self, text, record=True):
        before = self.state_dict()
        old_tick = self.world["tick"] if self.world else 0
        try:
            words = shlex.split(text.strip().lower())
            if not words:
                return Reply(True, "")
            result = self._apply(words)
        except (GameError, ValueError) as error:
            self.restore(before)
            message = str(error)
            if "invalid literal" in message:
                message = "该参数需要整数。help 查看命令格式。"
            return Reply(False, message)
        if self.world is not None:
            self.say(result, "action")
            self._visibility()
        changed = self.state_dict() != before
        if changed and record:
            self.history.append(dict(command=" ".join(words), digest=self.digest(), public=self.public_summary()))
        elapsed = max(0, self.world["tick"]-old_tick) if self.world and before["world"] and self.world["mission"] == before["world"]["mission"] else 0
        return Reply(True, result, changed and record, elapsed)

    def public_summary(self):
        c, w = self.campaign, self.world
        if w is None:
            return dict(screen="hub", available=self.available(), support=c["support"],
                        stock=deepcopy(c["stock"]), completed=list(c["completed"]))
        from .render import map_cells
        visible = {tuple(p) for p in w["visible"]}
        guards = [dict(id=g["id"], pos=list(g["pos"]), facing=g["facing"], mode=g["mode"], suspicion=g["suspicion"], role=g["role"])
                  for g in w["guards"] if tuple(g["pos"]) in visible]
        return dict(screen="mission", mission=w["mission"], tick=w["tick"], status=w["status"],
            player=list(w["player"]), stance=w["stance"], weight=self.weight(), visible_guards=guards,
            carried=[o["id"] for o in w["objects"] if o["carried"]], flags=list(w["flags"]),
            inventory=deepcopy(w["inventory"]), support=c["support"], credits=c["credits"], completed=list(c["completed"]),
            map=["".join(row) for row in map_cells(self)], remembered_guards=deepcopy(w["memory"]),
            known_doors=deepcopy(w["known_doors"]), heard_reports=deepcopy(w["heard_reports"]),
            deadline=w["deadline"], exposure=w["last_exposure"], events=deepcopy(w["log"][-5:]))

    def epilogue(self):
        support = self.campaign["support"]
        if support >= 7:
            text = "【许多人作证】原件、名字和录音同时出现。没有人可以独自宣布这座馆从未被需要。清空令被暂停，夜班工人也有了辩解的证据。"
        elif support >= 3:
            text = "【门外有人等你】主档案公开了。几位读者守在门外，接过你来不及解释的纸箱。馆会不会留下还未知，记忆已经不只保存在馆里。"
        else:
            text = "【一份没有删掉的副本】你救出了足够证明清空过程的记录。没有许多人知道这一夜，但一份副本已离开权力能够独自关掉的机器。"
        return text+f"\n公共支持 {support} · 完成 {len(self.campaign['completed'])}/8 · 带回档案 {len(self.campaign['archive'])}。"
