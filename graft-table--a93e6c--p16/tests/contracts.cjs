const assert=require('node:assert/strict');
const G=require('../engine');
const {oracle,moves}=require('./verify.cjs');

function frontier(s) {
  const free=new Set();
  for(const [p,t] of s.board.entries()) {
    if(!t) continue;
    for(let d=0;d<4;d++) {
      const n=G.neighbor(p,d);
      if((t.mask & 1<<d) && n>=0 && !s.board[n]) free.add(n);
    }
  }
  return free.size;
}
function sample(seed,style) {
  let s=G.start(seed);
  const prizes=[];
  for(let i=0;i<12;i++) {
    const season=Math.floor(i/3);
    const contracts=G.offers(seed,season);
    const market=contracts.findIndex(g=>['fruit','tips'].includes(g.key));
    const pick=style==='harvest'?market:1-market;
    const goal=contracts[pick];
    let best=-Infinity, choice;
    for(const action of [...moves(s),{rest:true}]) {
      const m=i%3===0 ? {...action,contract:pick} : action;
      const t=G.play(s,m);
      const a=G.stats(t);
      const progress=Math.min(1,a[goal.key]/goal.quota);
      const space=Math.min(5,frontier(t));
      const rank=a.total + progress*goal.points + t.sap*0.25 + space +
        (style==='harvest'? a.fruit*1.3 : a.depth+a.sites*3+a.cycles*3);
      if(rank>best) {best=rank;choice=t;}
    }
    s=choice;
    const ref=oracle(s);
    assert.deepEqual(G.stats(s),ref);
    if(s.turn%3===0) {
      const earned=ref[goal.key]>=goal.quota?goal.points:0;
      prizes.push(earned);
      assert.equal(s.awards[season],earned);
    }
    assert.deepEqual(G.decode(G.encode(s)),s);
  }
  return {score:G.stats(s),prizes,log:s.log};
}
assert.throws(()=>G.play(G.start(7),{rest:true,contract:2}));
assert.throws(()=>G.play(G.play(G.start(7),{rest:true,contract:1}),{rest:true,contract:0}));
const rows=[];
for(let seed=1;seed<=40;seed++) rows.push({seed,harvest:sample(seed,'harvest'),orchard:sample(seed,'orchard')});
const profiles={};
for(const style of ['harvest','orchard']) {
  const keys=['fruit','sites','cycles','contracts','total'];
  profiles[style]=Object.fromEntries(keys.map(key=>[key,rows.reduce((a,r)=>a+r[style].score[key],0)/40]));
}
const comparison=r=>Math.sign(r.harvest.score.total-r.orchard.score.total);
const wins={harvest:rows.filter(r=>comparison(r)>0).length,orchard:rows.filter(r=>comparison(r)<0).length,ties:rows.filter(r=>comparison(r)===0).length};
assert.throws(()=>G.decode('{"seed":1,"log":[{"rest":true,"face":1}]}'));
const old=require('../evidence/browser.json').replay;
assert.equal(G.stats(G.decode(JSON.stringify(old))).total,42);
const counterfactual=[];
for(const options of [[0,0,0,0],[1,1,1,1]]) {
  const moves=old.log.map((m,i)=>i%3===0?{...m,contract:options[i/3]}:m);
  const t=G.replay(old.seed,moves);
  counterfactual.push({options,awards:t.awards,score:G.stats(t).total});
}
assert.notEqual(counterfactual[0].score,counterfactual[1].score);
console.log(JSON.stringify({seeds:"1..40",refChecks:960,profiles,wins,counterfactual,
  examples:[rows.find(r=>comparison(r)>0),rows.find(r=>comparison(r)<0)].filter(Boolean)},null,2));
