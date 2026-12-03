const assert = require("node:assert/strict");
const core = require("../engine.js"), corpus = require("../corpus.json");
const unique = new Set(), bodies = new Set();
let turns = 0;
for(let n = 1; n <= 4096; n++) {
  const code = core.address(n), body = core.poem(corpus,code);
  unique.add(code); bodies.add(JSON.stringify(body));
  assert.equal(core.index(code),n);
  assert.deepEqual(body, [...code].map((d,i) => corpus.leaves[+d - 1].lines[i]));
  for (let i=0; i<6; i++) for (const dir of [-1,1]) {
    const next = core.turn(code,i,dir), lines = core.poem(corpus,next);
    assert.equal(core.turn(next,i,-dir),code);
    assert.deepEqual(lines.flatMap((line,j) => line!==body[j] ? [j] : []),[i]);
    turns++;
  }
}
assert.equal(unique.size,4096); assert.equal(bodies.size,4096);
for(const code of [null,"","11111","1111111","000000","123454","１２３４１１","111111\n"]) assert.equal(core.valid(code),false);
for(const n of [0,4097,-1,2.5]) assert.throws(() => core.address(n));
console.log(JSON.stringify({addresses:unique.size,uniquePoems:bodies.size,bidirectionalTurns:turns,
 range:[core.address(1),core.address(4096)],invalidInputs:"rejected"},null,2));
