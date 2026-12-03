"use strict";
const assert = require("node:assert/strict");
const {cases, judge} = require("../src/model");
function compatible(c, level) {
  return judge(c, level).filter(row => !row.firstConflict).map(row => row.history);
}
function perms(xs) {
  if (!xs.length) return [[]];
  return xs.flatMap((x,i) => perms(xs.filter((_,j) => j !== i)).map(ys => [x,...ys]));
}
let failed=0;
function probe(title,actual,expected){
  console.log(title,JSON.stringify(actual),JSON.stringify(expected));
  try{assert.deepEqual(actual,expected);}catch{failed++;}
}
for (const [name,index] of [["harbour",0],["compass",1]]) {
  const c=structuredClone(cases[name]),expected=compatible(c,index+1);
  for (const points of perms(c.clues[index].value)) {
    c.clues[index].value=points;
    probe(name+" "+JSON.stringify(points),compatible(c,index+1),expected);
  }
  c.clues[index].value[0][1]++;
  probe(name+" one coordinate changed",compatible(c,index+1),[]);
}
const c=structuredClone(cases.harbour);
c.clues[0].value.push(c.clues[0].value[0]);
probe("extra duplicate",compatible(c,1),[]);
c.clues[0]={id:"T",kind:"bottomToTop",value:["M+","L−","R−"]};
probe("specified ordered stack",compatible(c,1),["LR"]);
c.clues[0].value.reverse();
probe("same layers reversed",compatible(c,1),[]);
console.log("failures",failed);
process.exitCode=failed?1:0;
