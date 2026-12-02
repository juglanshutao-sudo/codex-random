/* Standalone spike. A bit is 1 when the warp end is above the inserted weft. */
const assert = require("node:assert/strict");
function block(upper) {
  return Array.from({length:4}, (_, p) => Array.from({length:4}, (_, e) => {
    if ((e % 2) !== (p % 2)) return Number(e % 2 === upper);
    return Number((e >> 1) === (p >> 1));
  }));
}
function recover(cross) {
  let upper;
  for (let p=0; p<4; p++) for(let e=0;e<4;e++) {
    if (p % 2 === e % 2) assert.equal(cross[p][e],Number((p >> 1) === (e >> 1)));
    else {
      const winner = cross[p][e] ? e % 2 : p % 2;
      if (upper === undefined) upper = winner;
      assert.equal(winner,upper);
    }
  }
  return upper;
}
for(let mask=0;mask<512;mask++) {
  const front = Array.from({length:9},(_,i)=>(mask >> i) & 1);
  const flip = a=>a.map((_,i)=>1-a[Math.floor(i/3)*3+2-i%3]);
  assert.deepEqual(flip(flip(front)),front);
  assert.deepEqual(front.map(x=>recover(block(x))),front);
}
const damaged = block(1); damaged[0][1] ^= 1;
assert.throws(()=>recover(damaged));
console.log(JSON.stringify({masks_3x3:512, tested_blocks:4608, tested_crossings:73728, flip_twice:true, cross_layer_mutation_rejected:true, all_A:block(0),all_B:block(1)},null,2));
