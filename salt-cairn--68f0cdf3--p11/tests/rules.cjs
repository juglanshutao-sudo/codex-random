const test=require('node:test'), assert=require('node:assert/strict'), R=require('../engine.js');
const seed='FIELD-06';
function play(actions) {return R.replay({format:'salt-cairn/1',seed,actions});}
const tide=['tide'];
test('deterministic seed, varying schedule, same record applied repeatedly',()=>{
  assert.deepEqual(R.schedule(seed),R.schedule(seed));assert.notDeepEqual(R.schedule(seed),R.schedule('another'));
  const a=[['place',0,0],tide];assert.deepEqual(play(a),play(a));
});
test('lots expire separately at the end of their final harvest tide',()=>{
  const a=[['place',0,0],tide,['place',1,0],tide];
  assert.deepEqual(play(a).pools[0],[{n:3,until:3}]);assert.equal(play(a).expired,2);
  assert.equal(play([...a,tide]).expired,5);
});
test('overflow, exact capacity, over-delivery, die reuse and spent work',()=>{
  const a=[['place',2,0],tide,['place',0,0]];
  assert.equal(R.total(play(a).pools[0]),12);
  assert.equal(R.canShip(play(a),R.schedule(seed),0),false);
  assert.throws(()=>play([...a,['place',1,0]]));assert.throws(()=>play([...a,['place',0,1]]));
  assert.throws(()=>play([['place',0,0],['place',1,0],['place',2,1]]));
});
test('only required salt is consumed, early bonus, duplicate ship invalid',()=>{
  const a=[['place',2,0],['place',0,1],['ship',0]];
  const s=play(a);assert.equal(s.score,13);assert.equal(R.total(s.pools[1]),2);assert.throws(()=>play([...a,['ship',0]]));
  assert.equal(play([['place',2,0],tide,['ship',0]]).score,11);
});
test('ending tide discards spare work, drain costs one action and clears only one pond',()=>{
  const a=[['place',0,1],['drain',1]];
  const s=play(a);assert.equal(s.drained,2);assert.deepEqual(s.pools,[[],[],[]]);assert.equal(s.jobs,2);
  assert.throws(()=>play([['drain',1]]));assert.equal(play([tide,tide]).turn,3);
});
test('late next boat cannot fulfill the expired single even if a pond still matches',()=>{
  const record={format:'salt-cairn/1',seed:'SUNSET-04',actions:[['place',2,1],tide]};
  const sch=R.schedule(record.seed), ready=R.replay(record);
  assert(R.canShip(ready,sch,0));
  const next=R.apply(ready,sch,tide);
  assert.equal(next.turn,3);assert(!R.canShip(next,sch,0));
  assert.equal(R.total(next.pools[1]),3);assert(!next.delivered[0]);
});
test('invalid seed, version, prototype-like command, bad record length and postgame rejected',()=>{
  for(const bad of [[],['place',3,1],['place',1,-1],['place','1',1],['tide',99],['toString']])assert.throws(()=>play([bad]));
  assert.throws(()=>R.replay({format:'salt-cairn/2',seed,actions:[]}));
  assert.throws(()=>R.schedule('  '));assert.throws(()=>R.schedule('x'.repeat(49)));
  assert.throws(()=>play(Array(33).fill(tide)));assert.throws(()=>play(Array(9).fill(tide)));assert(play(Array(8).fill(tide)).done);
});
test('preview predicts exact order gained or broken, with stock retained after preview',()=>{
  const sch=R.schedule(seed), s=play([]), before=JSON.stringify(s);
  assert.deepEqual(R.preview(s,sch,2,0),{volume:6,full:false,gains:[0],losses:[]});
  assert.equal(JSON.stringify(s),before);
  const ready=play([['place',2,0]]);
  assert.deepEqual(R.preview(ready,sch,1,0),{volume:10,full:false,gains:[],losses:[0]});
  assert.deepEqual(R.preview(ready,sch,1,2),{volume:4,full:false,gains:[],losses:[]});
  assert.equal(R.preview(ready,sch,2,1),null);
  const full=play([['place',2,0],tide,['place',0,0]]);
  assert.deepEqual(R.preview(full,sch,1,0),{volume:15,full:true,gains:[],losses:[]});
});
