"use strict";
const fs=require("node:fs"), path=require("node:path"), assert=require("node:assert/strict");
const G=require("../engine.js"), out=process.argv[2] || null;
function save(name, data){if(out)fs.writeFileSync(path.join(out,name),JSON.stringify(data,null,2)+"\n");}
function run(seed, order, policy) {
  let s=G.initial(seed), frames=[s];
  while(s.phase!=="finish"){
    let a;
    if(s.phase==="draft")a={type:"draft",order};
    else if(s.phase==="result")a={type:"next"};
    else {
      const c=s.current, assist=policy==="rescue" && s.reserve && c.original<=c.enemy && G.redrawChance(c.you,c.enemy)>0;
      a={type:assist?"redraw":"keep"};
    }
    s=G.act(s,a);frames.push(s);
  }
  assert.equal(s.results.length,9);assert.equal(frames.length,22);
  assert.deepEqual(G.unpack(G.pack(s),true),frames);
  return s;
}
const ids=[0,1,2,3], orders=ids.flatMap(i=>ids.filter(j=>i!==j).flatMap(j=>ids.filter(k=>i!==k&&j!==k).map(k=>[i,j,k])));
const rows=[];
for(const order of orders){
  const openerOdds=ids.map(i=>G.chance(order[0],i));
  for(const policy of ["hold","rescue"]){
    const s=run("TOUR-1",order,policy), tables=G.tableWins(s.results);
    rows.push({order,policy,openerOdds,tables,duels:s.results.filter(r=>r.win).length,redraws:2-s.reserve});
  }
}
assert.equal(rows.length,48);
const bestPerOpener=ids.map(i=>Math.max(...rows.map(r=>r.openerOdds[i])));
assert(rows.every(r=>r.openerOdds.some((v,i)=>v<bestPerOpener[i])));
const controls=[
 ["loss",[0,2,1],"hold",false],["redraw-win",[0,2,1],"rescue",true],["draft-win",[0,1,2],"hold",true]
];
const summaries=controls.map(([name,order,policy,win])=>{
  const s=run("TOUR-1",order,policy);
  assert.equal(G.tableWins(s.results)>=2,win); save(name+".json",G.pack(s));
  return {name,order,policy,tables:G.tableWins(s.results),wins:s.results.map(r=>+r.win),redraws:2-s.reserve};
});
assert.throws(()=>G.initial("<b>"));
let s=G.initial("X");assert.throws(()=>G.act(s,{type:"draft",order:[1,1,3]}));assert.throws(()=>G.act(s,{type:"keep"}));
s=G.act(s,{type:"draft",order:[0,1,2]});assert.throws(()=>G.act(s,{type:"next"}));
s=G.act(s,{type:"redraw"});assert.throws(()=>G.act(s,{type:"redraw"}));s=G.act(s,{type:"next"});
s=G.act(s,{type:"redraw"});s=G.act(s,{type:"next"});assert.throws(()=>G.act(s,{type:"redraw"}));
assert.throws(()=>G.unpack(G.pack(s),true));assert.throws(()=>G.unpack({format:"X",actions:[]}));
for(let seed=0;seed<32;seed++)for(let t=0;t<3;t++)for(const o of orders){
  let line=G.lineup(String(seed),t,o);assert.equal(new Set(line).size,3);assert.equal(line[0],G.opener(String(seed),t));
}
const summary= {pairwiseNumerators:G.dice.map((_,i)=>ids.map(j=>G.chance(i,j))),pairwiseDenominator:72,bestPerOpener,orderCount:orders.length,sameSeedControls:summaries,raw:rows};
save("strategy.json",summary);
console.log(JSON.stringify({checkedOrders:orders.length,policies:2,bestPerOpener,sameSeedControls:summaries,checkedLineups:32*3*24}));
