"use strict";
const m=require("./model.js");
const sets=m.matrix();
let count=0;
const failed=[];
for(const g of sets)for(const r of g.rows){
  count++;
  const errs=[];
  if(r.central_a!==r.central_b||r.fminus_a!==r.fminus_b||r.fplus_a!==r.fplus_b)errs.push("real");
  if(r.cs_b!==0)errs.push("B");
  const reference=g.case==="exponential"?Math.exp(4*g.x)*Math.sin(4*r.h)/r.h:g.case==="square"?2*g.x:g.x<0?-1:1;
  if(Math.abs(r.cs_a-reference)>Math.abs(reference)*(r.precision==="binary32"?3e-7:3e-14))errs.push("A");
  if(errs.length)failed.push([g.case,g.x,g.precision,r.k,errs]);
}
const data={
  engine:"V8 isolate / JavaScript shared model",
  rows:count,failed,
  primary:sets.find(s=>s.case==="square"&&s.x===2&&s.precision==="binary64").rows[18],
  ranges:m.run().stable,
  first_both_endpoints_collapsed:Object.fromEntries(["binary64","binary32"].map(p=>[
    p,m.run("square",2,p).rows.find(r=>r.dx_minus===0&&r.dx_plus===0).k])),
  curvature:[2,5,20].map(k=>{const r=m.run("exponential",2).rows[k-2];return [k,r.truth,r.cs_error_a,r.central_error_a];})
};
console.log(JSON.stringify(data,null,2));
if(count!==522 || failed.length)process.exitCode=1;
