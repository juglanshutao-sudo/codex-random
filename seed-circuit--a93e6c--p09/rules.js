/* Original shared-pit game. The same pure transitions drive UI, AI and replay. */
const SeedCircuit = (() => {
  const rounds = 8;
  const crops = ['青豆', '金粟'];
  const initial = [3, 1, 4, 2, 2, 3, 1, 4];
  const orders = [
    {name:'青豆小包', cost:[2,0], vp:3}, {name:'双籽拼袋', cost:[1,1], vp:4},
    {name:'磨坊配粮', cost:[1,3], vp:8}, {name:'金粟小包', cost:[0,2], vp:3},
    {name:'育苗礼盒', cost:[2,2], vp:8}, {name:'春播筹备', cost:[3,1], vp:8},
    {name:'青豆整筐', cost:[3,0], vp:5}, {name:'金粟整筐', cost:[0,3], vp:5},
    {name:'田头拼盘', cost:[2,1], vp:6}, {name:'山谷杂粮', cost:[1,2], vp:6}
  ];
  function random(seed) {
    let n = seed >>> 0;
    return () => { n = (Math.imul(n, 1664525) + 1013904223) >>> 0; return n / 4294967296; };
  }
  function shuffle(items, rng) {
    const a = items.slice();
    for (let i=a.length-1;i>0;i--) {
      const j=Math.floor(rng()*(i+1));
      [a[i],a[j]]=[a[j],a[i]];
    }
    return a;
  }
  function start(seed=1) {
    if (!Number.isInteger(seed) || seed<1 || seed>0xffffffff) throw new Error('种号无效');
    const rng=random(seed), ids=orders.map((_,i)=>i);
    const board=seed===1?initial.slice():shuffle(initial,rng);
    const deck=(seed===1?[0,1,2,...shuffle(ids.slice(3),rng)]:shuffle(ids,rng)).concat(shuffle(ids,rng));
    return {seed, board, deck, market:deck.slice(0,3), cursor:3, turn:0, stock:[[0,0],[0,0]], vp:[0,0], spent:[0,0], log:[]};
  }
  const label=i=>'ABCDEFGH'[i];
  const score=(s,p)=>s.vp[p]+s.stock[p][0]+s.stock[p][1];
  const pits=s=>s.turn>=rounds*2?[]:s.board.map((n,i)=>n>0?i:-1).filter(i=>i>=0);
  function sow(s, pit) {
    if (!pits(s).includes(pit)) throw new Error('苗床不可播种');
    const board=s.board.slice(), n=board[pit], path=[];
    board[pit]=0;
    for (let step=1;step<=n;step++) {
      const next=(pit+step)%board.length;
      path.push(next); board[next]++;
    }
    const end=path.at(-1), count=board[end], crop=end%2;
    const take=count>=2 && count<=4 ? count-1 : 0;
    board[end]-=take;
    const stock=s.stock.map(a=>a.slice());
    stock[s.turn%2][crop]+=take;
    return {board, stock, pit, end, path, count, crop, take};
  }
  function choices(s, after) {
    const wallet=after.stock[s.turn%2];
    return [-1,...s.market.map((id,i)=>id!==null && orders[id].cost.every((n,c)=>wallet[c]>=n)?i:-1).filter(i=>i>=0)];
  }
  function finish(s,a,slot) {
    if (!choices(s,a).includes(slot)) throw new Error('合约未满足');
    const p=s.turn%2, stock=a.stock.map(x=>x.slice()), vp=s.vp.slice(), market=s.market.slice(), spent=s.spent.slice();
    let cursor=s.cursor, id=null;
    if (slot>=0) {
      id=market[slot];
      orders[id].cost.forEach((n,c)=>{stock[p][c]-=n;spent[c]+=n;});
      vp[p]+=orders[id].vp; market[slot]=s.deck[cursor++] ?? null;
    }
    const record={pit:a.pit,end:a.end,n:a.path.length,take:a.take,crop:a.crop,slot,id};
    return {...s,board:a.board,stock,vp,spent,market,cursor,turn:s.turn+1,log:s.log.concat(record)};
  }
  function move(s,pit,slot) { return finish(s,sow(s,pit),slot); }
  function moves(s) {
    return pits(s).flatMap(pit=>{
      const a=sow(s,pit);
      return choices(s,a).map(slot=>({pit,slot,state:finish(s,a,slot)}));
    });
  }
  function value(s, p) {
    let worth=score(s,p);
    if (s.turn===rounds*2) return worth;
    const best=Math.max(0,...s.market.filter(id=>id!==null).map(id=>{
      const o=orders[id], wallet=s.stock[p];
      const missing=o.cost.reduce((sum,need,i)=>sum+Math.max(0,need-wallet[i]),0);
      return (o.vp-o.cost[0]-o.cost[1])/(1+missing)**2;
    }));
    return worth+0.44*best;
  }
  // Unrevealed replacements stay unavailable for both sides of a forecast.
  // Do not copy private state: the seed is sufficient to reconstruct the deck.
  function publicPosition({board,market,turn,stock,vp}) {
    return {board,market,turn,stock,vp,deck:[],cursor:0,log:[],spent:[0,0]};
  }
  function bot(position, depth=2) {
    const s=publicPosition(position);
    const p=s.turn%2, actions=moves(s);
    if (!actions.length) throw new Error('本季已结束');
    let best=null, bestScore=-Infinity;
    for (const action of actions) {
      let v=value(action.state,p)-value(action.state,1-p);
      if (depth>1 && action.state.turn<rounds*2) {
        v=Math.min(...moves(action.state).map(reply=>value(reply.state,p)-value(reply.state,1-p)));
      }
      if (v>bestScore+1e-8) {bestScore=v;best=action;}
    }
    return {pit:best.pit,slot:best.slot};
  }
  function study(position,pit) {
    const s=publicPosition(position), p=s.turn%2, a=sow(s,pit);
    return choices(s,a).map(slot=>{
      const next=finish(s,a,slot);
      let response=null;
      if(next.turn<rounds*2){
        const reply=bot(next,1);
        const result=sow(next,reply.pit);
        response={...reply,end:result.end,take:result.take,crop:result.crop,
          order:reply.slot<0?null:next.market[reply.slot]};
      }
      const id=slot<0?null:s.market[slot];
      const cost=id===null?0:orders[id].cost.reduce((sum,n)=>sum+n,0);
      return {pit,slot,id,end:a.end,landed:a.count,harvest:a.take,crop:a.crop,
        stock:next.stock[p],vp:next.vp[p],afterScore:score(next,p),
        net:id===null?0:orders[id].vp-cost,response};
    });
  }
  function replay(seed,actions) {
    if (!Array.isArray(actions) || actions.length>rounds*2) throw new Error('棋谱无效');
    return actions.reduce((s,a)=>move(s,a[0],a[1]),start(seed));
  }
  return {rounds,crops,orders,label,start,score,pits,sow,choices,finish,move,moves,bot,study,replay,random};
})();
if (typeof module!=='undefined') module.exports=SeedCircuit;
