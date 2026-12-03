"""Compare the JS engine with independent coordinate enumeration."""
import json,random,subprocess
from pathlib import Path
from proof import coords,groups,moves,name
root=Path(__file__).resolve().parent
rng=random.Random(41266)
boards=[]
for _ in range(90):
    ids=rng.sample(range(64),rng.randrange(8,29)); cut=rng.randrange(2,len(ids)-1)
    b=[0]*64
    for i,n in enumerate(ids): b[n]=1 if i<cut else -1
    boards.append(b)
script="""
const L=require('./engine.js'), fs=require('fs');
const boards=JSON.parse(fs.readFileSync(0,'utf8'));
const oracle=boards.map(b=>[1,-1].map(c=>[L.moves(b,c).map(L.notation).sort(),L.groups(b,c).map(g=>g.map(L.square).sort().join(',')).sort()]));
const first=L.start('classic'), k=L.moves(first.board,1)[0], end=L.step(first,L.notation(k));
if(L.step(first,L.notation(k),[L.key(end),L.key(end)]).winner!==0) throw Error('no repetition draw');
for(const id of ['bridge','gift','double']){
  const d=require('./examples/'+id+'.json'), end=L.replay(d).at(-1);
  if(end.winner!==(id==='gift'?-1:1))throw Error('terminal rules');
  try{L.replay({...d,moves:[...d.moves,'pass']});throw Error('late move accepted');}catch(e){if(e.message==='late move accepted')throw e;}
}
try{L.step(first,'pass');throw Error('invalid pass accepted');}catch(e){if(e.message==='invalid pass accepted')throw e;}
const trapped=Array(64).fill(-1);trapped[0]=1;trapped[63]=1;
if(L.moves(trapped,1).length!==0 || L.step({board:trapped,side:1,winner:null},'pass').side!==-1) throw Error('pass');
console.log(JSON.stringify(oracle))
"""
js=json.loads(subprocess.run(["node","-e",script],input=json.dumps(boards),text=True,cwd=root,check=True,capture_output=True).stdout)
total=0
for board,pairs in zip(boards,js):
    for i,side in enumerate([1,-1]):
        own,op=({(n%8,n//8) for n,p in enumerate(board) if p==s} for s in [side,-side])
        expected=sorted('-'.join(m) for m in moves(own,op))
        assert expected==pairs[i][0]
        parts=sorted(','.join(sorted(map(name,g))) for g in groups(own))
        assert parts==pairs[i][1]
        total+=len(expected)
print(f'90 seeded positions, 180 sides, {total} legal actions and all component partitions agree with independent coordinate oracle.')
print('Three tactical outcomes, replay after terminal, legal/illegal pass, same-side threefold repetition: PASS.')
