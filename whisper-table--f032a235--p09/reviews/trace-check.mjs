// Run with node trace-check.mjs PATH_TO_ARCHIVED_PROJECT
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
import path from 'node:path';
const base = path.resolve(process.argv[2]);
const {levels} = await import(pathToFileURL(path.join(base, 'levels.mjs')));
const {simulate} = await import(pathToFileURL(path.join(base, 'engine.mjs')));
function *orders(fixed, left) {
  if (!left.length) yield fixed;
  for (const i of left) yield* orders([...fixed, i], left.filter(v => v !== i));
}
for (const level of levels) {
  let wins = 0, frames = 0;
  for (const seats of orders([0], [1,2,3,4,5])) {
    // A secret never branches: follow its sole live holder until it hits a prior recipient.
    const receipt = Array.from({length:6}, () => [null,null]);
    const hands = level.sources.slice(), trace = [[],[],[],[]];
    for (let topic=0; topic<2; topic++) {
      let who = hands[topic];
      receipt[who][topic] = 0;
      for (let beat=1; beat<=3; beat++) {
        const mark = level.directions[who][beat-1];
        if (mark === '.') continue;
        const dest = seats[(seats.indexOf(who)+(mark === '+' ? 1 : -1)+6)%6];
        const fresh = receipt[dest][topic] === null;
        trace[beat].push({topic,from:who,to:dest,fresh});
        if (!fresh) break;
        receipt[dest][topic] = beat;
        who = dest;
      }
    }
    const result = simulate(level, seats);
    for (let beat=0; beat<=3; beat++) {
      const frame = result.frames[beat];
      assert.deepEqual(frame.heard,receipt.map(pair=>pair.map(b=>b!==null && b<=beat ? b : null)));
      assert.deepEqual([...frame.messages].sort((a,b)=>a.topic-b.topic),trace[beat]);
      frames++;
    }
    const complete = level.goals.every(({who,by},topic)=>receipt[who][topic]!==null && receipt[who][topic]<=by);
    const safe = receipt[level.forbid.who][level.forbid.topic] === null;
    assert.equal(result.verdict.win, complete && safe);
    wins += Number(complete && safe);
  }
  console.log(level.id, frames, 'frames match; wins', wins);
}
