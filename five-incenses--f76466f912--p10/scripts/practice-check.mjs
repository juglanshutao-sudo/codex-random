import assert from 'node:assert/strict';
import {patterns} from '../core.mjs';
import {recordRound} from '../archive.mjs';
import {practiceCards} from '../study.mjs';
let examined=0;
for(const truth of patterns)for(const guess of patterns){
  const row=recordRound(truth,guess), cards=practiceCards(row,()=>.77);
  assert.equal(cards.length===0,row.errors.length===0);
  assert.ok(cards.length<=6);
  assert.equal(cards.filter(c=>c.tones[0]===c.tones[1]).length,cards.length/2);
  for(const card of cards){
    assert.ok(card.tones.every(id=>Number.isInteger(id)&&id>=0&&id<5));
    assert.ok(row.errors.some(pair=>pair.join()===card.pair.join()));
    const [i,j]=card.pair;
    if(truth[i]===truth[j] && card.tones[0]===card.tones[1]) assert.equal(card.tones[0],truth[i]);
  }
  examined++;
}
assert.deepEqual(practiceCards({truth:[0,0,0,0,0],score:6}),[]);
console.log(examined+' truth/guess pairs: valid targets, balanced cards, original identical timbre retained for false splits; legacy rows skip targeted drills.');
