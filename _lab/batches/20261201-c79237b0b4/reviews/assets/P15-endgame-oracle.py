import functools
import json
import pathlib
import random
import re
import subprocess
import tempfile

from collections import Counter

RING = tuple((side, index) for side in ('S', 'N') for index in range(1,8))
OTHER = {'S':'N','N':'S'}

def sow(board, who, pit):
    cells = dict(zip(RING, board))
    own = (who, pit)
    hand = cells[own]
    assert hand > 0
    cells[own] = 0
    path = [loc for loc in RING if loc != (OTHER[who], 7)]
    pos = path.index(own)
    for _ in range(hand):
        pos = (pos+1) % len(path)
        cells[path[pos]] += 1
    last, i = path[pos]
    if last == who and i < 7 and cells[last,i] == 1 and cells[OTHER[who],7-i]:
        cells[who,7] += cells.pop((OTHER[who],7-i)) + cells.pop((last,i))
        cells[OTHER[who],7-i] = cells[last,i] = 0
    next_player = who if (last,i) == (who,7) else OTHER[who]
    if any(sum(cells[side,j] for j in range(1,7))==0 for side in ('S','N')):
        for side in ('S','N'):
            for j in range(1,7):
                cells[side,7] += cells[side,j]
                cells[side,j] = 0
        next_player = None
    return tuple(cells[loc] for loc in RING), next_player

def legal(board, side):
    return [j for j in range(1,7) if board[RING.index((side,j))]]

@functools.lru_cache(None)
def best(board, side):
    if side is None:
        return board[6],board[13]
    outcomes=[best(*sow(board,side,j)) for j in legal(board,side)]
    return max(outcomes,key=lambda scores: scores[0 if side=='S' else 1])

def run():
    d=pathlib.Path(tempfile.mkdtemp(prefix='c792-p15-oracle-'))
    rng=random.Random(15162026)
    case_count=0
    line_count=0
    sides=Counter()
    avail=Counter()
    while case_count<26:
        initial=rng.choice(('S','N'))
        side=initial
        grid=((3,)*6+(0,))*2
        moves=[]
        while side and (sum(grid)-grid[6]-grid[13]>8 or len(legal(grid,side))<2):
            m=rng.choice(legal(grid,side))
            grid,side=sow(grid,side,m)
            moves.append(m)
        if side is None:
            continue
        case_count+=1
        avail[sum(grid)-grid[6]-grid[13]]+=1
        sides[side]+=1
        p=d/f'match-{case_count}.json'
        p.write_text(json.dumps(dict(format='cairn-pass/1',start='short',first={'S':'south','N':'north'}[initial],seat='both',level='scout',moves=moves,cursor=len(moves))))
        out=subprocess.check_output(['python3','-B','play.py','--endgame',str(p)],text=True)
        rows=re.findall(r'^Pit (\d)( \*)?: [^|]+\| South (\d+), North (\d+)\n  ([SN\d ]+)$',out,re.M)
        expected={m:best(*sow(grid,side,m)) for m in legal(grid,side)}
        assert set(expected)=={int(r[0]) for r in rows}
        i=0 if side=='S' else 1
        for number,star,s,n,pv in rows:
            scores=tuple(map(int,(s,n))); pit=int(number)
            assert expected[pit]==scores,(grid,side,number,scores,expected)
            assert bool(star)==(scores[i] == best(grid,side)[i])
            b,t=grid,side
            for j,step in enumerate(pv.split()):
                assert step[0]==t
                k=int(step[1:])
                if j==0:
                    assert k==pit
                else:
                    assert best(b,t)==best(*sow(b,t,k))
                b,t=sow(b,t,k)
            assert t is None and (b[6],b[13])==scores
            line_count+=1
        order=[int(row[2+i]) for row in rows]
        assert order==sorted(order,reverse=True)
    print('reachable CLI positions',case_count,'mover counts',dict(sides),'live seeds',dict(sorted(avail.items())),'all-pit results and optimal played-to-sweep continuations',line_count,'distinct oracle states',best.cache_info().currsize)
if __name__=='__main__':run()
