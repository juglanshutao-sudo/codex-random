import assert from 'node:assert/strict';
import { settle, initial, advance } from '../engine.mjs';
const board = Array(36).fill(0);
[[2,1],[8,2],[20,3],[29,4]].forEach(([i,v]) => board[i]=v);
const cases = [[0,[[20,1],[26,2],[32,3],[35,4]]],[1,[[0,1],[6,2],[18,3],[24,4]]],[2,[[2,1],[8,2],[14,3],[5,4]]],[3,[[5,1],[11,2],[23,3],[29,4]]]];
for (const [gravity, expected] of cases) {
 const actual=Array(36).fill(0); for(const [i,v] of expected) actual[i]=v;
 assert.deepEqual(settle(board,gravity),actual);
}
let s=advance(initial(),4);
assert.equal(s.dropped[34],1);
assert.equal(s.board[30],1);
assert.equal(s.gravity,1);
s=advance(s,5);
assert.equal(s.dropped[31],2);
assert.deepEqual(s.board.slice(0,2),[1,2]);
console.log('4 hand-computed settles preserve identity and order; 2-turn trace matches positions.');
