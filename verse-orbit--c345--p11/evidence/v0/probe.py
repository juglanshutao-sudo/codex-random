"""小规模首尾相接实验，保留当时的独立最小实现。"""
from itertools import permutations

def ring(edges):
    for route in permutations(edges):
        if all(a[-1] == b[0] for a, b in zip(route, route[1:] + route[:1])):
            return [" / ".join(route), " / ".join(e[::-1] for e in reversed(route))]
    return ["无闭环"]

for sample in [["潮托舟", "舟枕岸", "岸分潮"], ["潮托舟", "舟枕岸", "岸含月"]]:
    print("输入", " ".join(sample))
    print(*ring(sample), sep="\n")
