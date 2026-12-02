"""Vanilla siteswap as a periodic bijection of integer beats."""
from dataclasses import dataclass
from math import lcm
import re

SYMBOLS = "0123456789abcdef"


class ScoreError(ValueError):
    pass


@dataclass(frozen=True)
class Beat:
    time: int
    hand: str
    height: int
    prop: str
    previous: int | None
    due: int | None
    to_hand: str


def hand_at(t, first):
    return first if t % 2 == 0 else {"左": "右", "右": "左"}[first]


class Score:
    def __init__(self, text):
        text = text.strip()
        if not re.fullmatch(r"[0-9a-f]{1,64}", text):
            raise ScoreError("请输入 1–64 个紧凑符号，每拍一位，0–9 或 a–f（10–15）。")
        self.entered = text
        # Resolve redundant copies before assigning IDs, e.g. 33 and 3.
        self.word = next(text[:k] for k in range(1, len(text) + 1)
                         if text[:k] * (len(text) // k) == text)
        self.hs = tuple(SYMBOLS.index(c) for c in self.word)
        n = self.n = len(self.hs)
        targets = [[] for _ in self.hs]
        for i, h in enumerate(self.hs):
            targets[(i + h) % n].append(i)
        issues = []
        for r, group in enumerate(targets):
            if len(group) > 1:
                t = max(i + self.hs[i] for i in group)
                events = [f"拍 {t-self.hs[i]} 出 {self.hs[i]}" if self.hs[i] else
                          f"拍 {t} 规定空手" for i in group]
                issues.append(f"绝对拍 {t}（相位 {r}）冲突：" + "、".join(events))
        if issues:
            holes = ", ".join(str(i) for i, group in enumerate(targets) if not group)
            raise ScoreError("；".join(issues) + f"。无人供应的相位：{holes}。")
        self.prev_height = tuple(self.hs[group[0]] for group in targets)
        self.orbits = []
        self.phase = {}
        self.balls = 0
        self.hand_period = lcm(n, 2)
        self.full_period = self.hand_period
        for r, height in enumerate(self.hs):
            if height == 0 or r in self.phase:
                continue
            offsets = []
            t = r
            while True:
                offsets.append(t)
                t += self.hs[t % n]
                if t % n == r:
                    break
            wind = (t - r) // n
            for u in offsets:
                self.phase[u % n] = (u, wind, self.balls)
            self.orbits.append((tuple(u % n for u in offsets), wind, self.balls))
            self.balls += wind
            self.full_period = lcm(self.full_period, n * wind)

    def prop(self, t):
        if t % self.n not in self.phase:
            return ""
        base, wind, offset = self.phase[t % self.n]
        return chr(ord("A") + offset + (t - base) // self.n % wind)

    def beat(self, t, first="右"):
        r = t % self.n
        h = self.hs[r]
        return Beat(t, hand_at(t, first), h, self.prop(t),
                    t-self.prev_height[r] if h else None,
                    t+h if h else None, hand_at(t+h, first) if h else "")

    def ball_period(self, ball):
        """Return to this score phase with the same physical ball and hand."""
        for _, wind, offset in self.orbits:
            if len(ball) == 1 and offset <= ord(ball)-ord("A") < offset+wind:
                return lcm(self.n*wind, 2)
        if not self.balls:
            raise ScoreError("全空谱没有可跟练的球。")
        raise ScoreError(f"请选择此谱中的单个球号 A 至 {chr(ord('A')+self.balls-1)}。")

    def focus(self, ball, start, count, first="右"):
        """Segments touching the closed window, including both boundary handoffs."""
        self.ball_period(ball)
        # Every physical ball acts at least once in any max-height interval.
        # Start on its incoming segment, then visit only its own next actions.
        t = next(u for u in range(start-1, start-max(self.hs)-1, -1)
                 if self.prop(u) == ball)
        while t < start+count:
            beat = self.beat(t, first)
            yield beat
            t = beat.due


def action(h):
    if h == 0:
        return "空拍"
    if h == 1:
        return "快速递球"
    if h == 2:
        return "持球两拍"
    return "交叉抛" if h % 2 else "同手抛"
