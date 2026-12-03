"""Independently reconstruct the full reply census of the playable defense."""
import json,subprocess
from pathlib import Path
from proof import coords,groups,moves
root=Path(__file__).resolve().parent
black=set(map(coords,"e1 f1 g1 e2 c4 d5 e6 e7 e8".split()))
red=set(map(coords,"a3 c3 d3 e3 a4 e4 a5 b5 a6 c6 d6".split()))
def change(own,other,move):
    a,b=map(coords,move)
    return (own-{a})|{b},other-{b}
table={}
for candidate in moves(black,red):
    b,r=change(black,red,candidate)
    assert len(groups(b))>1 and len(groups(r))>1
    wins=[];responses=moves(r,b)
    for response in responses:
        second,first=change(r,b,response)
        if len(groups(second))==1:wins.append('-'.join(response))
    table['-'.join(candidate)]={'n':len(responses),'wins':sorted(wins)}
script="""
const L=require('./engine');
const s=L.start('defense');
const out=Object.fromEntries(L.replyTable(s,[L.key(s)]).map(r=>[r.move,{n:r.replies.length,wins:r.threats.map(t=>t.note).sort()}]));
const states=L.replay(require('./examples/full-game.json'));
if(states.length!==33||states[32].winner!==-1) throw Error('classic replay');
const initial=L.start('classic');
const first=L.step(initial,'b8-b6');
const firstKey=L.key(first);
const reply=L.moves(first.board,-1).map(L.notation)[0];
const second=L.step(first,reply);
const secondKey=L.key(second);
let row=L.replyTable(initial,[L.key(initial),firstKey,firstKey]).find(r=>r.move==='b8-b6');
if(row.first.winner!==0 || row.replies.length) throw Error('first-ply repeated position');
row=L.replyTable(initial,[L.key(initial),secondKey,secondKey]).find(r=>r.move==='b8-b6');
if(row.replies.find(r=>r.note===reply).end.winner!==0) throw Error('second-ply repeated position');
console.log(JSON.stringify(out));
"""
actual=json.loads(subprocess.check_output(['node','-e',script],cwd=root,text=True))
assert actual==table
survivors=sorted(k for k,v in table.items() if not v['wins'])
assert survivors==['d5-a2','d5-g8','e6-f5']
assert table['e1-f2']['wins']==['a5-d5']
print(f'{len(table)} candidates; {sum(r["n"] for r in table.values())} legal second plies individually reconciled; 25 candidates allow one or more red wins.')
print('Defenses:',', '.join(survivors),'. e1-f2 permits only a5-d5 to win immediately.')
print('Existing standard-game replay still ends at 32 plies, coral wins.')
print('Injected prior occurrences produce a draw at the correct first or second simulated ply.')
