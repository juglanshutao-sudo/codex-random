"""Independent row/column enumerator. Outcomes are bounded force-wins for Fern."""
from functools import lru_cache
from itertools import product
from pathlib import Path
import json

sq = tuple((r,c) for r,c in product(range(5),repeat=2) if (r+c)%2==0)
name = lambda p: 'ABCDE'[p[1]]+str(5-p[0])
flip = {'A':'F','F':'A'}
D = tuple(product((-1,1),repeat=2))

def expand(state,side):
    initial=dict(zip(sq,state))
    results=[]
    def walk(board,at,path,visited):
        end=True
        for dr,dc in D:
            mid=at[0]+dr,at[1]+dc
            dest=at[0]+2*dr,at[1]+2*dc
            if mid in visited or dest not in board or board[dest] or not board[mid].startswith(flip[side]):continue
            copy=board.copy()
            copy[dest]=copy[at]+copy[mid][0]
            copy[at]=''
            copy[mid]=copy[mid][1:]
            end=False
            walk(copy,dest,path+(dest,),visited|{mid})
        if end and visited: results.append((tuple(map(name,path)),tuple(board.values())))
    for p,col in initial.items():
        if col.startswith(side):walk(initial,p,(p,),set())
    if results:return results
    for p,col in initial.items():
        if not col.startswith(side):continue
        for dr,dc in D:
            dest=p[0]+dr,p[1]+dc
            if dest not in initial or initial[dest]:continue
            copy=initial.copy()
            copy[dest],copy[p]=col,''
            results.append(((name(p),name(dest)),tuple(copy.values())))
    return results

@lru_cache(maxsize=150000)
def force(state,side,plies):
    moves=expand(state,side)
    if not moves:return side=='A'
    if plies==0:return False
    tests=(force(pos,flip[side],plies-1) for _,pos in moves)
    return any(tests) if side=='F' else all(tests)

def check(puzzles):
    roots=[]
    for p in puzzles:
        state=tuple(p['setup'].get(name(i),'') for i in sq)
        moves=expand(state,'F')
        depth=p['plies']
        wins=[list(path) for path,pos in moves if force(pos,'A',depth-1)]
        assert wins and not force(state,'F',depth-1), p['name']
        roots.append(dict(name=p['name'],plies=depth,roots=sorted(list(m) for m,_ in moves),winning=sorted(wins),outcome='Fern immobilizes Amber'))
    return roots

if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    puzzles=json.loads((root/'studies.js').read_text().split('= ',1)[1].split(';')[0])
    print(json.dumps(check(puzzles),indent=2))
