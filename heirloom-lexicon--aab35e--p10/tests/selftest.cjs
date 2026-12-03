"use strict";
const Ferry = require("../game.js");
function testGame(F){
let assertions=0;function check(x,why){if(!x)throw Error(why);assertions++}
function same(a,b){return JSON.stringify(a)===JSON.stringify(b)}
function throws(fn,msg){let threw=false;try{fn()}catch{threw=true}check(threw,msg)}
const coverage=[];
for(let mask=1;mask<=6;mask++){
 const ids=F.plan(mask),rest=F.all.filter(i=>!ids.includes(i));const report={mask,seen:ids.map(F.code),unseen:rest.map(F.code)};
 for(const group of [ids,rest]){
  const a=group.map(F.attrs);check(group.length===6,'partition');
  check(same([0,1,2].map(k=>new Set(a.map(row=>row[k])).size),[3,2,2]),'field coverage');
  check(new Set(a.map(x=>x[1]+','+x[2])).size===4,'mark/seal independently observed');
  for(let s=0;s<3;s++){const shape=a.filter(r=>r[0]===s);check(shape.length===2&&shape[0][1]!==shape[1][1]&&shape[0][2]!==shape[1][2],'within-shape contrast')}
 }
 coverage.push(report);
}
const cases=[],aggregate={weave:[0,0],drift:[0,0],merge:[0,0]};let games=0,questions=0;
for(let p=0;p<2;p++){
 check(new Set(F.all.map(x=>F.attrs(x).join('/'))).size===12,'twelve unique cargo');
 for(const seed of [...Array(64).keys(),F.ports[p].seed,999999]){
  const control=F.simulate(p,"weave",seed);
  for(const mode of Object.keys(F.modes)){
   const g=F.simulate(p,mode,seed);games++;check(same(g,F.simulate(p,mode,seed)),'reproducibility');
   for(const [k,r] of g.rounds.entries()){
    check(r.tags.length===6&&r.next.length===6&&new Set(r.next).size===6,'six tags');check(r.orders.length===4&&new Set(r.orders.map(q=>q.id)).size===4,'distinct targets');
    check(r.orders.filter(q=>q.seen).length===2&&r.orders.every(q=>r.tags.some(t=>t.id===q.id)===q.seen),'seen split');
    check(same(r.orders.map(q=>q.id),control.rounds[k].orders.map(q=>q.id)),'shared targets');
    check(same(r.tags.map(t=>t.id),control.rounds[k].tags.map(t=>t.id)),'shared sampling');
    check(r.orders.every(q=>g.archive[k][q.id]===q.word),'orders from actual outgoing names');
    check(r.tags.every(t=>same(Object.keys(t).sort(),['id','word'])&&g.archive[k][t.id]===t.word),'public handoff projection');
    check(r.edges.every(list=>list.every(e=>r.tags.some(t=>t.id===e.id))),'only observed sources cited');
    const recomputed={seen:0,unseen:0};r.orders.forEach((q,i)=>{questions++;if(r.answers[i]===q.id)recomputed[q.seen?'seen':'unseen']++});
    check(same(r.score,recomputed),'independent tally');if(mode==="weave")check(r.score.seen===2&&r.score.unseen===2,'full inference from six');
    aggregate[mode][0]+=r.score.seen;aggregate[mode][1]+=r.score.unseen;
   }
  }
 }
 for(const mode of Object.keys(F.modes)){const r=F.simulate(p,mode,F.ports[p].seed);cases.push({port:F.ports[p].name,seed:r.seed,mode,scores:r.rounds.map(g=>g.score)})}
}
const names=F.founder(0,'weave',12),ids=F.plan(1),hidden=F.all.filter(i=>!ids.includes(i));const tg=F.packet(names,ids);
const tamper=names.slice();hidden.forEach(i=>tamper[i]='unseen-only');check(same(tg,F.packet(tamper,ids)),'hidden founder entries cannot alter the public packet');check(same(F.learn(0,'weave',tg,23),F.learn(0,'weave',F.packet(tamper,ids),23)),'hidden entries cannot alter receiver model');
const custom=[0,1,2,3,4,5];check(F.packet(names,custom).length===6,'free handoff policy');const repeatOrders=F.orders(tg,names,12), repeatScore=F.score(repeatOrders,[0,0,0,0]);check(repeatScore.seen+repeatScore.unseen===repeatOrders.filter(q=>q.id===0).length,'repeat guesses count only matches');
for(const bad of [[0,0,1,2,3,4],[0,1,2,3,4],[0,1,2,3,4,12]])throws(()=>F.packet(names,bad),'invalid hand');
throws(()=>F.packet(names.slice(0,11),ids),'incomplete manifest');throws(()=>F.simulate(3,'merge',0),'invalid port');throws(()=>F.simulate(0,'bad',0),'invalid strategy');throws(()=>F.simulate(0,'weave',.2),'noninteger seed');throws(()=>F.simulate(0,'weave',-1),'negative seed');throws(()=>F.simulate(0,'weave',1000000),'large seed');throws(()=>F.score(F.orders(tg,names,12),[0,0,0]),'incomplete answers');throws(()=>F.score(F.orders(tg,names,12),[0,0,0,12]),'invalid cargo');
return {assertions,games,questions,coverage,cases,aggregate};
}
console.log(JSON.stringify(testGame(Ferry), null, 2));
