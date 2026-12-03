"use strict";
const assert=require("node:assert/strict");
const {readFileSync}=require("node:fs");
const {parse}=require("../data");
const {assign,plan,fastestPage,pageSize}=require("../core");
const seven=parse(readFileSync(require.resolve("../examples/tied-starters.csv"),"utf8"),"SCM",50).people;
const main=assign(seven);
assert.deepEqual(fastestPage(seven,main).map(ids=>ids.join("")),["FDBC","FEBC"]);
for(const [i,worst] of [70,60].entries()){
 const sol=plan(seven,1,fastestPage(seven,main)[i]);
 assert.deepEqual([sol.winner.coverage,sol.winner.worst,sol.winner.total],[4,worst,140]);
}
const full=Array.from({length:40},(_,i)=>({id:String(i).padStart(2,"0"),times:[111,111,111,111]}));
const large=assign(full),last=fastestPage(full,large,large.count-1);
assert.equal(large.count,2193360);assert.deepEqual(last,[["39","38","37","36"]]);
assert.deepEqual(fastestPage(full,large,large.count),[]);
assert.throws(()=>fastestPage(full,large,-1));
let state=982;function rng(n){state=(Math.imul(state,1664525)+1013904223)>>>0;return Math.floor(state/2**32*n);}
for(let t=0;t<65;t++){
 const pool=Array.from({length:4+rng(4)},(_,i)=>({id:String(i),times:Array.from({length:4},()=>rng(4)?10+rng(2):null)}));
 const m=assign(pool),brute=[];
 function rec(ids,sum) {
   if(ids.length===4){if(sum===m.sum)brute.push(ids);return;}
   for(const p of pool)if(!ids.includes(p.id)&&p.times[ids.length]!=null)rec([...ids,p.id],sum+p.times[ids.length]);
 }
 rec([],0);
 const pages=[];for(let o=0;o<m.count;o+=pageSize)pages.push(...fastestPage(pool,m,o));
 assert.deepEqual(pages,brute);assert.equal(pages.length,m.count);
}
console.log("PASS exhaustive page identities on 65 seeded pools; rank 2,193,360 -> 39/38/37/36");
console.log("PASS FDBC coverage 4 worst 70 total 140; FEBC coverage 4 worst 60 total 140 (hundredths)");
