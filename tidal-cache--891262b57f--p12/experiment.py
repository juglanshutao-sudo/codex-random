"""Rebuild the three coastal surveys and certify finite worst-case decision depth."""
from collections import deque
from functools import lru_cache
import json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOCKS = [6, 4, 33]
TITLES = ['白鹭沙嘴', '双汊浅湾', '沉钟群礁']
QUERIES = [(port, tide) for port in DOCKS for tide in range(3)]
def adjacent(i):
    for j in [i-6, i+6, i-1, i+1]:
        if 0 <= j < 36 and abs(i//6-j//6)+abs(i%6-j%6)==1:
            yield j
def survey(heights, port, tide):
    dist={port:0}
    queue=deque([port])
    while queue:
        i=queue.popleft()
        for j in adjacent(i):
            if heights[j]>=tide and j not in dist:
                dist[j]=dist[i]+1
                queue.append(j)
    return [((dist[i]+1)//2 if i in dist else -1) for i in range(36)]
def tree(sites, rows, allowed):
    @lru_cache(None)
    def solve(ids):
        if len(ids)<=1: return 0, None
        best=(99,None)
        for q in allowed:
            groups={}
            for i in ids: groups.setdefault(rows[q][i],[]).append(i)
            if len(groups)<2: continue
            cost=1+max(solve(tuple(group))[0] for group in groups.values())
            if cost<best[0]: best=(cost,q)
        return best
    return solve(tuple(sites))
def build():
    named=[]
    for seed in range(1,20001):
        rng=random.Random(seed)
        heights=rng.choices([-1,0,1,2],weights=[2,4,3,4],k=36)
        for i in DOCKS: heights[i]=2
        sites=[i for i,h in enumerate(heights) if h==2 and i not in DOCKS]
        if not 8<=len(sites)<=14: continue
        rows=[survey(heights,*q) for q in QUERIES]
        depth,first=tree(sites,rows,range(9))
        if depth != [2,3,3][len(named)]: continue
        single=[tree(sites,rows,range(t,9,3))[0] for t in range(3)]
        if min(single)<=depth: continue
        if not any(rows[q][s]==-1 for q in range(9) for s in sites): continue
        named.append(dict(name=TITLES[len(named)],generationSeed=seed,heights=heights,docks=DOCKS,
                          budget=depth,candidates=sites,singleTideDepth=single,firstQuery=first))
        if len(named)==3:return named
    raise RuntimeError('search budget exceeded')
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    boards=build()
    source='const SURVEYS = '+json.dumps(boards,ensure_ascii=False, separators=(',',':'))+';\nif (typeof module !== "undefined") module.exports = SURVEYS;\n'
    target=ROOT/'boards.js'
    if args.check:
        assert source==target.read_text()
    else:
        target.write_text(source)
    for b in boards:
        print(b['name'], 'generation seed',b['generationSeed'],'sites',len(b['candidates']),
              'all tides depth',b['budget'],'single tide depths',b['singleTideDepth'],'(99 = indistinguishable)')
