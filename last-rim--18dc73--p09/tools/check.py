"""Independent 64-bit move generator. Compare full search trees against the JS engine."""
import functools
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def js(*args):
    return json.loads(subprocess.check_output(['node', *args], cwd=ROOT))
FULL = (1 << 64) - 1
A = 0x0101010101010101
H = A << 7
SHIFTS = ((-8, FULL), (-7, FULL ^ H), (1, FULL ^ H), (9, FULL ^ H),
          (8, FULL), (7, FULL ^ A), (-1, FULL ^ A), (-9, FULL ^ A))

def shift(bit, distance, mask):
    x = bit & mask
    return (x << distance) & FULL if distance > 0 else x >> -distance

def options(me, them):
    empty = FULL ^ (me | them)
    while empty:
        bit = empty & -empty
        empty ^= bit
        taken = 0
        for d, mask in SHIFTS:
            ray = shift(bit, d, mask)
            run = 0
            while ray & them:
                run |= ray
                ray = shift(ray, d, mask)
            if ray & me:
                taken |= run
        if taken:
            yield bit, taken

def play(me, them, bit, taken):
    return them ^ taken, me | bit | taken

def decode(board, side):
    return tuple(sum(1 << i for i, v in enumerate(board) if v == p)
                 for p in [side, 'W' if side == 'B' else 'B'])

def coord(bit):
    i = bit.bit_length() - 1
    return 'ABCDEFGH'[i % 8] + str(i // 8 + 1)

@functools.cache
def solve(me, them):
    scores = [-solve(*play(me, them, bit, taken)) for bit, taken in options(me, them)]
    if scores:
        return max(scores)
    if any(options(them, me)):
        return -solve(them, me)
    return me.bit_count() - them.bit_count()

def verify_tree(board, side, visited, states):
    key = side + board
    if key in visited:
        return
    visited.add(key)
    me, them = decode(board, side)
    outs = list(options(me, them))
    ranked = []
    enemy = 'W' if side == 'B' else 'B'
    for bit, taken in outs:
        nxt = play(me, them, bit, taken)
        ranked.append((coord(bit), -solve(*nxt), taken.bit_count()))
        child = ''.join(side if nxt[1] & (1 << i) else enemy if nxt[0] & (1 << i)
                        else '.' for i in range(64))
        verify_tree(child, enemy, visited, states)
    if not outs and any(options(them, me)):
        verify_tree(board, enemy, visited, states)
    assert sorted(ranked) == sorted(tuple(r) for r in states[key]), key

def main():
    states = js('tools/probe.cjs', '--states')
    probe = js('tools/probe.cjs')
    opening = '...........................WB......BW...........................'
    assert set(probe['standardOpening']) == {coord(bit) for bit, _ in options(*decode(opening,'B'))} == {'D3','C4','F5','E6'}
    visited=set()
    for chapter in probe['chapters']:
        me, them = decode(opening, 'B')
        for move in chapter['openingPath'].split():
            legal = {coord(bit):(bit,taken) for bit,taken in options(me,them)}
            if move == '--':
                assert not legal and any(options(them,me))
                me,them=them,me
            else:
                me,them=play(me,them,*legal[move])
        assert (me,them)==decode(chapter['board'],chapter['side'])
        verify_tree(chapter['board'], chapter['side'], visited, states)
    assert set(states)==visited
    short_end='B'*63+'.'
    assert solve(*decode(short_end,'B'))==63
    assert not list(options(*decode(short_end,'B'))) and not list(options(*decode(short_end,'W')))
    synthetic=list('.'*64)
    for delta in [-8,-7,1,9,8,7,-1,-9]:
        synthetic[27+delta]='W'
        synthetic[27+2*delta]='B'
    cross=''.join(synthetic)
    assert dict(options(*decode(cross,'B')))[1<<27].bit_count()==8
    edges=js('-e',"const E=require('./engine.js');const [cross,short]=process.argv.slice(1);let err;try{E.place(E.opening,'B',0)}catch(e){err=e.message;}console.log(JSON.stringify([E.captures(cross,'B',27).length,E.value(short,'B'),err]));",cross,short_end)
    assert edges==[8,63,'Illegal move']
    print(json.dumps({'status':'passed','independentlyMatchedStates':len(visited),'opening':probe['standardOpening'],
                      'legalOpeningPaths':3,'eightRayCapture':edges[0],'earlyTerminalDifferential':edges[1],
                      'invalidMove':edges[2],'rootBranches':[len(c['roots']) for c in probe['chapters']]},indent=2))
if __name__=='__main__':main()
