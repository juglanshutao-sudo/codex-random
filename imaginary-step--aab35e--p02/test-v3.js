"use strict";
const m=require("./model.js");
function check(ok,message){if(!ok)throw Error(message);}
const groups=m.alphaStudy();
let rows=0,correctReal=0,max64=0,max32=0;
for(const group of groups){
  const {x,alpha,precision,truth}=group;
  const expected=group.case==="tilted"?2*x+alpha:2*x;
  check(truth===2*x,"real truth");
  for(const r of group.rows){
    rows++;
    const diff=Math.abs(r.cs_b-expected);
    if(precision==="binary32")max32=Math.max(max32,diff);else max64=Math.max(max64,diff);
    const eps=precision==="binary32"?2**-23:2**-52;
    check(diff<=4*eps*Math.max(1,Math.abs(2*x),Math.abs(alpha)),"imaginary bias");
    check(Math.abs(r.cs_a-2*x)<=2*eps*Math.max(1,Math.abs(2*x)),"analytic control");
    check(r.fplus_a===r.fplus_b&&r.fminus_a===r.fminus_b&&r.central_a===r.central_b,"common real graph");
    correctReal++;
  }
  const [on,off]=group.directional;
  check(on.gap===(group.case==="tilted"?Math.abs(alpha):0),"real axis directional gap");
  check(off.gap===Math.abs(alpha),"off axis gap at y=1/8");
}
const r=m.run("tilted",2,"binary64",1).rows[18];
check(r.cs_a===4&&r.cs_b===5,"nonzero false derivative");
check(r.traces.b.every(n=>n.im!==0&&!n.lost),"loss is unnecessary");
check(m.run("invisible",2,"binary64",1).rows[18].cs_b===4,"false reassurance");
for(const bad of [NaN,Infinity,8.1,-9]){
  let rejected=false;try{m.run("tilted",2,"binary64",bad);}catch(e){rejected=true;}
  check(rejected,"alpha validation");
}
check(groups.length===60&&rows===1740&&m.matrix().length===18,"grid sizes");
console.log(JSON.stringify({settings:groups.length,rows,matching_real_endpoints:correctReal,max_binary64_abs_error_against_formula:max64,max_binary32_abs_error_against_formula:max32,main:{x:2,alpha:1,h:r.h,truth:r.truth,cs_b:r.cs_b,imaginaries:r.traces.b.map(n=>n.im)},invisible_directions:m.run("invisible",2).directional},null,2));

const subnormalPoint = require("./model.js").run("tilted", Number.MIN_VALUE, "binary64", 1).rows[18];
require("node:assert/strict").match(subnormalPoint.cs_relative_b, /^1[.]012.*e[+]323$/);
