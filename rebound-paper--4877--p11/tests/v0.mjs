import assert from 'node:assert/strict';
import {start,play,rebuild,rng,legal,key,center} from '../engine.mjs';
assert.equal(legal(start()).length,8);
const prior=rebuild([4,5]);
const bounce=play(prior,1);
assert.equal(bounce.p,center);assert.equal(bounce.turn,prior.turn);
assert.throws(()=>play(bounce,6),RangeError);
const corner=rebuild([0,0,0,3,0]);
assert.deepEqual(corner.result,{winner:1,reason:'stuck'});
const right=rebuild([4,4,4,2,7,4]);
assert.deepEqual(right.result,{winner:0,reason:'own'});
const other=rebuild([3,3,3,0,5,3]);
assert.deepEqual(other.result,{winner:1,reason:'goal'});
const outcomes={};let longest=0;
for(let seed=1;seed<=64;seed++) {
  const rand=rng(seed), hist=[];let s=start();
  while(!s.result){
    const options=legal(s),d=options[Math.floor(rand()*options.length)].d;
    hist.push(d);const t=play(s,d);
    assert.equal(t.used.size,hist.length);
    assert.ok(!s.used.has(key(s.p,t.p)));assert.ok(hist.length<400);s=t;
  }
  assert.deepEqual(rebuild(hist),s);assert.throws(()=>play(s,0));assert.deepEqual(legal(s),[]);
  longest=Math.max(longest,hist.length);outcomes[s.result.reason]=(outcomes[s.result.reason]||0)+1;
}
console.log(JSON.stringify({triangle:bounce.turn,corner:corner.result,east:right.result,west:other.result,seeds:64,outcomes,longest},null,2));
