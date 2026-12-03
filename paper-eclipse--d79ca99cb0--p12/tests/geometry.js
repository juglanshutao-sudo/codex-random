'use strict';
const assert=require('node:assert/strict'),E=require('../engine');
let checks=0;
for(let n=6;n<=16;n++){
  const s=E.example();
  s.frames=Array.from({length:n},(_,i)=>s.frames[i%12]);
  E.validate(s);
  const h=E.size(n)/2;
  assert(h/(E.R-h)<Math.tan(Math.PI/n));
  for(let i=-n;i<=2*n;i++){
    const centre=E.sample(n,i);
    assert.equal(centre.cell,(i%n+n)%n);
    assert(centre.open && !E.sample(n,i+.5).open);
    const half=Math.asin(.75/79)*n/(2*Math.PI);
    assert(E.sample(n,i+.99*half).open && !E.sample(n,i+1.01*half).open);
    checks++;
  }
  assert(E.sheet(s).includes('210mm') && E.proof(s).includes('repeatCount="indefinite"'));
}
for(const bad of [s=>{s.fps=0},s=>{s.frames.length=5},s=>{s.frames[1][0].points[0]=[-1,20]},s=>{s.title=''},s=>{s.frames[0][0].ink=['pine']}]) {
  const a=E.example();bad(a);assert.throws(()=>E.validate(a));
}
const s=E.example();s.title='<Cover & Proof>';assert(E.sheet(s).includes('&lt;Cover &amp; Proof&gt;'));
console.log(checks+' periodic geometry/gate cases (all counts 6–16), 5 malformed scores, escaped title: pass');
