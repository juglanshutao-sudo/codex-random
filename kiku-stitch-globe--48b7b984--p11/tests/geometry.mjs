import assert from 'node:assert/strict';
import {example,compile,point,camera,visible,arc,dot} from '../model.mjs';
const d=example(),seg=compile(d),curve=arc([1,0,0],[0,1,0],64);
const maxError=Math.max(...curve.map(p=>Math.abs(Math.hypot(...p)-1)));
assert.ok(maxError<1e-9);
assert.ok(Math.abs(curve[32][0]-Math.SQRT1_2)<1e-9);
const horizon=visible(arc(point(0,0.4),point(0,1.4)),camera(0,0));
assert.equal(horizon.length,1);assert.equal(horizon[0].at(-1)[2],0);
assert.ok(horizon.flat().every(p=>p[2]>=0));
assert.equal(visible(arc(point(0,1.1),point(0,1.6)),camera(0,0)).length,0);
assert.equal(d.circumference/4,60);assert.equal(d.circumference/8,30);
for(let k=0;k<seg.length;k+=8){
  assert.deepEqual(seg[k].a,seg[k+7].b);
  assert.equal(new Set(seg.slice(k,k+8).map(x=>x.a.line)).size,8);
  for(let j=1;j<8;j++) assert.deepEqual(seg[k+j-1].b,seg[k+j].a);
}
assert.equal(seg[8].a.line-seg[0].a.line,1);
console.log(JSON.stringify({segments:seg.length,closedRounds:seg.length/8,arcSamples:65,maxNormError:maxError,midpoint:curve[32],horizonDepth:horizon[0].at(-1)[2],poleToEquatorMM:60,equatorIntervalMM:30},null,2));
