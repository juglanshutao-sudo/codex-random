'use strict';
const assert = require('node:assert/strict');
const G = require('../geometry.js');
const dist = ([x,y], [u,v]) => Math.hypot(x-u,y-v);
const hyperbolic = (p,q) => Math.acosh(1+2*dist(p,q)**2/((1-Math.hypot(...p)**2)*(1-Math.hypot(...q)**2)));
let maxError=0;
for (const sides of [5,6,7]) {
  const {mirrors}=G.mirrorSystem(sides);
  for (const [i,m] of mirrors.entries()) {
    const p=[.15,.2], q=[.31,-.18], next=mirrors[(i+1)%sides];
    assert.ok(Math.abs(m.x*m.x+m.y*m.y-m.radius*m.radius-1)<1e-12);
    assert.ok(Math.abs(dist([m.x,m.y],[next.x,next.y])**2-2*m.radius*m.radius)<1e-12);
    const inverse=G.point(m.map,G.point(m.map,p));
    const error=dist(p,inverse);
    maxError=Math.max(maxError,error);
    assert.ok(error<1e-13);
    assert.ok(Math.abs(hyperbolic(p,q)-hyperbolic(G.point(m.map,p),G.point(m.map,q)))<1e-12);
    assert.ok(dist(G.point(G.compose(m.map,next.map),p),G.point(m.map,G.point(next.map,p)))<1e-12);
  }
  const o=G.orbit(sides,5);
  assert.equal(G.orbit(sides,1).total,1+sides);
  assert.ok(o.duplicate>0 && o.culled>0);
  assert.ok(o.visible.every(({center})=> Math.hypot(...center)<1));
  console.log(JSON.stringify({sides,depth:5,total:o.total,visible:o.visible.length,culled:o.culled,duplicate:o.duplicate}));
}
console.log('Maximum double-reflection error:',maxError);
