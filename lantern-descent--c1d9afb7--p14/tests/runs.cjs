'use strict';
const E = require('../engine.js');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
function witness(c,method='surface') {
  // Domination is exact: same visited chambers, position and more oil can execute
  // any future successful walking itinerary. Scouting is unnecessary to an oracle.
  const todo=[{p:0,mask:1,oil:E.OIL,items:0,moves:[]}], best=new Map();
  for(let i=0;i<todo.length;i++) {
    const cur=todo[i];
    if (method==='surface' ? cur.p===0 && cur.items>=3 : cur.p!==0 && cur.items>=4) return [...cur.moves,method];
    for (const e of E.exits(c,cur.p)) {
      const bit=1<<e.id, fresh=!(cur.mask & bit), room=c.nodes[e.id];
      const cost=fresh ? e.cost : 1;
      if(cost>cur.oil)continue;
      const oil=cur.oil-cost+(fresh && room.cache ? 4 : 0);
      if(oil===0 && e.id)continue;
      const mask=cur.mask|bit, key=mask*16+e.id;
      if ((best.get(key)??-1)>=oil) continue;
      best.set(key,oil);
      todo.push({p:e.id,mask,oil,items:cur.items+Number(fresh&&!!room.item),moves:[...cur.moves,e.id]});
    }
  }
  return null;
}
function blind(c,policy) {
  let s=E.start(c);
  const rng=E.random(c.seed+'-policy');
  while(s.status==='active'){
    const back=E.returnRoute(c,s), es=E.exits(c,s.at);
    const fresh=es.filter(e=>!s.seen.includes(e.id));
    let a;
    if(policy==='walk' && (s.bag.length>=3 || s.oil<=back.length+2) && s.history.some(Number.isInteger)) a=back.length?back[0]:'surface';
    else if(policy==='walk' && fresh.filter(e=>!s.scouted.includes(e.id)).length>1 && s.oil>back.length+4) a='scout';
    else if (policy==='winch' && (s.bag.length>=4 || (s.oil<=2 && s.at!==0))) a='winch';
    else {
      // Only use room content following an actual scout. Deeper topology is hidden.
      const score=e=>(s.scouted.includes(e.id)&&(c.nodes[e.id].item||c.nodes[e.id].cache)?4:0)+(s.seen.includes(e.id)?0:2)-.4*E.moveCost(s,e);
      const choices=es.filter(e=>E.moveCost(s,e)<=s.oil).map(e=>({id:e.id,rank:score(e)+rng()})).sort((a,b)=>b.rank-a.rank);
      a=choices[0]?.id??(s.at===0?'surface':'winch');
    }
    const next=E.act(c,s,a); assert.notEqual(next,s); s=next;
  }
  return s;
}
function replay(c,actions) {
  let s=E.start(c);
  for (const a of actions) { const next=E.act(c,s,a); assert.notEqual(next,s);s=next; }
  return s;
}
const runs=256,unique=new Set(),stats={walk:{win:0,lost:0,short:0},winch:{win:0,lost:0,short:0}};
let solved=0,min=Infinity,max=0,sum=0,scouts=0;
for(let i=0;i<runs;i++) {
  const seed='SURVEY-'+i,c=E.cave(seed);
  assert.deepEqual(c,E.cave(seed));
  assert.equal(c.nodes.length,16);
  assert.equal(new Set(c.nodes.map(n=>n.item).filter(Boolean)).size,7);
  assert.equal(c.nodes.filter(n=>n.cache).length,2);
  unique.add(createHash('sha256').update(JSON.stringify(c.edges)).digest('hex'));
  const home=E.start(c);
  const reachable=new Set([0]), todo=[0];
  for(let k=0;k<todo.length;k++) for(const e of E.exits(c,todo[k])) if(!reachable.has(e.id)){reachable.add(e.id);todo.push(e.id);}
  assert.equal(reachable.size,16);
  assert.equal(E.known(c,home).length,4);
  assert.equal(E.act(c,home,'surface'),home);
  const route=witness(c);
  if(route){const final=replay(c,route);assert.equal(final.status,'win');solved++;min=Math.min(min,route.length-1);max=Math.max(max,route.length-1);sum+=route.length-1;}
  for(const policy of Object.keys(stats)) {
    const result=blind(c,policy); stats[policy][result.status]++;
    if(policy==='walk')scouts+=result.history.filter(a=>a==='scout').length;
    assert.deepEqual(E.restore(E.save(c,result)).s,result);
  }
}
assert.equal(solved,runs);assert.equal(unique.size,runs);
const c=E.cave('LIMESTONE'),dark=[];
let s=E.start(c);
while(s.status==='active'){
  const a=s.at===0?1:0,fee=E.moveCost(s,E.exits(c,s.at).find(e=>e.id===a));
  if(s.at===0 && s.oil===1 && fee===1 || s.oil>1){dark.push(a);s=E.act(c,s,a);}
  else {const target=E.exits(c,s.at).find(e=>e.id!==0 && E.moveCost(s,e)<=s.oil);
    if(target){dark.push(target.id);s=E.act(c,s,target.id);}else{dark.push('scout');s=E.act(c,s,'scout');}}
}
assert.equal(s.status,'lost');
const demo={seed:c.seed,walk:witness(c),winch:witness(c,'winch'),early:[1,0,'surface'],loss:dark};
assert.equal(replay(c,demo.winch).status,'win');
assert.equal(replay(c,demo.early).status,'short');
assert.equal(E.restore('oops'),null);
assert.equal(E.restore(JSON.stringify({version:1,seed:'A',actions:[99]})),null);
assert.deepEqual(E.restore(E.save(c,E.start(c))).s,E.start(c));
const report={seeds:runs,range:'SURVEY-0 .. SURVEY-255',connected:runs,distinctWeightedTopologies:unique.size,oracleWalkingWins:solved,shortestWalkingMoves:{min,max,mean:sum/runs},blindPolicies:stats,walkScouts:scouts,demo};
const location=path.join(__dirname,'../evidence/runs.json');
if(process.argv.includes('--record')) fs.writeFileSync(location,JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify(report,null,2));
