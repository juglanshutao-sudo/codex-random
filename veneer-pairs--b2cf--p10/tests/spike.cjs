const assert=require('node:assert/strict'), g=require('../geometry.js');
const c={baseT:0.85,inlayT:0.6,spacer:0,angle:25.679,kerf:.26,stack:'base',flush:'back',plane:'normal',slope:'out'};
const eps=(a,b,tol=1e-8)=>assert.ok(Math.abs(a-b)<tol,JSON.stringify({a,b}));
for(const radius of [12,28]){
  const r=g.fit(c),theta=c.angle*Math.PI/180;
  const hole=radius+.13/Math.cos(theta),insert=radius+.6*Math.tan(theta)-.13/Math.cos(theta);
  eps(r.gap,hole-insert); console.log('circle',radius,'hole',hole,'insert',insert,'gap',r.gap);
}
eps(g.fit({...c,angle:0}).gap,.26);
eps(g.fit(c).neutral,25.68,.01);
const reversed=g.fit({...c,stack:'insert',slope:'in'});eps(reversed.depth,.85);
const p=[[0,0],[20,0],[20,12],[0,12]];
assert.deepEqual(g.offset(p,1),g.offset([...p].reverse(),1).reverse());
assert.equal(g.seenAngle(32,true),148); assert.equal(g.side(c,true),'右');
const waist=[[0,0],[8,0],[8,4],[14,4],[14,0],[22,0],[22,10],[14,10],[14,5],[8,5],[8,10],[0,10]];
assert.notEqual(g.offsetIssue(waist,-.6),null);
console.log('zero bevel; neutral angle; swapped unequal layers; winding; reflection; collapsed waist OK');
