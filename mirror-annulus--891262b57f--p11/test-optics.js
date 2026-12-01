'use strict';
const assert = require('node:assert/strict');
const test = require('node:test');
const O = require('./optics.js');
const g = {radius:22,height:52,distance:230,eye:170};
test('axial ray has a closed-form paper hit at a known height', () => {
  const q=O.trace(0,25,g);
  assert.equal(q.status,'ok');
  assert.ok(Math.abs(q.p[0])<1e-10);
  assert.ok(Math.abs(q.p[1]-(-22-25*(230-22)/(170-25)))<1e-9);
});
test('finite cylinder, silhouette, parallel ray and page clipping are handled',()=>{
  assert.equal(O.trace(150,25,g).status,'miss');
  assert.equal(O.trace(0,65,g).status,'height');
  assert.equal(O.trace(0,-2,g).status,'height');
  assert.equal(O.trace(0,170,{...g,height:190}).status,'horizon');
  assert.equal(O.trace(0,125,{...g,height:160}).status,'paper');
});
test('independent paper-to-eye path returns asymmetric targets in correct order',()=>{
  for(const x of [-17,0,13]) for(const z of [12,20,38]) {
    const ray=O.trace(x,z,g);
    assert.equal(ray.status,'ok');
    const m=O.forward(ray.p,g);
    assert.ok(m);
    assert.ok(Math.hypot(m[0]-x,m[1]-z)<1e-7);
  }
  assert.equal(O.forward([0,0],g),null);
  assert.equal(O.forward([0,110],g),null);
});
test('grazing incidence is explicitly outside printable domain',()=>{
  const tangentX=g.radius*(g.distance-g.radius)/Math.sqrt(g.distance**2-g.radius**2);
  assert.equal(O.trace(tangentX,20,g).status,'grazing');
});
