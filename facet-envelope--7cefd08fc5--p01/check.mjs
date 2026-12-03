import assert from 'node:assert/strict';
import fs from 'node:fs';
import {shape,at,sweep} from './model.mjs';
const fixture=JSON.parse(fs.readFileSync(new URL('./examples/square.json',import.meta.url)));
const axes=fixture.slice(0,4);
assert.equal(shape(axes).area,4);
for (const factor of [1e-50,1e-10,1,1e10,1e50]) {
  const result=shape(axes.map(r=>({...r,energy:factor})));
  assert.ok(Math.abs(result.area/(4*factor**2)-1)<1e-12);
}
assert.deepEqual(shape([...axes,{...axes[0],angle:360},{...axes[1],energy:2}]).active,[0,1,2,3]);
const tighter=shape([...axes,{...axes[0],energy:.5}]);
assert.equal(tighter.faces[0].length,0);
assert.equal(tighter.area,3);
assert.throws(()=>shape(axes.slice(0,3)),/Unbounded/);
assert.throws(()=>shape(axes.map(r=>({...r,energy:-1}))),/positive/);
assert.throws(()=>shape(axes.map(r=>({...r,angle:NaN}))),/finite/);
assert.throws(()=>at(axes,'absent',1),/Unknown/);
assert.throws(()=>sweep(axes,'Axial',2,1),/bounds/);
assert.ok(Math.abs(at(fixture,'Diagonal',1).area-8*(Math.SQRT2-1))<1e-12);
console.log('Analytic area, five energy scales, duplicate ties, tighter support, unbounded and malformed inputs passed.');
