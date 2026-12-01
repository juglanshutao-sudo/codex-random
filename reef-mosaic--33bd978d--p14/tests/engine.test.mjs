import {test} from 'node:test';
import assert from 'node:assert/strict';
import {BOARDS,initial,place,legal,replay,pack,unpack,suggest} from '../engine.mjs';

// Independent per-face exit search, crossing geometric edges by examining shared vertex pairs.
function reachesSea(b,s,start) {
  const pending=[start],seen=new Set(pending);
  for(const i of pending){
    const vs=b.faces[i].verts;
    for(let j=0;j<vs.length;j++){
      const a=vs[j],c=vs[(j+1)%vs.length];
      const e=b.edges.find(e=>(e.a===a&&e.b===c)||(e.a===c&&e.b===a));
      if(s.walls[e.index]!==-1)continue;
      const neighbor=b.faces.findIndex((f,k)=>k!==i&&f.verts.includes(a)&&f.verts.includes(c));
      if(neighbor<0)return true;
      if(!seen.has(neighbor)){pending.push(neighbor);seen.add(neighbor);}
    }
  }
  return false;
}
for(const b of BOARDS)test(b.name+' · 48 legal histories, both starting sides',()=>{
  let multiple=false;
  for(let k=1;k<=48;k++){
    let s=initial(b,k%2),seed=k;
    while(!s.done){
      const opts=legal(b,s);
      assert.ok(opts.length);
      seed=(Math.imul(seed,1664525)+1013904223)>>>0;
      const edge=opts[seed%opts.length],prior=s;
      s=place(b,s,edge);
      assert.equal(prior.walls[edge],-1);assert.equal(s.turn,1-prior.turn);
      if(s.moves.at(-1).captured.length>1)multiple=true;
      for(const [i,owner] of s.owners.entries()){
        assert.equal(owner===-1,reachesSea(b,s,i));
        if(prior.owners[i]!==-1)assert.equal(prior.owners[i],owner);
      }
    }
    assert.equal(s.scores[0]+s.scores[1],b.total);
    for(const player of [0,1])assert.equal(s.scores[player],b.faces.reduce((sum,f,i)=>sum+(s.owners[i]===player?f.value:0),0));
    assert.deepEqual(unpack(pack(b,'duo',k%2,s)).state,s);
    assert.throws(()=>place(b,s,0));assert.equal(suggest(b,s),null);
  }
  assert.ok(multiple);
});
test('natural rocks, repeat moves, impossible replay, invalid metadata rejected',()=>{
  const b=BOARDS[0],s=initial(b),e=legal(b,s)[0],raw=pack(b,'solo',0,s);
  assert.throws(()=>place(b,s,b.edges.find(e=>e.rock).index));assert.throws(()=>replay(b,0,[e,e]));
  for(const invalid of [{moves:['2']},{moves:[999]},{first:2},{board:'?'},{mode:'?'},{format:2}])assert.throws(()=>unpack({...raw,...invalid}));
});
test('CPU shares legal choices and takes a multi-pool closure in a real match',()=>{
 const b=BOARDS[0];let s=initial(b),multiple=false;
 while(!s.done){const e=suggest(b,s);assert.ok(legal(b,s).includes(e));s=place(b,s,e);multiple||=s.moves.at(-1).captured.length>1;}
 assert.ok(multiple);
});

import {tracePool} from '../engine.mjs';
test('every historical route crosses open edges, including the move that cut a remote pool off',()=>{
  let checked=0,remote=false;
  for(const b of BOARDS){
    let s=initial(b,1);
    while(true){
      for(let i=0;i<b.sea;i++){
        const t=tracePool(b,1,s,i),before=t.turn===null?s:replay(b,1,s.moves.slice(0,t.turn-1).map(m=>m.edge));
        assert.equal(t.steps[0].from,i);assert.equal(t.steps.at(-1).to,b.sea);
        for(const [j,step] of t.steps.entries()){
          const edge=b.edges[step.edge];
          assert.equal(before.walls[step.edge],-1);
          assert.ok(edge.faces.includes(step.from));
          assert.ok(step.to===b.sea?edge.coast:edge.faces.includes(step.to));
          if(j)assert.equal(t.steps[j-1].to,step.from);
        }
        if(t.turn!==null){
          assert.ok(t.steps.some(step=>step.edge===t.cut));
          assert.ok(s.moves[t.turn-1].captured.includes(i));
          if(!b.edges[t.cut].faces.includes(i))remote=true;
        }
        checked++;
      }
      if(s.done)break;
      s=place(b,s,suggest(b,s));
    }
  }
  assert.ok(checked>200&&remote);
});
