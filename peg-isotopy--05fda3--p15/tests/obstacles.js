'use strict';
const assert=require('node:assert/strict');
const R=require('../engine'),levels=require('../levels').map(R.diagram);
const samples=[
  ['fish',42,'peg',null,[[24,33]]],
  ['fish',26,'occupied',15,[[16,15],[15,4]]],
  ['fish',40,'crossing',33,[[24,33],[33,42],[22,33],[33,44]]],
  ['fish',0,'empty',null,[]],
  ['sail',86,'anchor',48,[[47,48],[48,57]]],
  ['sail',74,'seam',41,[[41,42],[52,41]]]
];
for(const [key,id,kind,node,strands] of samples){
  const level=levels.find(l=>l.id===key),state=R.start(level),initial=structuredClone(state);
  const m=R.move(level,state,id);
  assert.equal(m.ok,false);
  assert.deepEqual(m.obstacle,{kind,face:id,node,strands});
  assert.deepEqual(state,initial);
  assert.deepEqual(R.move(level,state,id),m);
  for(const [a,b] of strands)assert(R.edges(state.path).includes(R.edge(a,b)));
  if(node!==null)assert(level.mesh[id].corners.includes(node));
  if(kind==='peg')assert(level.pegs.includes(id));
  if(kind==='crossing')assert.equal(level.crossings[0].node,node);
  console.log(key+' face='+id+' '+JSON.stringify(m.obstacle));
}
const roundTrips=[];
for(const level of levels){
  let state=R.start(level), count=0;
  for(const action of level.scramble.slice().reverse()){
    for(const f of level.mesh){
      const m=R.move(level,state,f.id);
      if(m.ok||m.obstacle.kind==='empty')continue;
      for(const [a,b] of m.obstacle.strands)assert(R.edges(state.path).includes(R.edge(a,b)));
      if(m.obstacle.node!==null)assert(f.corners.includes(m.obstacle.node));
      assert.equal(m.obstacle.face,f.id);
      count++;
    }
    state=R.move(level,state,action).state;
  }
  roundTrips.push([level.id,count]);
}
console.log('all non-empty rejected faces along three certificates',JSON.stringify(roundTrips));
