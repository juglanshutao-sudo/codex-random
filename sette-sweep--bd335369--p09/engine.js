/* Forty individual cards, 0..39. Each block of ten is one suit. */
"use strict";
const Scopa = (() => {
  const suits = ["金币","酒杯","宝剑","木桨"];
  const rank = id => id % 10 + 1;
  const suit = id => Math.floor(id / 10);
  const name = id => suits[suit(id)] + rank(id);
  const weights = [0,16,12,13,14,15,18,21,10,10,10];
  function randomFrom(seed) {
    let h = 2166136261;
    for (const ch of seed) h = Math.imul(h ^ ch.codePointAt(0),16777619);
    return () => {
      h = (h + 0x6d2b79f5) | 0;
      let t = Math.imul(h ^ h >>> 15, 1 | h);
      t ^= t + Math.imul(t ^ t >>> 7, 61 | t);
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  function deal(s) {
    for (let i=0;i<3;i++) for (const hand of s.hands) hand.push(s.stock.pop());
  }
  function start(seed) {
    if (typeof seed !== "string" || !seed.trim() || seed.length > 80) throw Error("种子须为 1–80 个字符");
    const random = randomFrom(seed);
    while (true) {
      const s = {seed,stock:Array.from({length:40},(_,i)=>i),hands:[[],[]],table:[],
        pile:[[],[]],sweeps:[[],[]],last:null,turn:0,history:[],done:false};
      for (let i=39;i>0;i--) {
        const j=Math.floor(random()*(i+1));
        [s.stock[i],s.stock[j]]=[s.stock[j],s.stock[i]];
      }
      deal(s);
      s.table=s.stock.splice(-4);
      if (s.table.filter(card=>rank(card)===10).length < 3) return s;
    }
  }
  function options(card, table) {
    const value=rank(card), equal=table.filter(t=>rank(t)===value);
    if (equal.length) return equal.map(t=>[t]);
    const found=[];
    function visit(from,left,chosen) {
      if (!left) { found.push(chosen); return; }
      for (let i=from;i<table.length;i++) {
        const t=table[i];
        if (rank(t)<=left) visit(i+1,left-rank(t),[...chosen,t]);
      }
    }
    visit(0,value,[]);
    return found.length ? found : [[]];
  }
  const same = (a,b) => a.length===b.length && a.every(x=>b.includes(x)) && new Set(b).size===b.length;
  function play(s,card,take) {
    const who=s.turn;
    if (s.done || !s.hands[who].includes(card) || !Array.isArray(take) ||
        !options(card,s.table).some(group=>same(group,take))) throw Error("该手取牌不符合规则");
    const h={who,card,take:[...take],sweep:false,leftovers:[]};
    s.hands[who].splice(s.hands[who].indexOf(card),1);
    const isLast=!s.stock.length && s.hands.every(hand=>!hand.length);
    if (take.length) {
      s.pile[who].push(card,...take); s.table=s.table.filter(t=>!take.includes(t)); s.last=who;
      if (!s.table.length && !isLast) { s.sweeps[who].push(card); h.sweep=true; }
    } else s.table.push(card);
    if (isLast) {
      if (s.last===null) throw Error("缺少最后收牌者");
      h.leftovers=s.table.splice(0); s.pile[s.last].push(...h.leftovers); s.done=true;
    } else if (s.hands.every(hand=>!hand.length)) deal(s);
    s.history.push(h); s.turn=1-who;
    return h;
  }
  function prime(cards) {
    const best=suits.map((_,i)=>cards.filter(c=>suit(c)===i).sort((a,b)=>weights[rank(b)]-weights[rank(a)])[0] ?? null);
    return {best,value:best.includes(null) ? null : best.reduce((v,c)=>v+weights[rank(c)],0)};
  }
  function score(s) {
    const players=s.pile.map((p,i)=>({count:p.length,coins:p.filter(c=>suit(c)===0).length,
      seven:p.includes(6)?1:0,prime:prime(p),sweeps:s.sweeps[i].length}));
    const values=players.map(p=>[p.count,p.coins,p.seven,p.prime.value??-1,p.sweeps]);
    const points=values.map((v,i)=>v.map((n,j)=>j===4?n:Number(n>values[1-i][j])));
    return {players,points,total:points.map(row=>row.reduce((a,b)=>a+b,0))};
  }
  // Explicit visibility boundary. The chooser has no seed, stock or opponent hand.
  function visible(s) {
    return {hand:s.hands[s.turn].slice(),table:s.table.slice(),pile:s.pile[s.turn].slice(),
      final:s.stock.length===0 && s.hands[s.turn].length+s.hands[1-s.turn].length===1};
  }
  function choose(v) {
    let best=null;
    for (const card of v.hand) for (const take of options(card,v.table)) {
      const after=take.length?v.table.filter(t=>!take.includes(t)):[...v.table,card];
      const gain=take.length?[card,...take]:[];
      const risk=after.reduce((sum,c)=>sum+rank(c),0);
      const upgrades=[...new Set(gain.map(suit))].reduce((n,i)=>{
        const old=Math.max(0,...v.pile.filter(c=>suit(c)===i).map(c=>weights[rank(c)]));
        const next=Math.max(old,...gain.filter(c=>suit(c)===i).map(c=>weights[rank(c)]));
        return n+next-old;
      },0);
      const value=gain.length + gain.filter(c=>suit(c)===0).length*2 + Number(gain.includes(6))*18 +
        Number(!after.length && !v.final)*12 - Number(risk>0 && risk<=10 && !v.final)*3 +
        upgrades*0.23 - Number(!take.length && card===6)*9;
      if (!best || value>best.value) best={card,take,value};
    }
    return best;
  }
  function record(s) {return {format:"sette-sweep/1",seed:s.seed,moves:s.history.map(({card,take})=>({card,take:[...take]}))};}
  function replay(file, n=file?.moves?.length) {
    if (file?.format!=="sette-sweep/1" || !Array.isArray(file.moves) || file.moves.length>36 ||
      !Number.isInteger(n) || n<0 || n>file.moves.length) throw Error("棋谱格式或手数不合法");
    const s=start(file.seed);
    for(let i=0;i<n;i++){
      const m=file.moves[i];
      try {play(s,m?.card,m?.take);} catch {throw Error("第 "+(i+1)+" 手不合法");}
    }
    return s;
  }
  return {suits,rank,suit,name,weights,start,options,same,play,prime,score,visible,choose,record,replay};
})();
if (typeof module!=="undefined") module.exports=Scopa;
