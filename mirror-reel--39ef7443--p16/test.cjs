'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {tau,dimensions,solve}=require('./optics.js');
require('./drawing.js');
const near=(a,b,tol=1e-8)=>assert.ok(Math.abs(a-b)<tol, a+' differs from '+b);
let rays=0;
for(const n of [8,12,16]){
 const step=tau/n;
 for(const diameter of [100,120,140,160]){
   const d=dimensions(n,diameter);
   near(d.pitch*n,Math.PI*diameter);near(d.facet/(2*Math.tan(Math.PI/n)),diameter/4);
   assert(d.strip/2+6<=277 && d.facet*n+6<=277 && d.height+140<192);
   const page=MirrorArt.filmSheet(n,diameter,'marks');
   assert(page.includes('width="297mm" height="210mm"')&&page.includes('50 mm calibration'));
   assert.equal((page.match(/stroke-dasharray="1 1"/g)||[]).length,3);
   assert.equal((page.match(/scale\(-/g)||[]).length,n);
 }
 for(const eye of [-.6,0,.7]){
  for(let i=0;i<n;i++){
   const phase=eye+i*step;
   const center=solve(n,phase,eye);
   assert.equal(center.cell,i);assert.equal(center.facet,i);near(center.u,.5);
   assert(solve(n,phase,eye,-.04).u < center.u && center.u < solve(n,phase,eye,.04).u);
   for(const s of [-.4999,-.23,0,.23,.4999]){
    for(const o of [-.82,0,.82]){
     const hit=solve(n,phase+s*step,eye,o*.5*Math.tan(step/2));
     assert(hit);const [sx,sy]=hit.strip;
     near(Math.hypot(sx,sy),1);near(Math.hypot(...hit.incoming),Math.hypot(...hit.reflected));
     const dp=(v,w)=>v[0]*w[0]+v[1]*w[1];
     near(dp(hit.normal,hit.incoming),-dp(hit.normal,hit.reflected));assert(hit.u>=0 && hit.u<=1);
     if(o===0)assert.equal(hit.cell,i);rays++;
    }
   }
   const boundary=solve(n,phase+step/2,eye);assert(boundary && [i,(i+1)%n].includes(boundary.facet));
  }
 }
}
assert.throws(()=>dimensions(0,120));assert.throws(()=>dimensions(12,NaN));assert.throws(()=>dimensions(8,180));
if(process.argv.includes('--sample'))fs.writeFileSync('evidence/print-120mm.svg',MirrorArt.filmSheet(12,120,'fox'));
console.log('PASS 3 facet counts, 4 diameters, 3 viewing positions, '+rays+' traced rays and 108 centered selections; seams and reversed artwork verified.');
