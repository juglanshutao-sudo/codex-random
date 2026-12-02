"""Rules of 铅字归盘. A state stores no derived inventory or score."""
from collections import Counter
from dataclasses import dataclass
from functools import cache
from itertools import combinations
from pathlib import Path
import hashlib
import json

SHIFTS = json.loads(Path(__file__).with_name("shifts.json").read_text(encoding="utf-8"))


@dataclass(frozen=True)
class Order:
    id: str
    text: str
    client: str
    opens: int
    closes: int
    fee: int


@dataclass(frozen=True)
class State:
    watch: int = 1
    forms: tuple = ()
    done: int = 0


class Shop:
    def __init__(self, key):
        self.key = key
        self.spec = SHIFTS[key]
        self.orders = tuple(Order(*row) for row in self.spec["orders"])
        self.by_id = {order.id: index for index, order in enumerate(self.orders)}
        self.stock = Counter(self.spec["supply"])
        self.last = self.spec["watches"]
        self.racks = self.spec["racks"]
        self.target = self.spec["target"]
        self.patterns = {}
        for order in self.orders:
            self.patterns.setdefault(order.text, order.id)
        # A standing form is identified by its type sequence, even for reprints.
        self.needs = {word: Counter(word) for word in self.patterns}
        serialized = json.dumps(self.spec, ensure_ascii=False, sort_keys=True)
        self.digest = hashlib.sha256(serialized.encode()).hexdigest()

    def earned(self, state):
        return sum(o.fee for i, o in enumerate(self.orders) if state.done & (1 << i))

    def net(self, state):
        return self.earned(state) - 2 * len(state.forms)

    def available(self, state):
        free = self.stock.copy()
        for word in state.forms:
            free.subtract(self.needs[word])
        return free

    def earliest(self, state, order):
        """Earliest possible printing watch if this one order has priority."""
        if order.text in state.forms:
            return max(state.watch, order.opens)
        free = self.available(state)
        # Each displaced forme costs exactly one watch. Try the smallest
        # releases first, checking both the rack and the exact type counts.
        for count in range(len(state.forms) + 1):
            if len(state.forms) - count >= self.racks:
                continue
            for released in combinations(state.forms, count):
                bag = free.copy()
                for word in released:
                    bag.update(self.needs[word])
                if self.needs[order.text] <= bag:
                    return max(order.opens, state.watch + count + 1)
        raise ValueError(f"总字盘无法排出「{order.text}」。")

    def opportunities(self, state):
        return {o.id for i, o in enumerate(self.orders)
                if not state.done & (1 << i) and state.watch <= o.closes
                and self.earliest(state, o) <= min(o.closes, self.last)}

    def actions(self, state):
        if state.watch > self.last:
            return
        free = self.available(state)
        ready = set()
        for i, order in enumerate(self.orders):
            if state.done & (1 << i) or state.watch > order.closes:
                continue
            if order.text in state.forms:
                if state.watch >= order.opens:
                    yield "print " + order.id
            elif order.text not in ready and len(state.forms) < self.racks:
                ready.add(order.text)
                if self.needs[order.text] <= free:
                    yield "set " + self.patterns[order.text]
        for word in state.forms:
            yield "strip " + self.patterns[word]
        yield "wait"

    def advance(self, state, action):
        """Apply one canonical, already validated action from actions()."""
        words = action.split()
        forms = list(state.forms)
        done = state.done
        if words[0] != "wait":
            index = self.by_id[words[1]]
            word = self.orders[index].text
            if words[0] == "set":
                forms.append(word)
                forms.sort()
            elif words[0] == "strip":
                forms.remove(word)
            elif words[0] == "print":
                done |= 1 << index
            else:
                raise ValueError("未知动作")
        return State(state.watch + 1, tuple(forms), done)

    def interpret(self, state, raw):
        tokens = raw.split()
        aliases = {"排": "set", "印": "print", "拆": "strip", "歇": "wait"}
        if not tokens:
            raise ValueError("请输入命令。例：排 A")
        op = aliases.get(tokens[0], tokens[0].lower())
        if state.watch > self.last:
            raise ValueError("已经收工。")
        if op == "wait" and len(tokens) == 1:
            return "wait"
        if op not in ("set", "print", "strip") or len(tokens) != 2:
            raise ValueError("用法：排 A / 印 A / 拆 A / 歇。输入 help 查规则。")
        ident = tokens[1].upper()
        if ident not in self.by_id:
            raise ValueError("订单号不存在。请使用单据上的字母编号。")
        index = self.by_id[ident]
        order = self.orders[index]
        text = order.text
        action = op + " " + (ident if op == "print" else self.patterns[text])
        if action in self.actions(state):
            return action
        if op == "strip":
            raise ValueError(f"版架没有「{text}」。")
        if op == "print":
            if state.done & (1 << index):
                raise ValueError(f"{ident} 已交付。")
            if state.watch > order.closes:
                raise ValueError(f"{ident} 已过截单时刻 {order.closes}。")
            earliest = self.earliest(state, order)
            if earliest > order.closes:
                raise ValueError(f"{ident} 已赶不上本单：最快第 {earliest} 刻，截单于第 {order.closes} 刻。")
            if state.watch < order.opens:
                raise ValueError(f"{ident} 第 {order.opens} 刻才收印件。")
            raise ValueError(f"请先排好「{text}」。")
        if text in state.forms:
            raise ValueError(f"架上已有「{text}」，可直接印同版订单。")
        if len(state.forms) >= self.racks:
            raise ValueError("版架已满。先拆一版腾架。")
        missing = self.needs[text] - self.available(state)
        if missing:
            raise ValueError("字盘缺 " + quantities(missing) + "。先拆占字的版。")
        raise ValueError(f"「{text}」的订单都已交付或截单。")

    def solver(self):
        @cache
        def search(state):
            if state.watch > self.last:
                return self.net(state), 0, None
            best = None
            chosen = None
            for action in self.actions(state):
                net, effort, _ = search(self.advance(state, action))
                value = net, effort - int(action != "wait")
                if best is None or value > best:
                    best, chosen = value, action
            return best[0], best[1], chosen
        return search

    def compare(self, state, planner):
        """Fix each possible move, then optimize over all remaining watches."""
        prior = self.opportunities(state)
        rows = []
        for move in self.actions(state):
            after = self.advance(state, move)
            reachable = self.opportunities(after)
            if move.startswith("print "):
                reachable.add(move.split()[1])
            lost = tuple(sorted(prior - reachable))
            score, _, action = planner(after)
            final = after
            while action is not None:
                final = self.advance(final, action)
                _, _, action = planner(final)
            gained = final.done & ~state.done
            delivered = tuple(o.id for i, o in enumerate(self.orders) if gained & (1 << i))
            rows.append((move, score, delivered, lost))
        return rows


def quantities(counter):
    return " ".join(f"{char}×{count}" for char, count in counter.items())


def describe(shop, action):
    op, *arg = action.split()
    if op == "wait":
        return "歇工"
    order = shop.orders[shop.by_id[arg[0]]]
    if op == "print":
        return f"交 {order.id}「{order.text}」给{order.client}，收 {order.fee} 分"
    return ("排" if op == "set" else "拆") + f"「{order.text}」"
