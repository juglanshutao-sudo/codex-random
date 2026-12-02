"""Independent exact Fraction oracle. Enumerates combinations, then individual die outcomes."""
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
js = """const e=require('./engine');console.log(JSON.stringify({
  values:Array.from({length:512},(_,i)=>e.expected(i)),choices:e.choices
}));"""
engine = json.loads(subprocess.check_output(['node','-e',js],cwd=ROOT))
best = {(): Fraction(0)}
greedy = {(): Fraction(0)}
checked = 0
for size in range(1, 10):
    for board in combinations(range(1, 10), size):
        mask = sum(2**(v-1) for v in board)
        legal = {total: [] for total in range(1, 13)}
        for k in range(1, len(board) + 1):
            for move in combinations(board, k):
                if sum(move) <= 12:
                    legal[sum(move)].append(move)
        one = sum(board) <= 6
        future = {}
        simple = {}
        for total, moves in legal.items():
            observed = engine['choices'][mask][total]
            assert set(observed) == {sum(2**(v-1) for v in m) for m in moves}
            if moves:
                children = [tuple(v for v in board if v not in move) for move in moves]
                next_values = [best[c] for c in children]
                future[total] = min(next_values)
                # Prefer the highest shutter, then the next highest, and so on.
                i = max(range(len(moves)), key=lambda j: moves[j][::-1])
                simple[total] = greedy[children[i]]
                chosen = [v for v in board if observed[0] & (1 << (v-1))]
                assert best[tuple(v for v in board if v not in chosen)] == future[total]
            else:
                future[total] = simple[total] = sum(board)
            checked += 1
        rolls = list(product(range(1,7),repeat=1 if one else 2))
        best[board] = sum((Fraction(future[sum(r)]) for r in rolls),Fraction())/len(rolls)
        greedy[board] = sum((Fraction(simple[sum(r)]) for r in rolls),Fraction())/len(rolls)
        assert abs(float(best[board]) - engine['values'][mask]) < 1e-12
full = tuple(range(1,10))
print(f'{checked} board/total pairs checked; all 512 expectations (including zero) matched.')
assert engine['values'][0] == 0
print(f'Exact opening value: {best[full]} = {float(best[full]):.9f}')
print(f'Highest-shutter-first baseline: {float(greedy[full]):.9f}')
print(f'Expected benefit per round: {float(greedy[full]-best[full]):.9f} points')
