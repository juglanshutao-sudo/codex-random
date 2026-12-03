const assert = require("node:assert/strict");
const compile = require("../mechanism.js"), authored = require("../story.js");
function verify(input) {
  const s = compile(input);
  for (let n = 0; n < s.frames.length; n++) {
    const frame = s.frames[n], next = s.frames[(n+1)%s.frames.length];
    assert.equal(frame.word, input.rings.map((r,i) => r[frame.pos[i]]).join(""));
    for (let i=0; i<6; i++) {
      const L = input.rings[i].length;
      assert([0,1].includes((next.pos[i]-frame.pos[i]+L)%L));
    }
  }
  for (const [i,snap] of s.stops.entries()) {
    assert.equal(s.frames[snap.first].word,snap.word);
    assert.equal(snap.last - snap.first+1, i===0 ? 2 : input.dwell);
    assert(s.frames.slice(snap.first,snap.last+1).every(f=>f.word===snap.word));
  }
  for (let k=0;k<6;k++) {
    const L=input.rings[k].length;
    let total=0;
    for (let n=1;n<=s.arrivalFrame;n++) total += (s.frames[n].pos[k]-s.frames[n-1].pos[k]+L)%L;
    assert.equal(s.limit[k], total);
  }
  return s;
}
const normal=verify(authored);
assert.deepEqual(normal.excluded,[]);
assert.deepEqual(normal.stops.slice(1,-1).map(x=>x.word),["I KEPT","A SEAT","FOR US"]);
const candidate = word=>({word,gloss:word,note:"test"});
// Early candidate is close to the end: keeping it would discard three feasible later words.
const synthetic = { ...authored, rings:Array(6).fill("ABCDEFGH"), start:"AAAAAA",end:"GGGGGG",
  cues:["FFFFFF","BBBBBB","CCCCCC","DDDDDD","HHHHHH","ZZZZZZ"].map(candidate)};
const alt=verify(synthetic);
assert.deepEqual(alt.stops.map(x=>x.word),["AAAAAA","BBBBBB","CCCCCC","DDDDDD","GGGGGG"]);
assert.deepEqual(alt.excluded,["FFFFFF","HHHHHH","ZZZZZZ"]);
const stationary=verify({...synthetic,start:"GGGGGG",end:"GGGGGG",cues:[]});
assert.equal(stationary.frames.length,9);
const invalid = {...authored,rings:["AABC",...authored.rings.slice(1)]};
assert.throws(()=>compile(invalid),/unique/);
assert.throws(()=>compile({...authored,end:"XXXXXX"}),/missing/);
console.log("PASS 42 cyclic frame edges; six outgoing arc budgets; 5 stop windows; competing cues; unreachable and absent cues; stationary route; invalid cassette and endpoint.");
