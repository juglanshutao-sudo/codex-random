import test from 'node:test';
import assert from 'node:assert/strict';
import {simulate, verifyReplay, arrangements, distance, makeReplay} from '../engine.mjs';
import {levels} from '../levels.mjs';

const seats = [0,1,2,3,4,5];
const simple = {id:'test', directions:['...','+++','+++','+++','---','+++'], sources:[1,5], goals:[{who:3,by:2},{who:0,by:1}], forbid:{who:0,topic:0}};

test('delivery is synchronous, the host stays silent, and deadlines include the beat',()=>{
  const {frames,verdict} = simulate(simple,seats);
  assert.deepEqual(frames[1].messages.map(m=>[m.from,m.to]),[[1,2],[5,0]]);
  assert.equal(frames[1].heard[3][0],null);
  assert.equal(frames[2].heard[3][0],2);
  assert.equal(verdict.win,true);
  assert.equal(frames.flatMap(f=>f.messages).some(m=>m.from===0),false);
});
test('a duplicate is logged and never restores permission to forward',()=>{
  const level={...simple,directions:['...','+..','-++','+++','---','+++']};
  const {frames}=simulate(level,seats);
  assert.deepEqual(frames[2].messages.filter(m=>m.topic===0).map(m=>[m.from,m.to]),[[2,3]]);
  const back=simulate({...simple,directions:['...','+++','+-+','+++','---','+++']},seats);
  assert.equal(back.frames[2].messages.find(m=>m.topic===0).fresh,false);
  assert.equal(back.frames[3].messages.filter(m=>m.topic===0).length,0);
});
test('a leak and a late delivery each invalidate the table',()=>{
  assert.equal(simulate({...simple,forbid:{who:2,topic:0}},seats).verdict.win,false);
  assert.equal(simulate({...simple,goals:[{who:3,by:1},simple.goals[1]]},seats).verdict.win,false);
});
test('every published level has 1–8 solutions at least two swaps away',()=>{
  assert.equal(levels.length,3);
  for(const level of levels) {
    const all=arrangements();
    assert.equal(new Set(all.map(v=>v.join())).size,120);
    const good=all.filter(s=>simulate(level,s).verdict.win);
    assert.ok(good.length>=1 && good.length<=8);
    assert.ok(Math.min(...good.map(s=>distance(level.start,s)))>=2);
  }
});
test('replay round trip validates format, stage, level, host and seats',()=>{
  const level=levels[0];
  const input=makeReplay(level,level.start,2);
  assert.deepEqual(verifyReplay(input,levels),input);
  for(const edit of [{format:'other'},{beat:4},{level:'missing'},{seats:[1,0,2,3,4,5]},{seats:[0,1,2,3,3,5]}]) {
    assert.throws(()=>verifyReplay({...input,...edit},levels));
  }
});
test('waiting retains the right to forward; a single guest can send both topics',()=>{
  const fixture={...simple,sources:[1,3],directions:['...','+++','..+','---','...','...']};
  const {frames}=simulate(fixture,seats);
  assert.deepEqual(frames[1].heard[2],[1,1]);
  assert.equal(frames[2].messages.length,0);
  assert.deepEqual(frames[3].messages.map(m=>[m.from,m.to,m.topic]),[[2,3,0],[2,3,1]]);
});
