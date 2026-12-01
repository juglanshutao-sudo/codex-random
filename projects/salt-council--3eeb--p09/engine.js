"use strict";
const SaltGame = (() => {
  const fields = ["结晶台", "赤卤池", "潮汊口", "风车埕"];
  const codes = ["A", "B", "C", "D"];
  const houses = ["白鹭社", "赤帆行", "青堤会"];
  const tides = [
    {name:"初汛", prices:[6,4,3,5]}, {name:"东风", prices:[3,7,5,4]},
    {name:"晒潮", prices:[7,5,4,3]}, {name:"月满", prices:[4,3,7,5]},
    {name:"回澜", prices:[4,6,3,7]}, {name:"落潮", prices:[3,4,6,7]}
  ];
  const crew = 8, rounds = 6;
  function rng(seed) {
    let a=2166136261;
    for (const ch of String(seed)) a=Math.imul(a^ch.charCodeAt(0),16777619);
    return () => { a=(a+0x6D2B79F5)|0; let t=Math.imul(a^(a>>>15),1|a); t=(t+Math.imul(t^(t>>>7),61|t))^t; return ((t^(t>>>14))>>>0)/4294967296; };
  }
  function season(seed) {
    const deck=[...tides], rand=rng("tide:"+seed);
    for(let i=deck.length-1;i>0;i--){const j=Math.floor(rand()*(i+1)); [deck[i],deck[j]]=[deck[j],deck[i]];}
    return deck;
  }
  const allocations=[];
  for(let a=0;a<=crew;a++) for(let b=0;b<=crew-a;b++) for(let c=0;c<=crew-a-b;c++) allocations.push([a,b,c,crew-a-b-c]);
  function valid(a,partial=false) {
    return Array.isArray(a)&&a.length===4&&a.every(v=>Number.isInteger(v)&&v>=0&&v<=crew)&&(partial?a.reduce((s,x)=>s+x,0)<=crew:a.reduce((s,x)=>s+x,0)===crew);
  }
  function settle(prices, orders) {
    const gain=[0,0,0], links=[0,0,0], edges=[];
    const districts=prices.map((price,d)=>{
      const counts=orders.map(a=>a[d]), high=Math.max(...counts);
      const winners=high?counts.map((v,p)=>v===high?p:-1).filter(p=>p>=0):[];
      const award=winners.length?Math.floor(price/winners.length):0;
      winners.forEach(p=>gain[p]+=award);
      return {counts,winners,award};
    });
    districts.forEach((d,i)=>{
      const right=districts[(i+1)%4];
      if(d.winners.length===1&&right.winners.length===1&&d.winners[0]===right.winners[0]){
        links[d.winners[0]]+=2;
        edges.push({from:i,to:(i+1)%4,house:d.winners[0]});
      }
    });
    return {districts,links,edges,gain:gain.map((v,i)=>v+links[i])};
  }
  function tryTransfer(round,from,to) {
    if(![from,to].every(i=>Number.isInteger(i)&&i>=0&&i<4)||from===to||round.orders[0][from]===0)throw Error("请选择有盐工的出发区及另一处目标区。");
    const mine=[...round.orders[0]];
    mine[from]--; mine[to]++;
    return settle(round.tide.prices,[mine,round.orders[1],round.orders[2]]);
  }
  function randomOrders(rand,weights) {
    const order=[0,0,0,0], total=weights.reduce((a,b)=>a+b,0);
    for(let i=0;i<crew;i++){
      let n=rand()*total,d=0;
      while(d<3&&n>=weights[d]) n-=weights[d++];
      order[d]++;
    }
    return order;
  }
  function rival(seed, turn, p, tide, history) {
    const rand=rng(JSON.stringify([seed,turn,p])), values=tide.prices;
    const previous=history.length?history[history.length-1].orders[0]:[2,2,2,2];
    const forecast=Array.from({length:12},()=>[
      randomOrders(rand,values.map((v,d)=>1+v*0.18+previous[d]*0.55)),
      randomOrders(rand,values.map(v=>p===1?1+v*0.09:0.4+v*0.35))
    ]);
    let best=-Infinity, choice=allocations[0];
    for(const order of allocations) {
      let score=0;
      for(const [human,other] of forecast) {
        const res=settle(values,[order,human,other]);
        score+=res.gain[0]+(p===2?0.75:-0.25)*res.links[0];
      }
      score+=rand()*18+(p===1?order[values.indexOf(Math.max(...values))]*2:0);
      if(score>best){choice=order;best=score;}
    }
    return [...choice];
  }
  function play(seed, history, order) {
    if(!valid(order)||history.length>=rounds) throw Error("本潮需要恰好分配八名盐工。");
    const turn=history.length,tide=season(seed)[turn];
    const orders=[[...order],rival(seed,turn,1,tide,history),rival(seed,turn,2,tide,history)];
    return {turn,tide,orders,...settle(tide.prices,orders)};
  }
  function totals(history){return history.reduce((s,r)=>s.map((v,p)=>v+r.gain[p]),[0,0,0]);}
  function encode(seed, history, draft, stage){return {format:"salt-council",version:1,seed,moves:history.map(r=>r.orders[0]),draft:[...draft],stage};}
  function decode(obj){
    if(!obj||obj.format!=="salt-council"||obj.version!==1||typeof obj.seed!=="string"||!obj.seed.trim()||obj.seed.length>40||!Array.isArray(obj.moves)||obj.moves.length>rounds||!obj.moves.every(a=>valid(a))||!valid(obj.draft,true)||!["plan","reveal"].includes(obj.stage)) throw Error("潮册格式无效。");
    if((obj.stage==="reveal"&&obj.moves.length===0)||(obj.stage==="plan"&&obj.moves.length===rounds)||(obj.stage==="reveal"&&obj.draft.some(Boolean))) throw Error("潮册阶段与回合不符。");
    const history=[];
    for(const order of obj.moves) history.push(play(obj.seed,history,order));
    return {seed:obj.seed,history,draft:[...obj.draft],stage:obj.stage};
  }
  return {fields,codes,houses,crew,rounds,season,rng,valid,settle,tryTransfer,play,totals,rival,encode,decode};
})();
if(typeof module!=="undefined") module.exports=SaltGame;
