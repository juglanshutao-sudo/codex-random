import itertools, json, subprocess, sys
from pathlib import Path
from collections import Counter
n = 7
allp = tuple(itertools.permutations(range(n)))
background = {(0,2),(0,3),(1,0),(2,1),(3,4),(4,3),(5,6),(6,5),(4,0)}
def write(p,cells):
    Path(p).write_text("".join("".join("#" if (r,c) in cells else "." for c in range(n))+"\n" for r in range(n)))
def assignments(cells):
    return {p for p in allp if all((i,x) not in cells for i,x in enumerate(p))}
for old,new in [((3,2),(3,5)), ((3,2),(0,2)), ((3,2),(6,3))]:
    base = background - {old,new}
    before,after = base|{old},base|{new}
    write("edge-before",before)
    write("edge-after",after)
    reports=json.loads(subprocess.check_output([sys.executable,"rook.py","--hits","--move","--json","edge-before","edge-after"]))
    for rep,cells in zip(reports,(before,after)):
        hist=Counter(sum((i,x) in cells for i,x in enumerate(p)) for p in allp)
        assert rep["hit_counts"]==[hist[h] for h in range(n+1)]
    admissible=assignments(base)
    u={p for p in admissible if p[old[0]]==old[1]}
    v={p for p in admissible if p[new[0]]==new[1]}
    wanted=(len(u),len(v),len(u&v),len(u-v),len(v-u),len(u)-len(v))
    actual=tuple(reports[1]["move_from_first"][key] for key in ("using_released","using_newly_forbidden","using_both","gained","lost","delta"))
    assert wanted==actual
    print(old,new,actual)
