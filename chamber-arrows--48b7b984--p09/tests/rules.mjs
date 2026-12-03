import assert from 'node:assert/strict';
import {components,moves,apply,legal,standard,mobile,other} from '../engine.mjs';
import {tables} from '../tables.mjs';
import {fresh,validate,position} from '../storage.mjs';
import {choose} from '../search.mjs';
const b='....'+'.W..'+'....'+'...B';
assert(legal(b,'W',[5,6,4])); // shot passes through its vacated origin
assert(!legal('..#.'+'.W..'+'....'+'...B','W',[5,7,1])); // off ray
assert(!legal('W#..'+'....'+'....'+'...B','W',[0,2,0]));
assert(!legal(b,'W',[5,15,11])); // occupied landing
assert(!legal('W..B'+'....'+'....'+'....','W',[0,1,3]));
assert(mobile('W#.#B####','W')===false);
const cut=components('W.##'+'.###'+'###.'+'##.B');
assert.deepEqual(cut.regions.map(x=>[x.owner,x.free]),[['W',2],['B',2]]);
assert.equal(components('W##'+'#.#'+'##B').regions[0].owner,'shared');
let full=standard(),side='W',ply=0;
while (mobile(full,side)) {
  const m=choose(full,side);
  assert(legal(full,side,m));full=apply(full,m);side=other(side);ply++;
  assert.equal([...full].filter(x=>x==='#').length,ply);
  assert.equal([...full].filter(x=>x==='W'||x==='B').length,8);
  assert(ply<=92);
}
assert(ply>5);
const s=fresh();s.history=[moves(tables.compact.board,'W')[0]];s.cursor=1;
assert.deepEqual(position(validate(s)),position(s));
assert.throws(()=>validate({...s,history:[[0,1,999]]}));
assert.throws(()=>validate({...s,cursor:3}));
console.log('Legal rays, terminal, 8-neighbor chambers, save validation PASS. Standard game:',ply,'plies, winner',other(side));
