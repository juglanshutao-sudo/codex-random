const assert = require("node:assert/strict");
const fs = require("node:fs");
const {settle,replay,fresh} = require("../scoring.js");
const rows = fs.readFileSync(__dirname+"/../fixtures/rounds.csv","utf8").trim().split("\n").slice(1);
const side = (hole,board,zero) => [
  ...Array(+hole).fill("hole"),...Array(+board).fill("board"),...Array(+zero).fill("zero")
];
for(const line of rows) {
  const [ah,ab,az,bh,bb,bz,first,a,b,next]=line.trim().split(",");
  const r=settle({A:side(ah,ab,az), B:side(bh,bb,bz)},first);
  assert.deepEqual(r.award,[+a,+b]);
  assert.equal(r.next,next);
  assert.equal(r.cancelled,Math.min(3*ah+(+ab),3*bh+(+bb)));
}
assert.equal(rows.length,450);
const zero=side(0,0,4);
for(const bad of [null,[],[0,0,0,0],["zero","zero","zero","wrong"],Array(4),Array(5).fill("hole")])
  assert.throws(()=>settle({A:bad,B:zero},"A"));
assert.throws(()=>settle({A:zero,B:zero},"C"));
const game=fresh("B");
game.rounds=[{A:side(4,0,0),B:zero},{A:side(3,0,1),B:zero},{A:zero,B:side(4,0,0)}];
assert.equal(replay(game).end,2);
assert.deepEqual(replay(game).total,[21,0]);
game.rounds[0].A=zero;
assert.equal(replay(game).end,null);
assert.deepEqual(replay(game).total,[9,12]);
assert.equal(replay(game).next,"B");
console.log("450 independent reference rows passed. Invalid and incomplete input rejected. Exactly 21 and reopening past final passed.");
