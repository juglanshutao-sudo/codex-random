import assert from 'node:assert/strict';
import {initial,available,step,settle,shade,coord} from '../engine.mjs';
const s = initial();
assert.equal(shade(s.board,12),2);
assert.deepEqual(available(s,12),[]);
assert.deepEqual(available(s,10),['sow']);
const fork = step(s,{type:'thin',i:11});
assert.deepEqual(available(fork,12),['sow']);
const tended = step(s,{type:'tend',i:1});
const a = settle(s), b = settle(tended);
assert.equal(a.scores[0],2);
assert.equal(b.scores[0],4);
assert.equal(a.seeds[3]&1,0);
assert.equal(b.seeds[3]&1,1);
const older = settle(b);
assert.equal(older.board[1],null);
const probe={blocked:coord(12),shadeBefore:2,shadeAfterThinning:shade(fork.board,12),
  withoutTending:{nextScore:a.scores[0],seedReachedD1:Boolean(a.seeds[3]&1)},
  withTending:{nextScore:b.scores[0],seedReachedD1:Boolean(b.seeds[3]&1)},
  matureTreeFallsAfterTwoClosings:older.board[1]===null};
console.log(JSON.stringify(probe,null,2));
