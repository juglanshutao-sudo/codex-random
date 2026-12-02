"""Independent exact oracle. Tuple coordinates, Python's lexicographic Dijkstra,
a fresh movement/occupancy implementation, and all states on one small gate yard.
"""
import heapq
import itertools
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = ((1,0),(-1,0),(0,-1),(0,1))
ROWS = ['#######','#....a#','#@!A..#','#.....#','#######']

def parse(rows):
    floor, goals, cargo, gates = set(), {}, {}, []
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            p = x, y
            if ch == '#': continue
            floor.add(p)
            if ch == '@': player = p
            if ch in 'ABC': cargo[ch] = p
            if ch in 'abc': goals[ch.upper()] = p
            if ch == '!': gates.append(p)
    order = sorted(cargo)
    return floor, tuple(goals[k] for k in order), gates, (player,tuple(cargo[k] for k in order),frozenset())

def edges(floor, gates, state):
    person, cargo, closed = state
    for dx, dy in STEPS:
        new = person[0] + dx, person[1] + dy
        if new not in floor or new in closed: continue
        moved = list(cargo)
        pushed = new in cargo
        if pushed:
            target = new[0]+dx, new[1]+dy
            if target not in floor or target in cargo or target in closed: continue
            moved[cargo.index(new)] = target
        previous_occupancy, now = {person, *cargo}, {new, *moved}
        emptied = {p for p in gates if p in previous_occupancy and p not in now}
        yield (new,tuple(moved),closed | emptied),int(pushed)

def solve(floor, goals, gates, initial):
    tick=itertools.count()
    front=[(0,0,next(tick),initial)]
    visited=set()
    while front:
        pushes,moves,_,state=heapq.heappop(front)
        if state in visited: continue
        visited.add(state)
        if state[1]==goals:return [pushes,moves]
        for successor,push in edges(floor,gates,state):
            if successor not in visited: heapq.heappush(front,(pushes+push,moves+1,next(tick),successor))
    return None

def main():
    floor,goals,gates,initial=parse(ROWS)
    stack=[initial];seen=set();cases=[];costs=[]
    for state in stack:
        if state in seen:continue
        seen.add(state)
        if state[1]!=goals:stack.extend(s for s,_ in edges(floor,gates,state) if s not in seen)
        player,cargo,closed=state
        number=lambda p:p[1]*len(ROWS[0])+p[0]
        cases.append(dict(player=number(player),boxes=[number(p) for p in cargo],closed=sum(1<<i for i,p in enumerate(gates) if p in closed)))
        costs.append(solve(floor,goals,gates,state))
    cmd="""const D=require('./engine'),p=JSON.parse(require('node:fs').readFileSync(0,'utf8')),b=D.parse(p.rows);
console.log(JSON.stringify(p.cases.map(s=>{const t=D.solve(b,s);return t.status==='solved'?[t.pushes,t.steps]:null})))"""
    ans=json.loads(subprocess.check_output(['node','-e',cmd],input=json.dumps(dict(rows=ROWS,cases=cases)).encode(),cwd=ROOT))
    assert ans==costs
    yard_rows=json.loads(subprocess.check_output(['node','-e',"console.log(JSON.stringify(require('./levels').map(l=>l.rows)))"],cwd=ROOT))
    campaign=json.loads(subprocess.check_output(['node','examples/demo.js'],cwd=ROOT))
    for i in [0,1,2,3,4,5,6,7]:
        f,go,ga,st=parse(yard_rows[i]); reference=solve(f,go,ga,st)
        assert reference==[campaign[i]['pushes'],campaign[i]['steps']],(i,reference)
        print('shift',i+1,'independent optimal (pushes, moves)',reference)
    print('All',len(cases),'reachable states matched;',sum(v is None for v in costs),'deadlocks; remaining',sum(v is not None for v in costs),'solvable.')
if __name__=='__main__':main()
