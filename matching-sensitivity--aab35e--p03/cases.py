"""Nested synthetic graph families; stable sorted adjacencies and seed."""
import random
from matching import Graph


def ordered_extras(n, m, family, seed):
    extras = [(i, j) for i in range(n) for j in range(m) if i != j]
    random.Random(seed).shuffle(extras)
    if family == "chain":
        extras.sort(key=lambda e: abs(e[0] - e[1]))
    elif family == "block":
        extras.sort(key=lambda e: e[0] // 3 != e[1] // 3)
    elif family != "random":
        raise ValueError("未知图族。")
    return extras


def nested(n, m, family, seed, added):
    extras = ordered_extras(n, m, family, seed)
    if not 0 <= added <= len(extras):
        raise ValueError("互训资格数超出范围。")
    diagonal = [(i, i) for i in range(min(n, m))]
    return Graph([f"员工 {i+1:02}" for i in range(n)], [f"岗位 {j+1:02}" for j in range(m)],
                 diagonal + extras[:added], diagonal)


def shift(added):
    workers = ["阿岚", "林越", "夏禾", "杨帆", "卓宁", "江游"]
    jobs = ["接收", "分拣", "检验", "包装", "复核", "交接"]
    diagonal = [(i, i) for i in range(6)]
    first = [(0, 1), (1, 2), (2, 0), (3, 4), (4, 3)]
    rest = [e for e in ordered_extras(6, 6, "random", 41) if e not in first]
    return Graph(workers, jobs, diagonal + (first + rest)[:added], diagonal)
