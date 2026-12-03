"""两节点反例。把对手的两个确定反应分别运行到第一处重复。"""
from itertools import product

colors = [2, 1]
responses = [[1], [0, 1]]

for next_by_node in product(*responses):
    path = []
    here = 0
    while here not in path:
        path.append(here)
        here = next_by_node[here]
    cycle = path[path.index(here):]
    peak = max(colors[v] for v in cycle)
    print(f"edges={next_by_node} prefix={path[:path.index(here)]} cycle={cycle} max={peak} winner={peak % 2}")
print("whole-SCC max:", max(colors), "expected false positive for player 0")
