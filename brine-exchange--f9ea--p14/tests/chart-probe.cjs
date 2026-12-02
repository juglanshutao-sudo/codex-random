const E=require('../exchange.js');
const w=E.chart(1847),o=w.orders[0],initial=E.start(w);
const policies=[];
for(let dst=1;dst<4;dst++) for(let load=0;load<=E.CAP;load++) for(const contract of [false,true]){
  try {
    let s=initial;
    if(load)s=E.move(w,s,['buy',load]);
    s=E.move(w,s,['sail',dst]);
    if(contract)s=E.move(w,s,['deliver',0]);
    if(s.hold[o.g])s=E.move(w,s,['sell',o.g,s.hold[o.g]]);
    policies.push({dst:w.ports[dst].name,load,contract,day:s.day,cash:s.cash});
  } catch(error) { if(!['舱位不足','卸契需要按期抵港并备齐货物','航费不足','现金不足'].includes(error.message))throw error; }
}
const best=policies.reduce((a,b)=>a.cash>b.cash?a:b);
if(!best.contract || best.load<=o.qty)throw Error('Contract plus backhaul should beat exact-fill on chart 1847');
console.log(JSON.stringify({scope:'All first-leg destinations × 0–8 units × contract or spot settlement, no wait, then liquidate on arrival',seed:1847,legal:policies.length,best,policies},null,2));
