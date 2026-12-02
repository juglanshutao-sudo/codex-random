"""Cross-check the game's graph search with a factored die-distance/order DP."""
import itertools
import json
import subprocess
from collections import deque
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
js = """const e=require('./engine');
console.log(JSON.stringify(e.plates.map((p,i)=>({p,route:e.routes[i],budget:e.budget(i),
heads:e.trace(p,e.routes[i]), valid:e.validMoves(i,e.routes[i],true)}))))"""
levels = json.loads(subprocess.check_output(["node","-e",js],cwd=ROOT))
rings = ["".join(p) for p in itertools.permutations("AEMS")]
def adjust(ring, move):
    slots = {"R": (3,0,1,2), "L": (1,2,3,0), "X": (1,0,2,3)}[move]
    return "".join(ring[i] for i in slots)
distances = {}
for start in rings:
    distances[start] = {start:0}
    todo = deque([start])
    while todo:
        here = todo.popleft()
        for move in "RLX":
            nxt = adjust(here,move)
            if nxt not in distances[start]:
                distances[start][nxt] = distances[start][here]+1
                todo.append(nxt)
    assert len(distances[start]) == 24
def accepts(order,ring):
    return (order[0] in ("*",ring[0])) and (order[1] in ("*",ring[1]))
for i,level in enumerate(levels):
    p = level["p"]
    orders = p["orders"]
    heads = [[r for r in rings if accepts(o,r)] for o in orders]
    @cache
    def cost(ring,todo):
        if not todo:
            return 0
        return min(distances[ring][r]+1+cost(r,tuple(x for x in todo if x!=j))
                   for j in todo for r in heads[j])
    optimal = cost(p["start"],tuple(range(len(orders))))
    assert optimal == len(level["route"]) and optimal<=level["budget"]
    ring,filled = p["start"],set()
    for j,action in enumerate(level["route"],1):
        if isinstance(action,int):
            assert action not in filled and accepts(orders[action],ring)
            filled.add(action)
        else:
            ring = adjust(ring,action)
        assert level["heads"][j] == {"ring":ring,"mask":sum(1<<x for x in filled)}
    assert len(filled)==len(orders) and level["valid"]
    @cache
    def listed_order_cost(ring, next_row):
        if next_row==len(orders):
            return 0
        return min(distances[ring][r]+1+listed_order_cost(r,next_row+1) for r in heads[next_row])
    listed=listed_order_cost(p["start"],0)
    print(f"{i+1:02d} {p['title']:<18} optimum {optimal:2}   limit {level['budget']:2}   fixed-order {listed:2}   replay agrees")
print("All 24 ring arrangements reachable; all eight shortest routes independently certified.")
