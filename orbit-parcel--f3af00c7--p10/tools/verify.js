'use strict';
const assert=require('node:assert/strict'),E=require('../engine'),levels=require('../levels'),oracle=require('../evidence/v0/oracle');
const counts={zero:0,one:0,multiple:0};
for(let w=2;w<=3;w++){
 const h=3, centers=[];
 for(let y=0;y<2*h-1;y++)for(let x=0;x<2*w-1;x++)centers.push([x,y]);
 for(let a=0;a<centers.length;a++)for(let b=a+1;b<centers.length;b++){
   const p={w,h,cores:[centers[a],centers[b]]};
   try{E.base(p);}catch{continue;}
   const s=E.solve(p,undefined,10000),ref=oracle(p);assert.deepEqual(s.map(String).sort(),ref.map(String).sort());counts[ref.length===0?'zero':ref.length===1?'one':'multiple']++;
 }
}
const multi={w:3,h:3,cores:[[2,0],[2,2],[2,4],[0,2],[4,2]]};
// Independently enumerate this symmetric cross; adjacent corner assignments can turn two ways.
const m=oracle(multi);assert(m.length>=2);assert.equal(E.solve(multi,undefined,100).length,m.length);counts.multiple++;
console.log('Exhaustive cross-check:',counts);
for(const p of levels){
 const a=E.base(p),s=E.solve(p,a,2);assert.equal(s.length,1);assert.equal(E.check(p,s[0]),null);
 const relaxed=E.solve(p,a,1000,false);let hints=0,b=a;
 while(b.includes(-1)){const h=E.hint(p,b);assert.equal(h.kind,'forced');assert.equal(s[0][h.i],h.k);b=E.move(p,b,h.i,h.k).board;hints++;}
 assert.deepEqual(b,s[0]);console.log(p.id,'unique',s.length,'symmetric covers',relaxed.length,'paired steps',hints);
 if(relaxed.length>1){const bad=relaxed.find(x=>E.check(p,x));assert.match(E.check(p,bad),/分隔/);assert.equal(E.hint(p,bad).kind,'conflict');}
}
