const assert=require('node:assert/strict');
const P=require('../core');
const fixture=require('../examples/split-pockets.patch.json');
const retry=P.propose(fixture,true);
assert.deepEqual(retry.moves.map(m=>m.start),[5,1]);
assert.deepEqual(P.inspect(retry.project),{issues:[],pending:[]});
assert.equal(fixture.entries[0].start,null);
function project(gaps,jobs){
  let addr=1;
  const entries=jobs.map((size,i)=>({...fixture.entries[0],id:'F'+i,size}));
  for(const size of gaps){
    addr+=size;
    entries.push({...fixture.entries[2],id:'B'+addr,start:addr++});
  }
  entries.push({...fixture.entries[3],start:addr,size:513-addr});
  return {...fixture,entries};
}
// Separate occupancy oracle: try every possible starting address in a tiny window.
function exists(entries,width){
  const bits=Array(width).fill(0);
  for(const e of entries.filter(e=>e.fixed)){
    for(let i=e.start-1;i<Math.min(width,P.end(e));i++)bits[i]=1;
  }
  const jobs=entries.filter(e=>!e.fixed);
  function go(j){
    if(j===jobs.length)return true;
    const size=jobs[j].size;
    for(let i=0;i+size<=width;i++){
      if(bits.slice(i,i+size).some(Boolean))continue;
      bits.fill(1,i,i+size);if(go(j+1))return true;bits.fill(0,i,i+size);
    }
    return false;
  }
  return go(0);
}
let checked=0;
for(let a=1;a<=5;a++)for(let b=1;b<=5;b++)for(let x=1;x<=4;x++)for(let y=1;y<=4;y++){
  const q=project([a,b],[x,y,2]);
  const before=JSON.stringify(q);
  const possible=exists(q.entries,a+b+1);
  if(possible)assert.deepEqual(P.inspect(P.propose(q,true).project),{issues:[],pending:[]});
  else assert.throws(()=>P.propose(q,true),/No arrangement/);
  assert.equal(JSON.stringify(q),before);checked++;
}
const branch=project([4,5],[3,2,2,2]);
assert.deepEqual(P.propose(branch,true).moves.map(m=>m.start),[6,1,3,9]);
console.log('PASS '+checked+' fragmented cases vs exhaustive starting-address oracle; descending first-fit dead end recovered.');

const hard=project([22,14,17,20,19,20,15,16],[6,5,11,5,4,8,5,9,11,4,9,6,4,11,7,6,7,4,7,8,4,2]);
hard.universes=2;
hard.entries.unshift({...fixture.entries[0],id:'Elsewhere',universe:2});
const before=JSON.stringify(hard);
assert.throws(()=>P.propose(hard,true),/Search limit.*Feasibility remains unknown/);
assert.equal(JSON.stringify(hard),before);
console.log('PASS search cap explicitly reports unknown; earlier universe remains unchanged.');
