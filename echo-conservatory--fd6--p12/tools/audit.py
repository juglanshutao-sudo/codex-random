"""Independent exhaustive chamber audit. Run from any working directory.

Reference fields use all-pairs Floyd-Warshall, flat cell IDs and rank ordering.
The reference does not call the game to generate moves, budgets, or outcomes.
"""
import csv
import json
from collections import defaultdict, deque
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
from ecology import State, resolve, solve, tick
from journal import ROOMS


def audit(data, room):
    grid = data['map']
    width = len(grid[0])
    ids = [r*width+c for r,row in enumerate(grid) for c,ch in enumerate(row) if ch != '#']
    bells = {ch:r*width+c for r,row in enumerate(grid) for c,ch in enumerate(row) if ch.isdigit()}
    strength = dict(zip(sorted(bells),data['range']))
    # Geometric neighbors in compass priority; check row boundaries explicitly.
    adj = {}
    for cell in ids:
        r,c = divmod(cell,width)
        adj[cell] = [y*width+x for y,x in [(r-1,c),(r,c+1),(r+1,c),(r,c-1)]
                     if 0 <= x < width and y*width+x in ids]
    dist = {a:{b:(0 if a==b else 1 if b in adj[a] else 999) for b in ids} for a in ids}
    for k in ids:
        for a in ids:
            for b in ids:
                dist[a][b] = min(dist[a][b], dist[a][k] + dist[k][b])
    def encode(tiles):
        return tuple(r*width+c for r,c in tiles)
    targets = encode(data['goals'])
    root = (*encode(data['start']), '', data['strikes'], data['beats'])
    frontier = deque([root])
    counts = {root:1}
    wins_by_depth = defaultdict(int)
    edges = quiet = jams = ties = 0
    while frontier:
        old = frontier.popleft()
        m,n,echo,left,remaining = old
        truth = ('restored' if (m,n)==targets else 'quiet' if remaining==0 or left==0 and not echo else 'open')
        coords = lambda cell: divmod(cell,width)
        live = State(coords(m),coords(n),echo,left,remaining)
        assert room.status(live) == truth
        if truth == 'restored':
            wins_by_depth[data['beats']-remaining] += counts[old]
            continue
        if truth == 'quiet':
            quiet += 1
            continue
        choices = ['wait'] + (list(bells) if left else [])
        assert set(choices) == set(room.actions(live))
        for move in choices:
            silent = move == 'wait'
            at = echo if silent else move
            radius = strength[at]-int(silent) if at else -1
            def choose(cell, sign):
                if not at or dist[bells[at]][cell] > radius:
                    return cell
                d = dist[bells[at]]
                # Include staying first: a creature only takes strict improvements.
                return min([cell,*adj[cell]], key=lambda dest: sign*d[dest])
            p,q = choose(m,1), choose(n,-1)
            blocked = p==q or (p,q)==(n,m)
            m2,n2 = (m,n) if blocked else (p,q)
            after = (m2,n2,'' if silent else at,left-int(not silent),remaining-1)
            event = tick(room,live,move)
            assert event.state == (coords(m2),coords(n2),*after[2:]), (room.name,old,move)
            assert (event.moth.wish,event.newt.wish) == (coords(p),coords(q))
            assert bool(event.conflict) == blocked
            assert resolve({'newt':event.newt,'moth':event.moth}) == (event.state[:2],event.conflict)
            if after not in counts:
                frontier.append(after)
                counts[after] = 0
            counts[after] += counts[old]
            edges += 1
            jams += int(blocked)
            ties += int('tie' in event.moth.reason or 'tie' in event.newt.reason)
    shortest = min(wins_by_depth)
    assert len(solve(room,room.initial)) == shortest
    return (data['id'],len(counts),edges,quiet,jams,ties,shortest,wins_by_depth[shortest])


if __name__ == '__main__':
    writer = csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow('room states transitions quiet_states jam_transitions tie_transitions shortest_beats shortest_tapes'.split())
    for data,room in zip(json.loads((BASE/'rooms.json').read_text()),ROOMS,strict=True):
        writer.writerow(audit(data,room))
