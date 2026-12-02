"""Compare admissible greedy packing to the chosen global objective."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from layout import break_lines, line_cost, profile

steps = [8, 4, 8, 16, 4, 2, 8, 8]
ps = [profile([[(t, False) for t in range(0,32,step)]], 32) for step in steps]
for w in (100,125,150,177):
    greedy, start, used = [], 0, 0
    for i,p in enumerate(ps):
        if used and used+p.minimum>w:
            greedy.append((start,i))
            start, used = i, 0
        used += p.minimum
    greedy.append((start,len(ps)))
    best = break_lines(ps,w)
    def energy(lines):
        return sum(line_cost(sum(p.ideal for p in ps[a:b]),w,b-a,b==len(ps),a==0)
                   for a,b in lines)
    print(f"width {w:3} mm | greedy {greedy} cost {energy(greedy):7.2f} | "
          f"DP {best} cost {energy(best):7.2f}")
    assert energy(best) <= energy(greedy)+1e-8
