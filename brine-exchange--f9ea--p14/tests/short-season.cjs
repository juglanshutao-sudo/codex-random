// Exhaust the bounded two-passage variant. Leaving a harbour ends the turn.
// No waiting, every arrival liquidates, including a choice for each payable bill.
const assert=require('node:assert/strict');
const E=require('../exchange.js');
const w=E.chart(1847);
const outcomes={policies:0,won:0,lost:0,bestCash:null,bestActions:null};
function settleBills(state,index) {
  if(index===w.orders.length) {
    let s=state;
    for(const [g,n] of s.hold.entries())if(n)s=E.move(w,s,['sell',g,n]);
    return [s];
  }
  const options=[...settleBills(state,index+1)];
  const o=w.orders[index];
  if(!state.done.includes(index)&&state.port===o.dst&&state.day<=o.due&&state.hold[o.g]>=o.qty) {
    options.push(...settleBills(E.move(w,state,['deliver',index]),index+1));
  }
  return options;
}
function enumerate(s,legs) {
  if(legs===2) {
    const end=E.move(w,s,['close']);outcomes.policies++;outcomes[end.result]++;
    if(end.result==='won' && (outcomes.bestCash===null || end.cash>outcomes.bestCash)){
      outcomes.bestCash=end.cash;outcomes.bestActions=end.actions;
    }
    return;
  }
  for(let target=0;target<4;target++){
    if(target===s.port)continue;
    const leg=E.passage(w,s.port,target,s.day);
    if(s.day+leg.days>w.limit)continue;
    const g=w.ports[s.port].good;
    for(let load=0;load<=Math.floor(E.CAP/E.goods[g].weight);load++){
      if(load*E.price(w,s.port,s.day,g).ask+leg.fee>s.cash)continue;
      const loaded=load?E.move(w,s,['buy',load]):s;
      const arrival=E.move(w,loaded,['sail',target]);
      for(const split of settleBills(arrival,0)) enumerate(split,legs+1);
    }
  }
}
enumerate(E.start(w),0);
assert.ok(outcomes.won>0&&outcomes.lost>0);
assert.ok(outcomes.bestCash>=E.replay({format:'brine-1',seed:w.seed,actions:E.witness(w)}).cash);
console.log(JSON.stringify({seed:w.seed,variant:'Two passages exactly. No waiting; cash-only departure. Enumerate all affordable loading, destinations, delivery choices and liquidation on arrival.',...outcomes},null,2));
