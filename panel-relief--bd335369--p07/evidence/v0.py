"""V0 小实验，两室主席均须到位。输入表、穷举、贪心都独立于 V1。"""
from itertools import permutations

old = {"A": "原席甲", "B": "原席乙"}
present = ["原席乙", "替补丙"]
legal = {"A": {"原席乙"}, "B": set(present)}
fixed = {r: j for r, j in old.items() if j in present}
direct = [j for j in present if j not in fixed.values() and j in legal["A"]]
print("A 席直接补缺候选", direct)
for a, b in permutations(present):
    print("完整安排", (a, b), "合法", a in legal["A"] and b in legal["B"])
assert not direct
assert [(a, b) for a, b in permutations(present) if a in legal["A"] and b in legal["B"]] == [tuple(present)]
