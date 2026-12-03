"use strict";
const assert=require("node:assert/strict");
const {demo,parse,csv}=require("../data");
const {plan}=require("../core");
const first=demo.split("\n")[0],read=s=>parse(first+"\n"+s,"SCM",50);
const data=parse(demo,"SCM",50);
assert.equal(data.people.length,6);assert.equal(data.matched,6);assert.equal(data.excluded,1);
assert.equal(parse(demo,"LCM",50).people.length,1);
const rows=read('A,同名,SCM,50,100,,,,"round 1, lane 2"\r\nB,同名,SCM,50,,200,,,sheet\r\nA,同名,SCM,50,,,300,,"second ""timing"""');
assert.equal(rows.people[0].sources[2],'second "timing"');
assert.deepEqual(rows.people[0].times,[100,null,300,null]);
assert.ok(read('A,甲,SCM,50, , , , ,').people[0].times.every(x=>x===null));
for(const [row,re] of [
  ["A,甲,SCM,50,0,,,,data",/正整数/],["A,甲,SCM,50,10.05,,,,data",/百分秒/],
  ["A,甲,SCM,50,1,,,,",/来源/],["A,甲,SCM,50,1,,,,data\nA,甲,SCM,50,1,,,,other",/多条/],
  ["A,甲,SCM,50,1,,,,s\nA,乙,SCM,50,,2,,,s",/不同姓名/],["A,甲,50Y,50,1,,,,s",/池制/],
  ['A,甲,SCM,50,1,,,,"unclosed',/未闭合/]]) assert.throws(()=>read(row),re);
const same=Array.from({length:5},(_,i)=>({id:String(i),times:[10,10,10,10]}));
const chosen=plan(same,1,["4","3","2","1"]);assert.equal(chosen.main.count,120);
assert.deepEqual(chosen.main.legs.map(p=>p.id),["4","3","2","1"]);assert.deepEqual(chosen.winner.bench.map(p=>p.id),["0"]);
assert.throws(()=>plan(same,1,["0","0","1","2"]),/不同/);
assert.throws(()=>plan(same,1,["0","1","2","?"]),/不同/);
assert.ok(csv([["=1+1","quoted, title"]]).includes('"\'=1+1","quoted, title"'));
const many=Array.from({length:40},(_,i)=>({id:String(i).padStart(2,"0"),times:[100,100,100,100]}));
const before=performance.now();const big=plan(many,2);
assert.equal(big.main.count,40*39*38*37);assert.equal(big.winner.bench.length,1);
assert.equal(big.winner.allTies,36+630);
console.log("PASS course/distance filtering, duplicate names, per-stroke sources, quoted CSV, blanks, malformed rows");
console.log("PASS chosen tied starters, invalid picks, safe CSV cells, 40 swimmers; solve "+Math.round(performance.now()-before)+" ms");
