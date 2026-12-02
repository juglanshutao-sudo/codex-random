"""Independent exact Fraction oracle. Enumerates combinations, then individual die outcomes."""
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
js = """const e=require('./engine');console.log(JSON.stringify(Array.from({length:512},(_,b)=>({
  points:e.outlook(b,'points'), finish:e.outlook(b,'finish'), legal:e.choices[b],
  topFinish:Array.from({length:13},(_,r)=>e.ranked(b,r,'finish')[0]||0)
}))));"""
observed = json.loads(subprocess.check_output(['node','-e',js],cwd=ROOT))
def mask(tiles):
    return sum(2**(v-1) for v in tiles)
# Each policy stores a pair (mean final score, probability of a zero-point finish).
points = {(): (Fraction(0),Fraction(1))}
finish = dict(points)
greedy = {(): Fraction(0)}
checked = different = 0
example = None
for size in range(1,10):
    for board in combinations(range(1,10),size):
        entry = observed[mask(board)]
        rolls = list(product(range(1,7),repeat=1 if sum(board)<=6 else 2))
        totals = [sum(faces) for faces in rolls]
        legal = {r: [] for r in range(1,13)}
        for k in range(1,len(board)+1):
            for move in combinations(board,k):
                if sum(move)<=12:
                    legal[sum(move)].append(move)
        after_points = {}
        after_finish = {}
        after_greedy = {}
        for total,moves in legal.items():
            assert set(entry['legal'][total]) == {mask(m) for m in moves}
            if moves:
                child = {m:tuple(n for n in board if n not in m) for m in moves}
                a=min(moves,key=lambda m:(points[child[m]][0],mask(m)))
                b=min(moves,key=lambda m:(-finish[child[m]][1],finish[child[m]][0],mask(m)))
                assert entry['legal'][total][0] == mask(a) and entry['topFinish'][total] == mask(b)
                after_points[total] = points[child[a]]
                after_finish[total] = finish[child[b]]
                after_greedy[total] = greedy[child[max(moves,key=lambda m:m[::-1])]]
                if total in totals and (points[child[a]][0] < points[child[b]][0] and
                                        finish[child[b]][1] > finish[child[a]][1]):
                    different += 1
                if board == (1,2,3,4,5,6) and total==12:
                    example=(a,points[child[a]],b,finish[child[b]])
            else:
                after_points[total] = after_finish[total] = (sum(board),0)
                after_greedy[total] = sum(board)
                assert entry['topFinish'][total]==0
            checked += 1
        def avg(values):
            return sum((Fraction(values[r]) for r in totals),Fraction())/len(rolls)
        for goal,policy,branches in [('points',points,after_points),('finish',finish,after_finish)]:
            score = avg({r:v[0] for r,v in branches.items()})
            chance = avg({r:v[1] for r,v in branches.items()})
            policy[board] = (score,chance)
            assert abs(float(score)-entry[goal]['score']) < 1e-12
            assert abs(float(chance)-entry[goal]['chance']) < 1e-12
        greedy[board]=avg(after_greedy)
full=tuple(range(1,10))
assert observed[0]['points']==observed[0]['finish']=={'score':0,'chance':1}
assert example[0]==(3,4,5) and example[2]==(1,5,6)
print(f'{checked} board/total pairs checked; all 512 states matched for both policies and both outcomes.')
print(f'Exact opening expected score: {points[full][0]} = {float(points[full][0]):.9f}')
print(f'Highest-shutter-first baseline: {float(greedy[full]):.9f}; expected benefit {float(greedy[full]-points[full][0]):.9f}.')
print(f'Score-first policy: {float(points[full][1])*100:.6f}% perfect rounds.')
print(f'Perfect-first policy: {finish[full][1]} = {float(finish[full][1])*100:.6f}% perfect rounds, {float(finish[full][0]):.9f} average points.')
print(f'{different} board/roll pairs admit a strict disagreement between the two objectives (possible roll totals only).')
for move,(score,chance) in [example[:2],example[2:]]:
    print(f'Open 1–6, roll 12: {move} -> {float(score):.6f} avg points, {float(chance)*100:.6f}% shut chance under its recommended policy.')
