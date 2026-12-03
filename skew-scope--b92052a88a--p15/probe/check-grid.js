"use strict";
// Oracle uses flight time and coordinates, without neighbor registers.
const {simulate} = require("../engine");
const assert=require("node:assert/strict");
const conditions=[];
let framesChecked=0,cellsChecked=0,maskedRuns=0;
for(let m=1;m<=4;m++)for(let k=1;k<=4;k++)for(let n=1;n<=4;n++){
  for(const zero of [false,true]){
    const A=Array.from({length:m},(_,i)=>Array.from({length:k},(_,h)=>zero?0:((i*7+h*3+m)%9)-4));
    const B=Array.from({length:k},(_,h)=>Array.from({length:n},(_,j)=>zero?0:((j*5+h*2+n)%7)-3));
    const shifts=[null,...Array.from({length:m+n},(_,s)=>[s,-1]),...Array.from({length:m+n},(_,s)=>[s,1])];
    let maskedCases=0;
    for(const shift of shifts){
      const rowOffsets=Array(m).fill(0),colOffsets=Array(n).fill(0);
      if(shift){const [idx,v]=shift;if(idx<m)rowOffsets[idx]=v;else colOffsets[idx-m]=v;}
      const r=simulate({A,B,rowOffsets,colOffsets});
      const sums=A.map(()=>Array(n).fill(0));
      let firstDev=null,firstCross=null;
      for(const frame of r.frames){
        framesChecked++;
        for(let i=0;i<m;i++)for(let j=0;j<n;j++){
          const c=frame.cells[i][j], ideal=frame.t-i-j;
          const a=ideal-rowOffsets[i],b=ideal-colOffsets[j];
          const valid=u=>u>=0 && u<k;
          assert.deepEqual(c.a,valid(a)?{i,k:a,value:A[i][a]}:null);
          assert.deepEqual(c.b,valid(b)?{j,k:b,value:B[b][j]}:null);
          assert.equal(c.expectedK,valid(ideal)?ideal:null);
          const kind=valid(a)&&valid(b)? a!==b?"cross":a===ideal?"matched":"shifted" :
            valid(a)||valid(b)?"single":valid(ideal)?"gap":"idle";
          assert.equal(c.kind,kind);assert.equal(c.before,sums[i][j]);
          const product=valid(a)&&valid(b)?A[i][a]*B[b][j]:null;
          sums[i][j]+=product??0;assert.equal(c.product,product);assert.equal(c.acc,sums[i][j]);
          if(!firstDev && !["matched","idle"].includes(kind))firstDev={t:frame.t,i,j,kind};
          if(!firstCross && kind==="cross")firstCross={t:frame.t,i,j,kind};
          cellsChecked++;
        }
      }
      assert.deepEqual(r.firstDeviation,firstDev);assert.deepEqual(r.firstCross,firstCross);
      assert.deepEqual(r.actual,sums);
      for(let i=0;i<m;i++)for(let j=0;j<n;j++){
        const ref=A[i].reduce((sum,v,h)=>sum+v*B[h][j],0);
        assert.equal(r.expected[i][j],ref);
        const aligned=rowOffsets[i]===colOffsets[j];
        assert.deepEqual(r.missing[i][j],aligned?[]:Array.from({length:k},(_,h)=>h));
        assert.equal(r.masked[i][j],!aligned && sums[i][j]===ref);
        if(!shift)assert.equal(r.actual[i][j],ref);
      }
      if(r.masked.flat().some(Boolean))maskedCases++;
    }
    maskedRuns+=maskedCases;
    conditions.push({m,k,n,data:zero?"all-zero":"signed",runs:shifts.length,maskedCases});
  }
}
const common=simulate({A:[[1,2]],B:[[3],[4]],rowOffsets:[2],colOffsets:[2]});
assert.deepEqual(common.expected,common.actual);assert.equal(common.firstCross,null);
assert.equal(common.frames[2].cells[0][0].kind,"shifted");
assert.deepEqual(common.masked,[[false]]);
for(const bad of [null,{}, {A:[],B:[[1]]},{A:[[1],[1,2]],B:[[2]]},
  {A:[[1]],B:[[1],[2]]},{A:[[true]],B:[[1]]},{A:[[1]],B:[[1]],rowOffsets:[5]},
  {A:[[0]],B:[[1]],colOffsets:[]}]){
  assert.throws(()=>simulate(bad));
}
console.log(JSON.stringify({runs:conditions.reduce((s,c)=>s+c.runs,0),framesChecked,cellsChecked,
  maskedRuns,commonShift:common.firstDeviation,invalidRejected:8,conditions},null,2));
