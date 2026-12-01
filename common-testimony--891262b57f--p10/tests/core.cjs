const assert=require('node:assert/strict'),fs=require('node:fs'),F=require('../core.js');
const d=F.validate(F.sample);
assert.deepEqual(F.subsets(d)[2],[14,15,16,17,18,19]);
assert.equal(F.reading(d,F.subsets(d)[2]),"那晚我看见了你举起的手。");
assert.deepEqual(F.validate(JSON.parse(JSON.stringify(d))),d);
const alternate={...d,lines:[["舟","舟"],["港"]],marks:[[0],[1]]};
assert.deepEqual(F.subsets(F.validate(alternate))[2],[]);
assert.deepEqual(F.positions(alternate).map(x=>[x.row,x.col]),[[0,0],[0,1],[1,0]]);
const full={...d,lines:[Array(60).fill("舟")],marks:[[],[]]};
assert.equal(F.positions(F.validate(full)).at(-1).row,9);
for(const invalid of [{lines:[]},{lines:[Array(61).fill("舟")]},{lines:[[" "]]},{lines:[["一二三四五六七八九"]]},{marks:[[0,0],[]]},{marks:[[30],[]]},{marks:[[-1],[]]},{roles:["甲",""]},{format:"?"}]){
  assert.throws(()=>F.validate({...d,...invalid}));
}
assert.deepEqual(F.validate({...d,marks:[[3,0,1],[]]}).marks[0],[0,1,3]);
assert.ok(F.transcript(d).includes("词位 15、16、17、18、19、20"));
console.log("PASS sample, repeated words, line mapping, JSON, 60-cell boundary, nine invalid records, ordered indices and transcript");
