import assert from 'node:assert/strict';
import {begin,act,actions,routes,restore,record,score,load,limit,forecast} from './engine.mjs';
import {solve} from './probe.mjs';

const coverage=new Set();
for (let i=0;i<36;i++){
  const seed='CHECK-'+i,winner=solve(seed);
  assert.equal(winner.status,'won');
  assert.ok(winner.turn<=limit);assert.equal(load(winner),0);
  assert.deepEqual(restore(record(winner)),winner);
  coverage.add(winner.targets.slice(0,2).join('/'));
}
assert.equal(coverage.size,4);
let s=begin('MOSS-17');
assert.equal(load(s),6);assert.throws(()=>act(s,'deliver'));
assert.throws(()=>act(s,'camp'));assert.throws(()=>act(s,'walk:pier'));
s=act(s,'walk:ford');
const a=act(s,'deliver');assert.equal(load(a),3);assert.throws(()=>act(a,'deliver'));
let loss=begin();while(loss.status==='walking') loss=act(loss,'walk:'+(loss.place==='post'?'kiln':'post'));
assert.equal(loss.status,'stranded');assert.deepEqual(actions(loss),[]);assert.throws(()=>act(loss,'camp'));
const final={...solve('MOSS-17'),status:'walking',receipts:['ford','mill'],turn:14};
assert.equal(act(final,'deliver').status,'won');assert.equal(act({...final,place:'hut'},'walk:mill').status,'late');
assert.equal(score(solve('MOSS-17')),379);
for(const x of [{}, {format:'cairn-courier-1',actions:[]},{format:'cairn-courier-1',seed:'A<B',actions:[]},{format:'cairn-courier-1',seed:'A',actions:['walk:pier']}])assert.throws(()=>restore(x));
const weather=new Set();
for(let i=0;i<60;i++){
  const land={...begin(),turn:i};const w=forecast(land.seed,i);weather.add(w);
  const east=routes(land).find(r=>r.to==='kiln');
  assert.equal(east.cost,{Westerly:3,Easterly:6,Still:4,Squall:7}[w]);
  assert.equal(routes(land).find(r=>r.to==='ford').cost,3);
}
assert.equal(weather.size,4);
console.log('36 seeded routes solvable; 4 address pairs; deterministic restores; wind costs; load/delivery/camp guards; deadline equality, late, exhaustion and terminal rejection; invalid imports; MOSS-17 = 379.');

const {seedRecords,sameRoute}=await import('./ranking.mjs');
const base=solve('MOSS-17'),serial=record(base),lo=[...base.history],hi=[...base.history];
lo.splice(4,0,'camp');hi.splice(7,0,'camp');
const low=lo.reduce(act,begin()),high=hi.reduce(act,begin());
assert.equal(score(low),374);assert.equal(score(high),380);
assert.deepEqual(seedRecords(base.seed,[{},serial],low).map(score),[379,374]);
assert.deepEqual(seedRecords(base.seed,[record(low),serial],high).map(score),[380,379]);
assert.equal(seedRecords(base.seed,[serial],base).length,1);
assert.deepEqual(seedRecords('CHECK-1',[serial],undefined),[]);
assert.ok(sameRoute(base,restore(serial)));
console.log('Seed ranking: 379 vs 374 then 380; duplicate actions deduplicated, invalid and cross-seed records ignored.');
