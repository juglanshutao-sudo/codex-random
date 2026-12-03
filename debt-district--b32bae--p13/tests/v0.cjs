const assert = require("node:assert/strict");
const { solve, move, rank, coverage } = require("../engine.js");
const edge = [[1],[0]];
const tri = [[1,2],[0,2],[0,1]];
const k4 = Array.from({length:4},(_,i)=>[0,1,2,3].filter(j=>j!==i));
for (const [g,b,expected] of [[edge,[-1,1],true],[tri,[-1,1,0],false],[k4,[1,2,-1,0],false]]) {
  const result = solve(g,b);
  assert.equal(result.ok,expected);
  assert.deepEqual(result.moves.reduce((v,[i,s])=>move(g,v,i,s), b), result.reduced);
  console.log(JSON.stringify({b,expected,...result}));
}
for (const [g,b,r] of [[tri,[1,0,0],0],[tri,[2,0,0],1],[k4,[4,2,0,0],3]]) {
  assert.equal(rank(g,b),r);
  const rows=coverage(g,b,r+1);
  console.log(JSON.stringify({b,rank:r,next:rows.length,counter:rows.find(x=>!x.proof.ok).take}));
}
