import assert from 'node:assert/strict';
import fs from 'node:fs';
import {opening,cell,coord,play,replay,live,reach} from '../engine.mjs';
const read=n=>JSON.parse(fs.readFileSync(new URL(n,import.meta.url)));
const levels=read('../levels.json'),scores=read('../demo/solutions.json');
function report(name,detail){console.log(JSON.stringify({name,...detail}));}
for(const [i,actions] of scores.entries()){
  const states=replay(levels[i],actions);
  const end=states.at(-1);
  assert.equal(end.phase,'won');assert.equal(end.score,levels[i].hoops.length);
  assert.ok(states.every(s=>[0,1].includes(s.credit)));
  for(let j=1;j<states.length;j++)assert.deepEqual(replay(levels[i],actions.slice(0,j-1)).at(-1),states[j-1]);
  report('solver replay '+(i+1),{phase:end.phase,score:end.score,strokes:end.strokes,used:[...new Set(actions.filter(a=>a.kind==='hit').map(a=>a.ball))]});
}
const hit={kind:'hit',ball:1},start=opening(levels[1]);
const base=play(start,hit);
assert.equal(base.credit,0);assert.equal(base.phase,'croquet');assert.equal(live(base,1),true);
assert.throws(()=>play(base,hit));assert.throws(()=>play(base,{kind:'gate'}));
const split=(blue,other)=>({kind:'split',blue:cell(blue),other:cell(other)});
const good=play(base,split('D5','F5')),bad=play(base,split('D5','C2'));
assert.equal(good.phase,'shot');assert.equal(good.credit,1);assert.equal(good.dead,2);
assert.throws(()=>play(good,hit));assert.throws(()=>play(base,split('D5','D5')));
assert.throws(()=>play(base,{kind:'split',blue:-1,other:80}));
for(const [name,s] of [['pioneer',good],['short-sighted',bad]]){
  const result=play(s,{kind:'gate'}); assert.equal(result.score,1);assert.equal(result.dead,0);
  assert.equal(result.phase,s===good?'shot':'lost');
  if(s===good){assert.equal(result.credit,1);assert.ok(reach(result,1));}
  report(name,{positions:result.balls.map(coord),phase:result.phase,dead:result.dead,credit:result.credit,reason:result.reason});
}
const reverse=opening({...levels[1],balls:['E5','D4','H2','I6']});
const back=play(reverse,{kind:'gate'});assert.equal(back.phase,'lost');assert.equal(back.score,0);
assert.throws(()=>play(back,hit));
const blocked=opening({...levels[1],balls:['D5','E5','H2','I6']});
assert.throws(()=>play(blocked,{kind:'gate'}));
assert.throws(()=>replay(levels[1],[null]));assert.throws(()=>replay(levels[1],Array(65).fill(hit)));
assert.throws(()=>play(start,{kind:'hit',ball:2}));
assert.deepEqual(start,opening(levels[1]));
report('negative cases',{reverse:back.reason,deadReuse:'rejected',doubleCredit:'absent',blockedExit:'rejected',clashingOrOutOfBounds:'rejected',invalidReplay:'rejected',distantHit:'rejected'});
