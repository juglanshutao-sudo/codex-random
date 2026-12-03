'use strict';
const assert = require('node:assert/strict');
const g = require('../engine.js');
const triples = [];
for(const a of 'ABCDEF') for(const b of 'ABCDEF') for(const c of 'ABCDEF') if(a<b && b<c) {
  triples.push({name:a+b+c, sides:[a+b,b+c,a+c]});
}
// Separate full-colouring reference: read the three edge colours of every triple.
const index = new Map(g.edges.map((e,i)=>[e,i]));
let min=20, max=0, increments=0;
for(let mask=0;mask<32768;mask++) {
  const painted = e => (mask >> index.get(e)) & 1;
  const monochrome = triples.filter(t=>t.sides.every(e=>painted(e)===painted(t.sides[0])));
  assert(monochrome.length>0); min=Math.min(min,monochrome.length); max=Math.max(max,monochrome.length);
  for(const e of g.edges) if(!painted(e)) {
    const expected=triples.filter(t=>t.sides.includes(e)&&t.sides.every(x=>x===e||painted(x))).map(t=>t.name);
    assert.deepEqual(g.closures(mask,e),expected); increments++;
  }
}
const dual = 'AC EF BC CE AD DF BD AE AB'.split(' ');
assert.deepEqual(g.replay(dual).triangles,['ABC','ABD']); assert.throws(()=>g.replay([...dual,'DE']));
assert.throws(()=>g.decode('TC1/AB-AB')); assert.throws(()=>g.decode('TC1/BA'));
assert.deepEqual(g.decode(g.code(dual)),dual);
console.log(JSON.stringify({fullBinaryColourings:32768,triples:triples.length,monoCountRange:[min,max],incrementChecks:increments,doubleClosure:g.replay(dual),postTerminalRejected:true,codeRoundtrip:true},null,2));
