const assert=require('node:assert/strict'), E=require('./engine');
const answers=[
  ['UU','RRRRR'],
  ['UU','RRRRRUU','RRRRRRRRR'],
  ['UULL','DDLL','RRRRRRRR'],
  ['UULL','DDLL','RRRRRRRUU','RRRRRUDDRRRR']
];
// In chapter four the first plate is directly north of the start.
answers[3][0]='UU';
for(const [i, plan] of answers.entries()){
  let state=E.fresh(i), l=E.chapters[i];
  plan.forEach((t,n)=>{
    for(const a of t)state=E.apply(state,a);
    if(n<plan.length-1)state=E.apply(state,'record');
  });
  assert.ok(E.simulate(l,state.tapes,state.live).won,`chapter ${i+1}: ${JSON.stringify(state)}`);
  assert(E.valid(JSON.parse(JSON.stringify(state))));
  console.log(i+1,l.name,plan.join(' | '),state.live.length);
}
// Enumerate all physically distinct solo positions. Prior occupancy determines the gate.
for(const l of E.chapters){
  const seen=new Set(), queue=[E.origin(l)];
  while(queue.length){
    const [x,y]=queue.shift(),k=[x,y].join(',');
    if(seen.has(k))continue;
    seen.add(k); assert.notEqual(l.rows[y][x],'D');
    const on=E.switches(l,[[x,y]]);
    for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){
      if(E.open(l.rows[y+dy][x+dx],on))queue.push([x+dx,y+dy]);
    }
  }
}
let s=E.apply(E.apply(E.fresh(),'U'),'record');
assert.deepEqual(E.apply(s,'undo'),{chapter:0,tapes:[],live:'U'});
assert(!E.valid({chapter:0,tapes:[''.padEnd(20,'U')],live:''}));
assert(!E.valid({chapter:99,tapes:[],live:''}));
console.log('All chapters delivered, all solo routes unreachable, undo and save boundaries passed.');
