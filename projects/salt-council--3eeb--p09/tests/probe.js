const G=require("../engine.js");
const assert=require("node:assert/strict");
const totals=[0,0,0], soleWins=[0,0,0], orders=[new Set(),new Set()];
const lines=[];
for(let n=0;n<36;n++){
  const history=[],seed="probe-"+n;
  G.season(seed).forEach((tide,i)=>{
    const ranked=[0,1,2,3].sort((a,b)=>tide.prices[b]-tide.prices[a]);
    const human=[0,0,0,0]; [4,3,1,0].forEach((v,j)=>human[ranked[j]]=v);
    const row=G.play(seed,history,human);
    assert(row.orders.every(a=>G.valid(a)));
    orders.forEach((s,j)=>s.add(row.orders[j+1].join(",")));
    history.push(row);
  });
  const scores=G.totals(history); scores.forEach((v,p)=>{totals[p]+=v; if(scores.filter(x=>x>=v).length===1) soleWins[p]++;});
  lines.push([seed,...scores]);
}
console.log(JSON.stringify({test:"每潮按盐价给 4/3/1/0 人；三方只有相同的八人",seasons:36,turns:216,totals,soleWins,distinctRivalOrders:orders.map(s=>s.size),raw:lines},null,2));
