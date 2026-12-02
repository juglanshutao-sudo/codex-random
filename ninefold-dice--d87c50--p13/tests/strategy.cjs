"use strict";
const fs=require("node:fs"), assert=require("node:assert/strict");
const game=require("../engine.js"), odds=require("../analysis.js");
const examples={}, counts={spend:0,save:0,equal:0};
function retain(key,s,force=false){
  if(examples[key]&&!force)return;
  const p=odds.publicPosition(s);
  examples[key]={position:p, model:odds.compare(p),
    duelKeep:p.you===p.foe?0.5:Number(p.you>p.foe),
    duelRedraw:game.redrawChance(p.order[p.seen.length-1],p.foe)/12,
    replayThroughCast:game.pack(s)};
}
const initial=game.act(game.initial("TOUR-1"),{type:"draft",order:[0,2,1]});
retain("publishedOpening",initial);
for(let n=0;n<64;n++) for(const order of [[0,2,1],[1,0,3],[3,1,2]]) for(const policy of ["hold","tour"]){
  let s=game.initial("ODDS-"+n);
  while(s.phase!=="finish"){
    if(s.phase==="draft")s=game.act(s,{type:"draft",order});
    else if(s.phase==="result")s=game.act(s,{type:"next"});
    else {
      const p=odds.publicPosition(s), x=odds.compare(p), swing=x.redraw===null?0:x.redraw-x.keep;
      assert(x.keep >= -1e-12 && x.keep <= 1+1e-12);
      assert.equal(x.redraw===null,p.tokens===0);
      if(x.redraw!==null){
        assert(x.redraw>=-1e-12 && x.redraw<=1+1e-12);
        counts[Math.abs(swing)<1e-12?"equal":swing>0?"spend":"save"]++;
      }
      const chance=game.redrawChance(p.order[p.seen.length-1],p.foe)/12;
      const contested=p.won<2 && p.seen.length-1-p.won<2 && p.tables<2 && p.table-p.tables<2;
      if(contested && p.you<p.foe && chance>0 && swing<-.01)retain("saveWhileBehind",s);
      if(contested && p.tokens===1 && p.you<p.foe && swing>.06)retain("spendLastToken",s);
      if(p.table===2 && p.tables===1 && p.seen.length===3 && p.won===1 && p.you===p.foe)retain("decidingCoin",s);
      if(p.tokens===0 && contested)retain("emptyReserve",s);
      if(p.table===2 && p.tables===2 && p.tokens>0)retain("tourAlreadyWon",s);
      s=game.act(s,{type:policy==="tour" && swing>1e-12?"redraw":"keep"});
    }
  }
}
assert.equal(Object.keys(examples).length,6);
const result={model:"fixed draft, optimal remaining redraws, fair unseen draws",seeds:64,orders:3,policies:2,
    completedTours:384,completedDecisionStates:3456,countsAmongStatesWithReserve:counts,examples};
if(process.argv[2])fs.writeFileSync(process.argv[2],JSON.stringify(result,null,2)+"\n");
console.log(JSON.stringify(Object.fromEntries(Object.entries(examples).map(([k,v])=>[k,v.model])),null,2));
