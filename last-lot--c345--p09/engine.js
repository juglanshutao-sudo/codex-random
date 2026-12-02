/* Last Lot — deterministic, event-sourced auction. Works in browsers and Node. */
(function (root) {
  'use strict';
  const glazes = ['钴蓝', '朱砂', '青瓷'];
  const forms = ['瓶', '罐', '碗'];
  const lots = [
    ['潮汐瓶','Tide Vessel',0,0,5,32], ['折云罐','Folded Cloud',0,1,4,24], ['涟纹碗','Ripple Bowl',0,2,3,14],
    ['焰痕瓶','Ember Neck',1,0,4,36], ['朱月罐','Red Moon',1,1,5,27], ['落日碗','Afterglow',1,2,3,17],
    ['竹节瓶','Reed Stem',2,0,3,30], ['雾岭罐','Mist Ridge',2,1,4,21], ['雨池碗','Rain Pool',2,2,5,13]
  ].map(([name,en,glaze,form,base,height],id)=>({name,en,glaze,form,base,height,id}));
  const seats = ['你','陶研社','器形室'];
  const rules = ['每集齐三种不同釉色，得 9 分','每两件同釉色，得 7 分','每两件同器形，得 7 分'];
  function hash(text) {
    let n = 2166136261;
    for (const c of text) n = Math.imul(n ^ c.charCodeAt(0), 16777619);
    return n >>> 0;
  }
  function deck(seed) {
    let n = hash(seed), ids = lots.map(l=>l.id);
    for (let i=ids.length-1;i>0;i--) {
      n=(Math.imul(n,1664525)+1013904223)>>>0;
      const j=Math.floor((n/4294967296)*(i+1));
      [ids[i],ids[j]]=[ids[j],ids[i]];
    }
    return ids;
  }
  function portfolio(seat,ids,cash) {
    const counts=[0,0,0], base=ids.reduce((sum,id)=>{
      const l=lots[id]; counts[seat===2?l.form:l.glaze]++;return sum+l.base;
    },0);
    const bonus=seat===0 ? Math.min(...counts)*9 : counts.reduce((s,n)=>s+Math.floor(n/2)*7,0);
    const reserve=Math.floor(cash/2);
    return {base,bonus,reserve,total:base+bonus+reserve,counts};
  }
  function live(s,seat) {return portfolio(seat,s.items[seat],s.cash[seat]);}
  function marginal(s,seat,id) {
    return portfolio(seat,[...s.items[seat],id],s.cash[seat]).total-live(s,seat).total;
  }
  function newSale(seed) {
    if(typeof seed!=='string'||!seed.trim()||seed.length>40) throw Error('种子须为 1–40 字符');
    return {seed,order:deck(seed),cash:[36,36,36],items:[[],[],[]],round:0,phase:'bid',
      price:0,leader:-1,left:[false,false,false],trail:[],sales:[],actions:[]};
  }
  function offer(s,seat,amount) {
    s.price=amount;s.leader=seat;s.trail.push({seat,amount});
  }
  function drop(s,seat) {s.left[seat]=true;s.trail.push({seat,amount:0});}
  function ceiling(s,seat) {
    const id=s.order[s.round], l=lots[id], cur=live(s,seat);
    const key=seat===2?'form':'glaze', count=cur.counts[l[key]];
    const future=s.order.slice(s.round+1).filter(i=>lots[i][key]===l[key]).length;
    const option=(count%2===0 && future>0)?2.4:0;
    const taste=(hash(s.seed+'|'+seat+'|'+id)%301)/100-1.5;
    const funds=s.cash[seat], remaining=9-s.round;
    const pace=Math.max(0.58,Math.min(1.22,(funds+6)/(remaining*4.7)));
    return Math.min(funds,Math.max(1,Math.round((marginal(s,seat,id)*1.65+option+taste)*pace)));
  }
  function settle(s) {
    const id=s.order[s.round];
    if(s.leader>=0){s.cash[s.leader]-=s.price;s.items[s.leader].push(id);}
    s.sales.push({id,seat:s.leader,price:s.price,trail:s.trail.map(e=>({...e}))});
    s.phase='sold';
  }
  function answer(s) {
    // Human has acted. Advance clockwise until the next legal human decision or hammer.
    let seat=1;
    for(let turns=0;turns<150;turns++,seat=(seat+1)%3) {
      const challengers=[0,1,2].filter(i=>!s.left[i]&&i!==s.leader);
      if(!challengers.length) {settle(s);return;}
      if(s.left[seat]||seat===s.leader)continue;
      if(seat===0)return;
      if(s.price+1<=ceiling(s,seat))offer(s,seat,s.price+1);else drop(s,seat);
    }
    throw Error('竞拍未收敛');
  }
  function apply(s,action) {
    if(action==='next') {
      if(s.phase!=='sold')throw Error('尚未落槌');
      if(s.round===8)s.phase='end';
      else {s.round++;s.phase='bid';s.price=0;s.leader=-1;s.left=[false,false,false];s.trail=[];}
    } else {
      if(s.phase!=='bid'||s.left[0]||s.leader===0)throw Error('暂不能举牌');
      if(action==='pass')drop(s,0);
      else {
        if(!Number.isInteger(action)||action<=s.price||action>s.cash[0])throw Error('无效报价');
        offer(s,0,action);
      }
      answer(s);
    }
    s.actions.push(action);return s;
  }
  function record(s){return {format:'last-lot/1',seed:s.seed,actions:[...s.actions]};}
  function restore(data) {
    if(!data||data.format!=='last-lot/1'||!Array.isArray(data.actions)||data.actions.length>600)throw Error('存档格式无效');
    const s=newSale(data.seed);
    for(const a of data.actions)apply(s,a);
    return s;
  }
  const api={glazes,forms,lots,seats,rules,deck,newSale,portfolio,live,marginal,ceiling,apply,restore,record};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.Lot=api;
})(globalThis);
