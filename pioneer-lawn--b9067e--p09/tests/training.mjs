import assert from 'node:assert/strict';
import fs from 'node:fs';
import {cell,coord,replay} from '../engine.mjs';
import {reviewTurns,otherChoices,evaluateLeave} from '../training.mjs';
const fixture=n=>JSON.parse(fs.readFileSync(new URL(n,import.meta.url)));
const route=fixture('../demo/solutions.json'),levels=fixture('../levels.json');
for(const [i,actions] of route.entries()){
  const states=replay(levels[i],actions);
  const turns=reviewTurns(states,actions);
  assert.equal(turns.length,levels[i].hoops.length-1);
  for(const t of turns){
    const fingerprint=JSON.stringify(t);
    const actual=evaluateLeave(t,t.actual.other);
    assert.equal(actual.blue,coord(t.after.balls[0]));
    assert.equal(actual.phase,t.after.phase);
    assert.equal(actual.score,t.after.score);
    for(const p of otherChoices(t)) evaluateLeave(t,p);
    assert.equal(JSON.stringify(t),fingerprint);
  }
}
const actions=fixture('../demo/lost.json'),states=replay(levels[1],actions),t=reviewTurns(states,actions)[0];
assert.equal(reviewTurns(states.slice(0,3),actions.slice(0,2)).length,0);
const lose=evaluateLeave(t,cell('C6')),win=evaluateLeave(t,cell('F5'));
assert.equal(lose.phase,'lost');assert.equal(lose.balls[0].steps,3);assert.equal(win.balls[0].available,true);
assert.equal(win.balls[0].steps,1);assert.deepEqual(win.balls.map(b=>b.live),[true,true,true]);
assert.throws(()=>evaluateLeave(t,cell('D5')));
console.log(JSON.stringify({unplayedGateCount:0,matchedRecordedTurns:[1,1,3],sameBlue:'D5',redC6:lose,redF5:win,mutation:false},null,2));
