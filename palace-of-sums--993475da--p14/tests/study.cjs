const assert = require('node:assert/strict');
const E = require('../engine');
const campaign = require('../campaign');
const dawn=campaign[0], twins=campaign[3];
// O + O = R in base 7 admits every nonzero O locally. Keep the global unique solution private.
const cases=E.columnCases(twins,{},0);
assert.equal(cases.length,6);
assert.deepEqual(cases.map(c=>[c.a,c.b,c.digit,c.incoming,c.outgoing]),
  [[1,1,2,0,0],[2,2,4,0,0],[3,3,6,0,0],[4,4,1,0,1],[5,5,3,0,1],[6,6,5,0,1]]);
assert.deepEqual(E.columnCases(twins,{O:3,R:4},0),[]);
assert.ok(E.columnCases(twins,{T:3},0).every(c=>c.a!==3 && c.digit!==3));
assert.deepEqual(E.columnCases(dawn,{},0).map(c=>c.bindings),[{Y:0}]);
assert.deepEqual(E.columnCases(dawn,{Y:0,B:3},1).map(c=>[c.a,c.b,c.digit,c.incoming,c.outgoing,c.bindings]),[[3,3,2,0,1,{A:2}]]);
assert.deepEqual(E.columnCases(dawn,{},2).map(c=>[c.a,c.b,c.digit,c.incoming,c.outgoing]),[[0,0,1,1,0]]);
let assignments=0;
for(const p of campaign){
  const map=E.solve(p)[0];
  const partial={};
  for (const key of [undefined,...E.letters(p)]) {
    if(key) partial[key]=map[key];
    for (let i=0;i<E.columns(p).length;i++) {
      const col=E.columns(p)[i], audit=E.audit(p,map)[i],fits=E.columnCases(p,partial,i);
      assert.ok(fits.some(c=>c.incoming===audit.incoming && c.outgoing===audit.outgoing && c.a===(map[col[0]]??0) && c.b===(map[col[1]]??0) && c.digit===map[col[2]]));
      for(const row of fits) {
        const trial={...partial,...row.bindings};
        for(const [k,v] of Object.entries(trial)) assert.equal(E.validEntry(p,trial,k,v),'');
        assert.equal(row.a+row.b+row.incoming,row.digit+p.base*row.outgoing);
        assert.equal(i===0?row.incoming:0,0);
        assert.equal(i===E.columns(p).length-1?row.outgoing:0,0);
        assignments++;
      }
    }
  }
}
console.log('PASS '+assignments+' local cases across 7 chambers and partial histories, repeated letters, zero padding, leading zeroes, external reservations, incoming/outgoing boundaries, unit conflict and distinct local alternatives.');
