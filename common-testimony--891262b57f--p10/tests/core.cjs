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
// Blind exchange: the envelope carries only one author's positions. Equal printed
// strings with different line breaks or word boundaries must not be compatible.
const mother=F.blankCopy(alternate);
assert.deepEqual(mother.marks,[[],[]]);
const packet=F.roleFile(alternate,1);
assert.deepEqual(packet.positions,[1]);
assert.deepEqual(Object.keys(packet.mother).sort(),["lines","roles","title"]);
assert.throws(()=>F.mergeRole(mother,packet,1),/当前角色/);
const merged=F.mergeRole({...mother,marks:[[0],[]]},packet,0);
assert.deepEqual(merged.marks,[[0],[1]]);
assert.deepEqual(mother.marks,[[],[]]);
for(const lines of [[["舟舟"],["港"]],[["舟"],["舟","港"]],[["舟","门"],["港"]]]){
  assert.throws(()=>F.mergeRole({...mother,lines},packet,0),/不同/);
}
assert.throws(()=>F.mergeRole({...mother,title:"别题"},packet,0),/不同/);
assert.throws(()=>F.mergeRole({...mother,roles:["新称呼","乙"]},packet,0),/不同/);
for(const positions of [[1,1],[-1],[3],["1"]]){
  assert.throws(()=>F.mergeRole(mother,{...packet,positions},0),/越界/);
}
assert.throws(()=>F.mergeRole(mother,{...packet,side:"1"},0),/角色编号/);
assert.throws(()=>F.mergeRole(mother,alternate,0),/单人稿/);
assert.deepEqual(F.mergeRole(merged,packet,0),merged);
console.log("PASS private envelopes, exact source/token/line/title/role identity, sorted positions, partner-only idempotent merge");
