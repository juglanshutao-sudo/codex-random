'use strict';
const assert=require('node:assert/strict');
const test=require('node:test');
const P=require('./plate.js');
const O=require('./optics.js');
test('art has colored marks, title, and a physically dimensioned vector print',()=>{
  const doc=P.sample('bird');
  const ink=doc.pixels.filter(Boolean).length;
  assert.ok(ink>250);
  doc.signature='A < B & C';
  const m=O.mesh(doc.geometry), s=P.svg(doc,m);
  assert.match(s,/width="210mm" height="297mm"/);
  assert.match(s,/A &lt; B &amp; C/);
  assert.match(s,/id="scale-50mm" x1="15" x2="65"/);
  assert.ok(P.stats(doc,m).printed>250);
});
test('JSON cannot poison state with invalid geometry, ink or signature type',()=>{
  for(const mutate of [d=>d.geometry.eye=0,d=>d.geometry.radius='22',d=>d.pixels[1]=8,d=>d.pixels.pop(),d=>d.signature={},d=>d.version=50]) {
    const doc=P.sample('calibration'); mutate(doc);
    assert.throws(()=>P.validate(doc));
  }
});
test('mirror proof is recovered from projected paper quadrilaterals',()=>{
  const doc=P.sample('calibration'), mesh=O.mesh(doc.geometry);
  assert.deepEqual(P.proof(doc,mesh),doc.pixels);
});
