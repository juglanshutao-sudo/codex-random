const assert = require('node:assert/strict');
const E = require('../engine.js');
const rows = [];
for (const key of Object.keys(E.layouts)) {
  let s = E.initial(key);
  const moves = [];
  while (E.legal(s).length) {
    const pick = E.search(s,2);
    assert(E.legal(s).includes(pick.move));
    const next = E.step(s,pick.move);
    assert.equal(next.water.reduce((a,b)=>a+b), s.water.reduce((a,b)=>a+b)+1);
    moves.push(pick.move);
    s=next;
    assert(moves.length<=47);
  }
  const record=E.encode(key,2,moves);
  assert.deepEqual(E.decode(record).states.at(-1),s);
  assert.throws(()=>E.step(s,0));
  rows.push({layout:key,plies:moves.length,winner:1-s.turn,record});
}
console.log(JSON.stringify(rows,null,2));
