"use strict";
const Wick = (() => {
  const codes = Array.from({length:1296},(_,n)=>
    [216,36,6,1].map(p=>1+Math.floor(n/p)%6).join(""));
  const counts = new Map(codes.map(code=>{
    const count = [0,0,0,0,0,0];
    for(const digit of code) count[Number(digit)-1]++;
    return [code,count];
  }));
  // Base 5 keeps the exact and misplaced counts in one byte.
  function feedback(a,b) {
    const x=counts.get(a), y=counts.get(b);
    if(!x || !y) throw Error("每串必须由 1–6 组成，共四位。");
    let exact=0,matched=0;
    for(let i=0;i<4;i++) if(a[i]===b[i]) exact++;
    for(let i=0;i<6;i++) matched+=Math.min(x[i],y[i]);
    return exact*5+matched-exact;
  }
  const limit=8, format="wick-replay/1";
  const indexes=new Map(codes.map((code,i)=>[code,i]));
  const rows=new Map();
  function table(guess) {
    if(!rows.has(guess)) {
      const row=Uint8Array.from(codes,other=>feedback(guess,other));
      rows.set(guess,row);
    }
    return rows.get(guess);
  }
  function secret(seed) {
    if(!Number.isInteger(seed)||seed<0||seed>0xffffffff) throw Error("场次须为 0 至 4294967295 的整数。");
    let n=seed>>>0;
    n=Math.imul(n^(n>>>16),0x85ebca6b);
    n=Math.imul(n^(n>>>13),0xc2b2ae35);
    return codes[((n^(n>>>16))>>>0)%codes.length];
  }
  function fresh(seed) {secret(seed);return {format,seed,turns:[]};}
  function phase(log) {
    if(log.turns.at(-1)?.exact===4) return "won";
    return log.turns.length===limit?"lost":"playing";
  }
  function narrow(pool,guess,mark) {
    const row=table(guess);
    return pool.filter(code=>row[indexes.get(code)]===mark);
  }
  function candidates(turns) {
    let pool=codes;
    for(const t of turns) pool=narrow(pool,t.guess,t.exact*5+t.near);
    return pool;
  }
  function play(log,guess) {
    if(phase(log)!=="playing") throw Error("本场已经落幕。");
    const mark=feedback(guess,secret(log.seed));
    const remaining=narrow(candidates(log.turns),guess,mark).length;
    return {...log,turns:[...log.turns,{guess,exact:Math.floor(mark/5),near:mark%5,remaining}]};
  }
  function verify(raw) {
    if(!raw || raw.format!==format || !Array.isArray(raw.turns) || raw.turns.length>limit)
      throw Error("回放格式或幕数无效。");
    let log=fresh(raw.seed);
    for(const [i,item] of raw.turns.entries()) {
      if(!item || !indexes.has(item.guess)) throw Error("第 "+(i+1)+" 幕的珠串无效。");
      log=play(log,item.guess);
      const t=log.turns.at(-1);
      if(t.exact!==item.exact||t.near!==item.near||t.remaining!==item.remaining)
        throw Error("第 "+(i+1)+" 幕的反馈或候选数与重算不符。");
    }
    return log;
  }
  function distribution(pool,guess) {
    const sizes=new Uint16Array(21), row=table(guess);
    for(const item of pool) sizes[row[indexes.get(item)]]++;
    return Array.from(sizes);
  }
  function candidateHint(pool) {
    if(pool.length===1) return pool[0];
    if(pool.length===codes.length) return "1122";
    let best=pool[0], worst=Infinity;
    for(const guess of pool) {
      const cost=Math.max(...distribution(pool,guess));
      if(cost<worst) {best=guess;worst=cost;}
    }
    return best;
  }
  // Compare all legal probes. Among equal worst buckets prefer a possible
  // solution, then the smallest code in the usual digit order.
  function hint(pool) {
    if(pool.length<=2) return pool[0];
    if(pool.length===codes.length) return "1122";
    const ids=pool.map(c=>indexes.get(c)), possible=new Set(pool);
    let best=pool[0], bound=pool.length;
    for(const guess of codes) {
      const row=table(guess), buckets=new Uint16Array(21);
      let peak=0;
      for(const id of ids) {
        const size=++buckets[row[id]];
        if(size>peak) peak=size;
        if(peak>bound) break;
      }
      if(peak<bound || (peak===bound && possible.has(guess) && !possible.has(best))) {
        bound=peak;best=guess;
      }
    }
    return best;
  }
  function forecast(pool,guess) {
    const sizes=distribution(pool,guess);
    return {sizes,worst:Math.max(...sizes),expected:sizes.reduce((s,n)=>s+n*n,0)/pool.length};
  }
  return {codes,feedback,limit,secret,fresh,phase,narrow,candidates,play,verify,distribution,hint,candidateHint,forecast};
})();
if(typeof module !== "undefined") module.exports=Wick;
