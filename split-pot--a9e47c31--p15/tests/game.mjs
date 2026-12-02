import assert from 'node:assert/strict';
import fs from 'node:fs';
import {newGame, apply, restore, archive, validSplit, splits, totals, value, canDefer} from '../engine.mjs';
import {afterword} from '../strategy.mjs';

assert.equal(splits.length, 90);
assert.equal(new Set(splits.map(g => JSON.stringify(g))).size, 90);
assert(splits.every(validSplit));
const test = newGame('LOW-TIDE');
assert.throws(() => apply(test, {type:'take', lot:'1'}));
assert.throws(() => apply(test, {type:'split', groups:[[1],[2],[3]]}));
assert.throws(() => afterword(test));
assert.throws(() => restore({version:1, seed:'<img>',actions:[]}));
assert.throws(() => restore({version:1, seed:'x',actions:Array(31).fill({type:'next'})}));
assert.throws(() => restore({version:1, seed:'x',actions:[{type:'next'}]}));
assert.deepEqual(test, newGame('LOW-TIDE'));

let randomState = 15485863;
function randomInt(limit) {
  randomState = (Math.imul(randomState, 1664525) + 1013904223) >>> 0;
  return Math.floor(randomState / 2**32 * limit);
}
const results = {seasons:600, rounds:0, wins:{human:0, marlow:0, shared:0}, defers:[0,0], forcedFirst:[0,0],
  policy:'uniform legal partition, uniform available crate, defer with probability 1/3 when eligible', seedPrefix:'P15-CHECK-'};
for (let trial = 0; trial < results.seasons; trial++) {
  const s = newGame(results.seedPrefix + trial);
  while (s.phase !== 'end') {
    let action;
    if (s.phase === 'settled') action = {type:'next'};
    else if (s.phase === 'split') action = {type:'split', groups:splits[randomInt(splits.length)]};
    else if (canDefer(s) && randomInt(3) === 0) action = {type:'defer'};
    else {
      const open = [0,1,2].filter(i => !s.taken.some(t => t.lot === i));
      action = {type:'take', lot:open[randomInt(open.length)]};
    }
    apply(s,action);
    assert(s.seals.every(n => n >= 0 && n <= 2));
  }
  assert.deepEqual(restore(archive(s)),s);
  assert.equal(s.history.length,6);
  for (const r of s.history) {
    assert(validSplit(r.groups));
    assert.equal(new Set(r.taken.map(t => t.lot)).size,2);
    assert.equal(new Set(r.taken.map(t => t.player)).size,2);
    if (r.deferred !== null) {
      results.defers[r.deferred]++;
      assert(r.round < 5 && r.priority === null);
      assert.equal(s.history[r.round+1].priority,r.deferred);
    }
    if (r.priority !== null) {
      results.forcedFirst[r.priority]++;
      assert.equal(r.taken[0].player,r.priority);
    }
    for (const take of r.taken) {
      const goods = r.groups[take.lot].map(i => s.deals[r.round][i]);
      assert.equal(r.payouts[take.player].total, goods.reduce((n,c) => n+c.base+(c.kind === s.goals[take.player] ? 2 : 0),0));
    }
    results.rounds++;
  }
  const outcome = totals(s,0) - totals(s,1);
  results.wins[outcome > 0 ? 'human' : outcome < 0 ? 'marlow' : 'shared']++;
  if (trial < 8) {
    const analysis = afterword(s);
    assert(analysis.every(r => r.decisions.length && r.decisions.every(d => d.cost >= 0 && Number.isInteger(d.margin))));
    // Independent brute force for the last round, including all 540 labeled
    // partitions and all six allocation orders. Last-round deferral is illegal.
    const last = s.history[5];
    const cargo = s.deals[5];
    const first = last.priority ?? 1;
    let best = -Infinity;
    for (let mask=0; mask<729; mask++) {
      const gs=[[],[],[]];
      let k=mask;
      for(let i=0; i<6; i++) {gs[k%3].push(i); k=Math.floor(k/3);}
      if(gs.some(g=>!g.length)) continue;
      const guarantee=[0,1,2].map(a=>{
        const second=[0,1,2].filter(b=>a!==b).map(b=>
          value(cargo,gs[first===0?a:b],s.goals[0])-value(cargo,gs[first===0?b:a],s.goals[1]));
        return first===0?Math.min(...second):Math.max(...second);
      });
      best=Math.max(best,first===0?Math.max(...guarantee):Math.min(...guarantee));
    }
    assert.equal(analysis[5].openingMargin,best);
    if (trial === 0 && process.argv.includes('--evidence')) {
      fs.writeFileSync('evidence/strategy.json',JSON.stringify(analysis,null,2)+'\n');
      fs.writeFileSync('evidence/season.json',JSON.stringify(archive(s),null,2)+'\n');
    }
  }
}
assert.deepEqual(results.defers,results.forcedFirst);
assert(results.wins.marlow > results.wins.human);
console.log(JSON.stringify(results,null,2));
