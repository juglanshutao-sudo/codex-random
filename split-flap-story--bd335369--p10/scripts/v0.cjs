const assert = require("node:assert/strict");
const story = require("../story.js"), compile = require("../mechanism.js");
const r = compile(story);
assert.deepEqual(r.stops.map(x => x.word), ["BRIDGE","I KEPT","A SEAT","FOR US","UPLAND"]);
for (const [i, f] of r.frames.entries()) {
  const g = r.frames[(i+1)%r.frames.length];
  assert(f.pos.every((p,k) => [0,1].includes((g.pos[k]-p+story.rings[k].length)%story.rings[k].length)));
}
for (const s of r.stops) assert(r.frames.slice(s.first,s.last+1).every(f => f.word === s.word));
console.log(JSON.stringify({stations:r.stops.map(({word,first,last,travel})=>({word,first,last,travel})), cycle:r.frames.length,arc:r.limit, tickMs:story.tickMs}, null, 2));
