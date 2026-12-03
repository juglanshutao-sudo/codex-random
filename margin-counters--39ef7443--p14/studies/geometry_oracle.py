"""BFS over actual square positions and exact leaf sets, independent of Board rules code."""
from collections import defaultdict, deque
from itertools import combinations
from pathlib import Path
import csv
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from board import Board, replay
from reach import search


def explore(n, initial):
    def canonical(counters):
        return tuple(sorted(tuple(t) for t in counters))

    start = canonical(initial)
    queue = deque([start])
    visited = {start}
    witnessed = defaultdict(set)
    finals = 0
    while queue:
        state = queue.popleft()
        # Explicit rim order independently checks the terminal condition.
        rim = [(x,0) for x in range(n)] + [(n-1,y) for y in range(1,n)]
        cells = [(x,y) for x,y,mask in state]
        if len(set(cells)) == len(cells) and all(pos in rim for pos in cells):
            finals += 1
            for x,y,mask in state:
                for leaf in range(mask.bit_length()):
                    if mask & (1 << leaf):
                        witnessed[leaf].add(2**(x+y))
        successors = []
        for index,(x,y,mask) in enumerate(state):
            for a,b in ((x+1,y-1),(x-1,y+1)):
                if 0 <= a < n and 0 <= b < n:
                    successors.append(state[:index]+((a,b,mask),)+state[index+1:])
        for i,j in combinations(range(len(state)),2):
            x,y,left = state[i]
            a,b,right = state[j]
            if (x,y) != (a,b):
                continue
            rest = tuple(t for k,t in enumerate(state) if k not in (i,j))
            for u,v in ((x+1,y),(x,y+1)):
                if u<n and v<n:
                    successors.append(rest+((u,v,left|right),))
        for other in successors:
            key = canonical(other)
            if key not in visited:
                visited.add(key)
                queue.append(key)
    return len(visited), finals, witnessed


def run(stream):
    table=csv.writer(stream,lineterminator='\n')
    table.writerow(['a','b','side','prefix','geometric_states','canonical_states','queries','positive','negative'])
    totals = [0,0,0,0]
    cases = [(a,b,n,False) for n in (2,3) for a in range(1,4) for b in range(1,4)]
    cases += [(3,7,3,False),(3,7,3,True),(5,3,3,False),(7,7,3,True)]
    for a,b,n,partial in cases:
        game = Board(a,b,n)
        if partial:
            game.apply({'slide':'o0.1','to':[1,0]})
            game.apply({'carry':['o0.1','o1.0'],'to':[2,0]})
        ids = sorted(game.origins)
        # Only adapt the initial fixture. Successors and terminal membership use
        # a separate mask representation, square geometry and uncompressed BFS.
        initial = [(x,y,sum(1 << ids.index(o) for o in game.children(t))) for t,(x,y) in game.live.items()]
        states,finals,masks = explore(n,initial)
        yes = no = 0
        for i,origin in enumerate(ids):
            for k in range(2*n):  # also query a weight beyond the board
                weight = 2**k
                result = search(game,origin,weight)
                if weight in masks[i]:
                    assert result['status']=='reachable', (a,b,n,origin,weight)
                    final = replay(result['witness'])
                    assert origin in final.children(result['final_counter'])
                    assert sum(final.live[result['final_counter']])==k
                    assert final.state()=='canonical' and final.value()==a*b
                    assert final.steps[:len(game.steps)]==game.steps
                    yes += 1
                else:
                    assert result['status']=='unreachable' and result['all_destinations_known']
                    assert set(result['destinations_seen']) == masks[i]
                    no += 1
        table.writerow([a,b,n,len(game.steps),states,finals,yes+no,yes,no])
        for i,v in enumerate((states,finals,yes,no)):
            totals[i]+=v
    return totals


if __name__ == '__main__':
    s,f,y,n=run(sys.stdout)
    print(f'{s} geometric states; {f} canonical states; {y+n} queries, {y} positive and {n} exhaustive negative.', file=sys.stderr)
