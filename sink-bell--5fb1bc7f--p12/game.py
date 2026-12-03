"""Deterministic sink-bell rules. The sink, S, never fires."""
import hashlib
import json
from collections import deque
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class Invalid(ValueError):
    pass


def check(ok, reason):
    if not ok:
        raise Invalid(reason)


def read_book(path=ROOT / "levels.json"):
    rows = json.loads(Path(path).read_text(encoding="utf8"))
    check(isinstance(rows, list) and 0 < len(rows) <= 24, "关卡数量应为 1–24")
    book = {}
    for row in rows:
        level = Level(row)
        check(level.id not in book, "关卡编号重复")
        book[level.id] = level
    return book


class Level:
    def __init__(self, row):
        check(isinstance(row, dict), "关卡须为对象")
        required = {"id", "title", "subtitle", "lesson", "sites", "edges", "initial",
                    "goal", "bag", "score", "positions", "sink", "burn_gate"}
        check(required <= row.keys(), "关卡字段不全")
        self.row = row
        for field in ("id", "title", "subtitle", "lesson"):
            check(isinstance(row[field], str) and row[field], f"{field} 需为非空文本")
        self.id = row["id"]
        names = row["sites"]
        check(isinstance(names, list) and 2 <= len(names) <= 8 and
              all(isinstance(s, str) and len(s) == 1 and s in "ABCDEFGH" for s in names)
              and len(set(names)) == len(names), "站点使用 2–8 个不同的 A–H 字母")
        self.sites = tuple(names)
        self.neighbors = [[] for _ in names]
        graph = {k: set() for k in [*names, "S"]}
        check(isinstance(row["edges"], list), "边表错误")
        for edge in row["edges"]:
            check(isinstance(edge, list) and len(edge) == 2 and
                  all(isinstance(v, str) and v in graph for v in edge), "边端点错误")
            u, v = edge
            check(u != v and v not in graph[u], "禁止自环和重复边")
            graph[u].add(v)
            graph[v].add(u)
            for a, b in ((u, v), (v, u)):
                if a != "S":
                    self.neighbors[names.index(a)].append(-1 if b == "S" else names.index(b))
        seen, todo = {"S"}, ["S"]
        while todo:
            for v in graph[todo.pop()] - seen:
                seen.add(v)
                todo.append(v)
        check(len(seen) == len(graph), "每站必须连通汇点")
        self.deg = tuple(map(len, self.neighbors))
        for field in ("initial", "goal", "bag"):
            items = row[field]
            check(isinstance(items, list) and len(items) == len(names)
                  and all(type(x) is int and x >= 0 for x in items), f"{field} 长度或数值错误")
            if field != "bag":
                check(all(x < d for x, d in zip(items, self.deg)), f"{field} 需要稳定局面")
        self.initial, self.goal, self.bag = (tuple(row[k]) for k in ("initial", "goal", "bag"))
        score = row["score"]
        check(isinstance(score, list) and 1 <= len(score) <= 9 and
              all(type(x) is int and x >= 0 for x in score), "铃谱长度应为 1–9")
        check(len(score) <= sum(self.bag) <= 12, "筹码总量不足或超过 12")
        self.score = tuple(score)
        check(isinstance(row["positions"], list) and len(row["positions"]) == len(names),
              "站点坐标数量错误")
        for pos in [*row["positions"], row["sink"]]:
            check(isinstance(pos, list) and len(pos) == 2 and
                  all(type(v) in (int, float) for v in pos)
                  and 8 <= pos[0] <= 92 and 12 <= pos[1] <= 84, "坐标越界")
        check(type(row["burn_gate"]) is bool, "烧灼门须为布尔值")
        self.burn_gate = row["burn_gate"]
        rule_fields = ("sites", "edges", "initial", "goal", "bag", "score", "burn_gate")
        rule_data = json.dumps([row[k] for k in rule_fields], separators=(",", ":"))
        self.signature = hashlib.sha256(rule_data.encode()).hexdigest()[:20]

    def stabilize(self, previous, site, reverse=False):
        chips = list(previous)
        chips[site] += 1
        pending = deque([site])
        fires, loss, trace = [0] * len(chips), 0, []
        while pending:
            u = pending.pop() if reverse else pending.popleft()
            degree = self.deg[u]
            if chips[u] < degree:
                continue
            chips[u] -= degree
            fires[u] += 1
            trace.append(self.sites[u])
            for v in self.neighbors[u]:
                if v == -1:
                    loss += 1
                else:
                    chips[v] += 1
                    if chips[v] >= self.deg[v]:
                        pending.append(v)
            if chips[u] >= degree:
                pending.append(u)
        return tuple(chips), loss, tuple(fires), trace

    def burning(self, chips):
        remaining, layers = set(range(len(chips))), []
        while remaining:
            layer = sorted(u for u in remaining
                           if chips[u] >= sum(v in remaining for v in self.neighbors[u]))
            if not layer:
                break
            layers.append([self.sites[u] for u in layer])
            remaining.difference_update(layer)
        return {"recurrent": not remaining, "layers": layers}

    def state(self, moves):
        check(isinstance(moves, list) and len(moves) <= len(self.score), "投币记录过长或格式不正确")
        chips, bag = self.initial, list(self.bag)
        turns, status, reason = [], "playing", ""
        for index, letter in enumerate(moves):
            check(status == "playing", "终局后还有投币")
            check(isinstance(letter, str) and letter in self.sites, "未知投币站")
            u = self.sites.index(letter)
            check(bag[u] > 0, "本站筹码已用尽")
            bag[u] -= 1
            chips, loss, fires, trace = self.stabilize(chips, u)
            turns.append(dict(site=letter, loss=loss, fires=fires, trace=trace, board=chips))
            if loss != self.score[index]:
                status, reason = "lost", f"第 {index+1} 拍需 {self.score[index]}，实收 {loss}。"
            elif index + 1 == len(self.score):
                if chips != self.goal:
                    status, reason = "lost", "铃谱正确，终局的站点存量与目标不同。"
                elif self.burn_gate and not self.burning(chips)["recurrent"]:
                    status, reason = "lost", "终局未通过烧灼门。"
                else:
                    status, reason = "won", "每拍与终局均已合谱。"
        return dict(board=chips, bag=bag, turns=turns, status=status, reason=reason,
                    burning=self.burning(chips), degree=self.deg)

    def completions(self, moves):
        """BFS of legal prefixes, including resource and score constraints."""
        first = self.state(moves)
        queue = deque([(moves, first)])
        wins, explored = [], 0
        while queue:
            prefix, state = queue.popleft()
            explored += 1
            if state["status"] == "won":
                wins.append("".join(prefix))
            if state["status"] == "playing":
                for letter, stock in zip(self.sites, state["bag"]):
                    if stock:
                        path = [*prefix, letter]
                        queue.append((path, self.state(path)))
        return wins, explored

    def hint(self, moves):
        """Memoize converging prefixes, counting complete solutions without listing them."""
        state = self.state(moves)

        @lru_cache(maxsize=None)
        def solve(chips, bag, beat):
            if beat == len(self.score):
                won = chips == self.goal and (not self.burn_gate or self.burning(chips)["recurrent"])
                return int(won), ()
            count, choices = 0, []
            for site, stock in enumerate(bag):
                if not stock:
                    continue
                new, loss, _, _ = self.stabilize(chips, site)
                if loss != self.score[beat]:
                    continue
                rest = list(bag)
                rest[site] -= 1
                ways, _ = solve(new, tuple(rest), beat + 1)
                if ways:
                    count += ways
                    choices.append(self.sites[site])
            return count, tuple(choices)

        if state["status"] == "lost":
            return {"count": 0, "next": [], "explored": 0}
        count, choices = solve(state["board"], tuple(state["bag"]), len(moves))
        return {"count": count, "next": choices, "explored": solve.cache_info().currsize}

    def pack(self, moves):
        self.state(moves)
        return {"format": "sink-bell/1", "level": self.id, "rules": self.signature, "moves": moves}


def load_tape(book, raw):
    check(isinstance(raw, dict) and raw.get("format") == "sink-bell/1", "无法识别的存档格式")
    key = raw.get("level")
    check(isinstance(key, str) and key in book, "存档关卡不存在")
    level = book[key]
    check(raw.get("rules") == level.signature, "存档规则指纹与当前关卡不符")
    state = level.state(raw.get("moves"))
    return level, state
