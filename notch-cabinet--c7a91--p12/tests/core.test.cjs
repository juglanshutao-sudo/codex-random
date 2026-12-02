const assert=require('node:assert/strict');
const C=require('../core.js');
const square=v=>[v.toString(2).padStart(4,'0').slice(0,2),v.toString(2).padStart(4,'0').slice(2)];
// The reference traverses output coordinates backwards, and enumerates both
// sides without eliminating periodic duplicates or common rotations/translations.
function oracleForms(rows,s,rot,shift){
 const n=rows.length, result=[];
 for(let a=0;a<(rot?4:1);a++)for(let dx=0;dx<(shift?n:1);dx++)for(let dy=0;dy<(shift?n:1);dy++){
   const out=[];
   for(let by=0;by<s;by++)for(let bx=0;bx<s;bx++){
     let sum=0;
     for(let y=by*n/s;y<(by+1)*n/s;y++)for(let x=bx*n/s;x<(bx+1)*n/s;x++){
       let u=(x-dx+n)%n,v=(y-dy+n)%n;
       for(let turn=0;turn<a;turn++)[u,v]=[v,n-1-u];
       sum+=Number(rows[v][u]);
     }
     out.push(sum);
   }
   result.push(out);
 }
 return result;
}
function units(a,b){return a.reduce((total,value,k)=>total+Math.abs(value-b[k]),0)}
let trials=[];
for(const s of [2,1])for(const rotate of [false,true])for(const shift of [false,true]){
 const forms=Array.from({length:16},(_,i)=>oracleForms(square(i),s,rotate,shift));
 for(let i=0;i<16;i++)for(let j=0;j<16;j++){
   let expected=Infinity;
   for(const a of forms[i])for(const b of forms[j])expected=Math.min(expected,units(a,b));
   const m=C.compare(square(i),square(j),s,rotate,shift);
   assert.equal(m.units,expected); assert.equal(units(m.a.sums,m.b.sums),expected);
   trials.push([s,+rotate,+shift,i,j,expected,m.units]);
 }
}
const original=['01000011','11110100','00100100','00000010','00000000','00010000','10000000','00000000'];
const equivalent=C.transform(original,1,3,5);
const close=C.compare(original,equivalent,8);
assert.equal(close.units,0);
assert(C.compare(original,equivalent,8,false,false).units>0);
const one=['10000000',...Array(7).fill('00000000')];
const target=['00100000',...Array(7).fill('00000000')];
assert.equal(C.compare(one,target,8,false,true).units,0);
const stripes=Array(8).fill('11110000'),checker=Array.from({length:8},(_,y)=>y%2?'01010101':'10101010');
assert(C.compare(stripes,checker,8).units>0);
assert.equal(C.compare(stripes,checker,1).units,0);
let seed=179;
function randomRows(){return Array.from({length:8},()=>Array.from({length:8},()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed>>>31}).join(''))}
let counterexample;
for(let k=0;k<30 && !counterexample;k++){
 const a=randomRows(),b=randomRows(), fine=C.compare(a,b,8), coarse=C.compare(a,b,2);
 const fa=C.coverage(C.transform(a,fine.a.turn,fine.a.dx,fine.a.dy),2);
 const fb=C.coverage(C.transform(b,fine.b.turn,fine.b.dx,fine.b.dy),2);
 if(units(fa,fb)>coarse.units)counterexample={a,b,fine,coarse,coarseUnitsAtFineWitness:units(fa,fb)};
 assert.equal(C.compare(b,a,2).units,coarse.units);
}
assert(counterexample);
const fs=require('node:fs'),path=require('node:path');
if(process.argv.includes('--evidence')){
 const dir=path.join(__dirname,'../evidence');
 fs.writeFileSync(path.join(dir,'v0-trials.csv'),'scale,rotate,shift,left,right,oracle,observed\n'+trials.map(t=>t.join(',')).join('\n')+'\n');
 fs.writeFileSync(path.join(dir,'v0-witness.json'),JSON.stringify({equivalent:close,collision:{native:C.compare(stripes,checker,8),onePixel:C.compare(stripes,checker,1)},counterexample},null,2)+'\n');
}
console.log('PASS:',trials.length,'exhaustive oracle comparisons; known isomorphisms, scale collision, witness counterexample and symmetry.');
