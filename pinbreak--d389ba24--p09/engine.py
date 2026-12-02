"""Kayles on a fixed-coordinate strip. X is standing; . is down."""
from functools import cache, reduce
from operator import xor
import re

MAX_WIDTH = 256


def board(text):
    if not isinstance(text, str) or not re.fullmatch(r"[X.]{1,256}", text):
        raise ValueError("棋盘需要 1–256 个 X 或 .")
    return text


@cache
def grundy(n):
    if not 0 <= n <= MAX_WIDTH:
        raise ValueError("列长超出范围")
    following = set()
    for count in (1, 2):
        remaining = n - count
        for left in range(remaining // 2 + 1):
            following.add(grundy(left) ^ grundy(remaining-left))
    value = 0
    while value in following:
        value += 1
    return value


def strips(state):
    return [(m.start()+1, len(m[0])) for m in re.finditer(r"X+", state)]


def value(state):
    return reduce(xor, (grundy(n) for _, n in strips(state)), 0)


def moves(state):
    total = value(state)
    for start, n in strips(state):
        outside = total ^ grundy(n)
        for left in range(n):
            for count in range(1, min(2, n-left)+1):
                yield start+left, count, outside ^ grundy(left) ^ grundy(n-left-count)


def apply(state, start, count):
    pos = start - 1 if type(start) is int else -1
    if (type(count) is not int or count not in (1, 2) or pos < 0
            or state[pos:pos+count] != "X"*count):
        raise ValueError("非法落子：请选择仍竖立的一钉或相邻两钉")
    return state[:pos] + "."*count + state[pos+count:]
