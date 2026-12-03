import assert from 'node:assert/strict';
import {setup,act,count,tactic,replay,COURSES} from '../engine.mjs';
import {writeFileSync} from 'node:fs';
const touch=(hand,station,slot,qty=1,off=false)=>({type:'touch',hand,station,slot,qty,off});
function runner(mode,lead){
 const s=setup(mode,lead),record={mode,lead,events:[]},total=count(s);
 function step(e,dt=230){const a={...e,t:record.events.length?s.last+dt:0};record.events.push(a);act(s,a);assert.equal(count(s),total);assert.ok(s.piles.flat().every(v=>v>=0));return s;}
 return {s,step,record};
}
for(const mode of Object.keys(COURSES))for(const lead of ['L','R']){
 const {s,step,record}=runner(mode,lead);
 for(let k=0;k<120&&s.phase!=='done';k++){const action=tactic(s);assert.ok(action);step(action);}
 assert.equal(s.phase,'done');assert.equal(s.hands.L+s.hands.R,0);assert.equal(s.splits.length,s.piles.length*2);assert.deepEqual(replay(record),s);
 assert.deepEqual(s.splits.filter(i=>i.phase==='down').map(i=>i.station),s.order);
 console.log(mode,lead,record.events.length,'events;',s.splits.length,'splits; conservation and replay pass');
}
const {s,step,record}=runner('363','L');step({type:'start'});step(touch('R',1,1));assert.match(s.message,/轮到/);
step(touch('L',0,2));assert.match(s.message,/空位/);step(touch('L',0,0,2));step(touch('R',0,0,2));assert.match(s.message,/不足/);
step(touch('L',0,2));assert.ok(s.fall);const before=s.piles.flat().slice();step(touch('R',0,0));assert.deepEqual(s.piles.flat(),before);step({type:'recover'},1200);assert.equal(s.hands.L,2);
step(touch('L',1,1));assert.match(s.message,/跨站/);step({type:'recover'});step(touch('L',0,1,1,true));assert.match(s.message,/偏出/);step({type:'recover'});
step({type:'stop'});assert.equal(s.finish,null);
for(let i=0;i<160&&s.phase!=='done';i++)step(tactic(s));
assert.equal(s.phase,'done');assert.equal(s.drops.length,3);assert.deepEqual(replay(record),s);
assert.ok(s.drops.every(d=>d.recovered>d.t));writeFileSync(new URL('../evidence/sample-run.json',import.meta.url),JSON.stringify(record,null,2)+'\n');
const pair=runner('practice','L');pair.step({type:'start'});pair.step(touch('L',0,1,3));pair.step(touch('R',0,1,2));pair.step(touch('L',0,0));pair.step(touch('R',0,2));pair.step(touch('L',0,3));pair.step(touch('R',0,4));pair.step(touch('R',0,0));assert.match(pair.s.message,/承托/);pair.step(touch('L',0,5));pair.step(touch('L',0,0));assert.match(pair.s.message,/承托/);
console.log('wrong station, empty grab, contested cups, premature stop, missing support, blocked supports, off-angle, recovery and three-error replay pass');
