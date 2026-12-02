const assert = require('node:assert/strict');
const {routes,start,advance,replay,won} = require('../engine.js');
const plans=[
  [[0,2,1],[0,0,0,0,0,0,0]],
  [[1,1,1],[0,0,0,-1,1,0,0]],
  [[0,2,2,0],[0,0,0,1,0,0,0,0]]
];
const traces=[];
for(const [i,r] of routes.entries()){
  const [lines,gates]=plans[i];
  const actions=Array.from({length:r.pulses},(_,t)=>({lane:lines[t]??-1,gate:gates[t]}));
  const states=replay(r,actions), last=states.at(-1);
  assert(won(r,last));assert.equal(last.used,r.stock);
  assert.deepEqual(replay(r,JSON.parse(JSON.stringify(actions))),states);
  assert(!won(r,replay(r,actions.map(()=>({lane:-1,gate:0}))).at(-1)));
  const all=states.flatMap(s=>s.events.map(e=>[s.tick,e.kind,e.x??null,e.y]));
  const arrivals=all.filter(a=>a[1]==='delivered').map(a=>[a[0],a[3]]);
  assert.deepEqual(arrivals,i===2?[[6,1],[8,2]]:[[6,0],[7,2]]);
  const impacts=all.filter(a=>a[1]==='edge'||a[1]==='cell');
  assert.deepEqual(impacts,[[[4,'cell',1,1]],[[5,'cell',2,1]],[[4,'edge',1.5,2],[6,'edge',1.5,0]]][i]);
  if(i>0)assert(!won(r,replay(r,actions.map(a=>({...a,gate:0}))).at(-1)));
  for(const s of states){assert(s.pieces.every(p=>p.x>=0&&p.x<=4&&p.y>=0&&p.y<=2));assert.equal(new Set(s.pieces.map(p=>p.id)).size,s.pieces.length);}
  assert.throws(()=>advance(r,last,{lane:-1,gate:0}),RangeError);
  traces.push({route:r.name,actions,events:all,score:3*last.delivered+last.caught});
}
const r=routes[0];
for(const bad of [null,{},[{lane:3,gate:0}],[{lane:-1,gate:-2}],[{lane:'1',gate:0}],Array(30).fill(null)])assert.throws(()=>replay(r,bad));
assert.throws(()=>advance(routes[1],start(),{lane:0,gate:0}));
const full=replay(r,plans[0][0].map(lane=>({lane,gate:0}))).at(-1);
assert.throws(()=>advance(r,full,{lane:0,gate:0}));
// Two separate lanes are not an interception, even if their progress reverses.
const custom={...r,incoming:{},stock:0};
const pair={...start(),pieces:[{id:'P0',side:'P',x:1,y:0},{id:'R0',side:'R',x:2,y:1}]};
assert.equal(advance(custom,pair,{lane:-1,gate:0}).pieces.length,2);
console.log(JSON.stringify(traces,null,2));
// A temporal tie between a midpoint and endpoint must resolve the midpoint first.
const triple={...start(),pieces:[
  {id:'P1',side:'P',x:1,y:0},{id:'R1',side:'R',x:2,y:0},{id:'R2',side:'R',x:3,y:0}
]};
const tripleResult=advance(custom,triple,{lane:-1,gate:0});
assert.deepEqual(tripleResult.pieces.map(p=>p.id),['R2']);
assert.deepEqual(tripleResult.events.map(e=>e.kind),['edge']);
const cap={...start(),pieces:[{id:'P1',side:'P',x:2,y:0}]};
assert.equal(advance(custom,cap,{lane:-1,gate:-1}).pieces[0].y,0);
