const E = require('../engine');
const assert = require('node:assert/strict');
let s=E.create();
console.log('initial row-3 preview',E.preview(s,'horizontal',14).unknown,'unmapped intervals');
assert.equal(E.apply(s,'probe',15),null);
console.log('after D3 probe, row-3 preview',E.preview(s,'horizontal',14).unknown,'unmapped intervals');
assert.deepEqual(E.preview(s,'horizontal',8).risk,['Trilobite','Ammonite']);
console.log('row-2 cut now visibly threatens', E.preview(s,'horizontal',8).risk.join(' and '));
for (const a of E.solution(s.groups)) assert.equal(E.apply(s,a.mode,a.cell),null);
assert.equal(s.ending,'complete'); console.log(s.log.join('\n'),'| shifts left',s.budget);
s=E.create(); E.apply(s,'horizontal',8);
assert.deepEqual(s.status,['broken','broken','lifted']); console.log('rushed cut',s.status.join('/'));
let distinct=new Set();
for(let i=0;i<256;i++){
  const b=E.create('STUDY-'+i);
  distinct.add(JSON.stringify(b.groups));
  const moves=E.solution(b.groups); assert.equal(moves.length,2);
  for(const m of moves) assert.equal(E.apply(b,m.mode,m.cell),null);
  assert.equal(b.ending,'complete');
}
console.log('seeded solutions: 256/256; distinct layouts:',distinct.size);
