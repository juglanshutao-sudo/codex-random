"""Board rules and reproducible throw probabilities for the checkout drill."""
import hashlib
from collections import Counter
from dataclasses import dataclass

WHEEL = (20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5)
# Tie order is stable and favours large trebles and familiar halving doubles.
AIMS = tuple(f"T{i}" for i in range(20, 0, -1)) + tuple(
    f"D{i}" for i in (20, 16, 8, 4, 2, 1, 12, 18, 10, 14, 6, 19, 17, 15, 13, 11, 9, 7, 5, 3)
) + ("DB", "SB") + tuple(f"S{i}" for i in range(20, 0, -1))
HITS = {a: (int(a[1:]) * {"D": 2, "T": 3, "S": 1}[a[0]], a.startswith("D"))
        for a in AIMS if a not in ("DB", "SB")}
HITS.update(DB=(50, True), SB=(25, False), M=(0, False))


def baseline(aim, base):
    if base == "perfect":
        return {aim: 1}
    if aim in ("DB", "SB"):
        weights = Counter({"DB": 18 if aim == "DB" else 12, "SB": 42 if aim == "DB" else 48})
        weights.update({f"S{n}": 2 for n in WHEEL})
        return dict(weights)
    ring, n = aim[0], int(aim[1:])
    i = WHEEL.index(n)
    prev, nxt = WHEEL[i - 1], WHEEL[(i + 1) % 20]
    if ring == "S":
        return {aim: 78, f"S{prev}": 8, f"S{nxt}": 8, f"T{n}": 3, f"D{n}": 3}
    if ring == "T":
        return {aim: 36, f"S{n}": 48, f"T{prev}": 4, f"T{nxt}": 4,
                f"S{prev}": 4, f"S{nxt}": 4}
    return {aim: 40, f"S{n}": 28, "M": 22, f"D{prev}": 5, f"D{nxt}": 5}


class Model:
    def __init__(self, config):
        if not isinstance(config, dict) or set(config) - {"base", "overrides", "name"}:
            raise ValueError("profile must contain only base, overrides and optional name")
        base = config.get("base", "club")
        name = config.get("name", base)
        overrides = config.get("overrides", {})
        if base not in ("club", "perfect") or not isinstance(name, str) or not isinstance(overrides, dict):
            raise ValueError("use base 'club' or 'perfect' and an object of overrides")
        if set(overrides) - set(AIMS):
            raise ValueError("unknown aim in profile overrides")
        self.config = {"name": name, "base": base, "overrides": overrides}
        self.rows = {}
        for aim in AIMS:
            row = overrides.get(aim, baseline(aim, base))
            if not isinstance(row, dict) or not row or set(row) - HITS.keys():
                raise ValueError(f"{aim}: invalid or empty hit distribution")
            if any(type(x) is not int or not 1 <= x <= 1_000_000 for x in row.values()):
                raise ValueError(f"{aim}: weights must be integer counts between 1 and 1000000")
            self.rows[aim] = tuple(sorted(row.items()))

    def sample(self, aim, seed, index):
        row = self.rows[aim]
        total = sum(n for _, n in row)
        # Integer rejection sampling avoids modulo bias and is stable across Python versions.
        ceiling = (1 << 256) // total * total
        for attempt in range(1000):
            message = f"dartbook-v1/{seed}/{index}/{attempt}".encode("ascii")
            draw = int.from_bytes(hashlib.sha256(message).digest(), "big")
            if draw < ceiling:
                point = draw % total
                for hit, weight in row:
                    if point < weight:
                        return hit
                    point -= weight
        raise RuntimeError("unable to sample integer weight")


@dataclass(frozen=True)
class State:
    start: int
    left: int
    darts: int
    visits: int


def settle(state, hit):
    """Always return the post-throw scoreboard, also for terminal visits."""
    value, double = HITS[hit]
    left = state.left - value
    if left == 0 and double:
        return State(state.start, 0, state.darts - 1, state.visits), "CHECKOUT"
    bust = "overscore" if left < 0 else "leave one" if left == 1 else "zero without double" if left == 0 else ""
    if bust or state.darts == 1:
        score = state.start if bust else left
        return State(score, score, 3, state.visits - 1), "BUST: " + bust if bust else "visit closed"
    return State(state.start, left, state.darts - 1, state.visits), "continue"


def status(state):
    return "WON" if state.left == 0 else "LOST" if state.visits == 0 else "PLAYING"
