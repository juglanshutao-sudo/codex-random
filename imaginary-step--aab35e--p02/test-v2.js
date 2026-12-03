"use strict";
const m=require("./model.js");
function check(ok,message){if(!ok)throw Error(message);}
const at=(name,x,k,p)=>m.run(name,x,p).rows[k-2];
const rows=[];
for(const [x,first] of [[1e-20,26],[1e-17,29],[1e-16,30]]){
  const result=m.run("square",x,"binary32");
  const firstZero=result.rows.find(r=>r.cs_a===0);
  check(firstZero.k===first,"underflow boundary "+x);
  const a=firstZero.traces.a.at(-1),b=firstZero.traces.b.at(-1);
  check(a.causes.includes("product_underflow") && !a.causes.includes("conjugate_pair"),"analytic cause");
  check(a.terms.left_unrounded!==0&&a.terms.left===0,"rounded product");
  check(b.causes.includes("product_underflow") && b.causes.includes("conjugate_pair"),"both causes");
  check(!b.causes.includes("opposite_terms_cancel"),"zero is not nonzero cancellation");
  check(firstZero.cs_relative_a===1 && firstZero.cs_relative_b===1,"relative scale");
  check(Math.abs(at("square",x,first,"binary64").cs_a-2*x)<=Math.abs(x)*1e-14,"binary64 control");
  rows.push({x,first,truth:result.truth,terms:a.terms});
}
const mid=at("square",2,20,"binary64");
check(mid.traces.b.at(-1).causes.includes("opposite_terms_cancel"),"structural vs numeric");
check(mid.cs_a===4&&mid.cs_b===0,"preregistered values");
check(at("square",0,20,"binary32").traces.a.at(-1).causes.includes("zero_linear_term"),"stationary point");
const tiny=m.run("exponential",-8,"binary64");
check(!tiny.stable.b.length&&JSON.stringify(tiny.relative_stable.b)==="[[2,30]]","relative versus preregistered threshold");
check(tiny.rows[18].cs_relative_b===1,"small slope relative error");
for(const [name,state] of [["square","zero_reference"],["absolute","no_derivative"]]){
  const x=m.run(name,0);
  check(x.relative_state===state&&x.rows[18].cs_relative_a===null&&!x.relative_stable.b.length,state);
}
console.log(JSON.stringify({underflow_boundaries:rows,small_exp_truth:tiny.truth,small_exp_relative_B:1},null,2));
