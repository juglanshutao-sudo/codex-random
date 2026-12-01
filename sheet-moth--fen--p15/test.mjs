import assert from 'node:assert/strict';
import {lift,example,presets,readTrace} from './root.mjs';
for (const [i,n] of [1,2,0].entries()) {
  const doc=example(presets[i].id);
  for (const dir of [1,-1]) for(const s of [1,2]) {
    const {nodes,winding,invalidAt}=lift(dir===1?doc.points:doc.points.toReversed(),s);
    assert.equal(invalidAt,null); assert.equal(winding,dir*n || 0);
    assert.equal(nodes.at(-1).sheet, n%2 ? 3-s : s);
    for(const {z,w:[x,y]} of nodes) assert.ok(Math.hypot(x*x-y*y-z[0],2*x*y-z[1])<1e-12);
  }
  assert.deepEqual(readTrace(JSON.parse(JSON.stringify(doc))),doc);
  console.log(doc.name,'winding',n,'• forward/reverse × both starting sheets passed');
}
for (const points of [[[1,0],[-1,0]],[[0,0],[1,1]],[[1,0.04],[-1,0.04]]]) assert.notEqual(lift(points).invalidAt,null);
assert.equal(lift([[1,0],[0,1]]).winding,null);
assert.equal(lift([[1,0],[0,1]]).turns,0.25);
assert.throws(()=>readTrace({...example('island'),points:[[0,42]]}));
console.log('Segment guard, open arcs, schema and square residual passed.');
