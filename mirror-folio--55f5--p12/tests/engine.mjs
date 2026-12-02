import assert from 'node:assert/strict';
import {cast,defaults,geometries,nextEvent,trace} from '../engine.mjs';
const sq=[[-1,-1],[1,-1],[1,1],[-1,1]];
assert.equal(nextEvent(sq,[0,0],[1,1]).kind,'vertex');
assert.equal(nextEvent(sq,[0,-1],[1,0]).kind,'grazing');
assert.equal(nextEvent(sq,[0,0],[1,1e-12]).kind,'reflection');
const p=trace(sq,[0,0],[1,0],1000);
assert.equal(p.events.length,1000);
assert.deepEqual(p.events.slice(0,3).map(x=>x.point),[[1,0],[-1,0],[1,0]]);
let n=0, err=0, edgeErr=0;
for(const [geometry,spec] of Object.entries(geometries)) {
  for(const seed of [0,1,2718,4294967295]) {
    const s={...defaults,geometry,seed,depth:180};
    const rays=cast(s);
    assert.deepEqual(rays,cast(s));
    for(const ray of rays) {
      let last=ray.start;
      for(const e of ray.events) {
        assert.equal(e.kind,'reflection');
        const a=spec.vertices[e.edge], b=spec.vertices[(e.edge+1)%spec.vertices.length];
        const t=[b[0]-a[0],b[1]-a[1]], len=Math.hypot(...t);
        const step=[e.point[0]-last[0],e.point[1]-last[1]], dist=Math.hypot(...step);
        const v=step.map(x=>x/dist), w=e.direction;
        const tangentResidual=Math.abs(((v[0]-w[0])*t[0]+(v[1]-w[1])*t[1])/len);
        const normalResidual=Math.abs((-(v[0]+w[0])*t[1]+(v[1]+w[1])*t[0])/len);
        err=Math.max(err,tangentResidual,normalResidual,Math.abs(1-Math.hypot(...w)));
        edgeErr=Math.max(edgeErr,Math.abs((e.point[0]-a[0])*t[1]-(e.point[1]-a[1])*t[0])/len);
        last=e.point; n++;
      }
    }
  }
}
assert.ok(err<1e-10 && edgeErr<1e-10);
console.log(JSON.stringify({reflections:n,maxReflectionResidual:err,maxEdgeResidual:edgeErr,squareReturns:1000,vertex:'stopped',grazing:'stopped'},null,2));
