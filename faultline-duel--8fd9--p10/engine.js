// 浏览器与 Node 共用的纯规则引擎。坐标为每条岩样从左端开始的绝对切口位置。
(function (root) {
  'use strict';
  const sections = [
    {name:'赤峡露头', sizes:[8,7], locks:1, min:2, seed:27},
    {name:'潮汐台地', sizes:[8,9,7], locks:2, min:2, seed:73},
    {name:'玄武深谷', sizes:[10,11,9], locks:2, min:3, seed:109}
  ];
  function rng(seed) {
    let v = seed >>> 0;
    return () => { v = (Math.imul(1664525,v) + 1013904223) >>> 0; return v / 4294967296; };
  }
  function create(level=0,seed=sections[level]?.seed,mode='solo') {
    if (!Number.isInteger(level) || !sections[level] || !Number.isInteger(seed) || seed<0 || seed>999999 || !['solo','duo'].includes(mode)) throw Error('局号或对弈模式无效');
    return {format:'faultline/1',level,seed,mode,moves:[]};
  }
  function rocks(game) {
    const s=sections[game.level], random=rng(game.seed+game.level*1000003);
    return s.sizes.map(n => {
      const options=Array.from({length:n-2*s.min+1},(_,i)=>i+s.min);
      const locks=[];
      for(let j=0;j<s.locks;j++) locks.push(options.splice(Math.floor(random()*options.length),1)[0]);
      return {n,min:s.min,locks};
    });
  }
  function segments(game, records=game.moves) {
    return rocks(game).map((rock,r)=>{
      const bounds=[0,...records.filter(m=>m.r===r).map(m=>m.x).sort((a,b)=>a-b),rock.n];
      return bounds.slice(1).map((hi,i)=>({lo:bounds[i],hi,r,...rock}));
    });
  }
  function options(seg) {
    const xs=[];
    for (let x=seg.lo+seg.min;x<=seg.hi-seg.min;x++) if (!seg.locks.includes(x)) xs.push(x);
    return xs;
  }
  function moves(game) {
    return segments(game).flatMap(row=>row.flatMap(seg=>options(seg).map(x=>({r:seg.r,x,lo:seg.lo,hi:seg.hi}))));
  }
  function play(game,r,x) {
    const move=moves(game).find(m=>m.r===r && m.x===x);
    if (!move) throw Error('切口已断开、被锁定，或子段长度不足');
    return {...game,moves:[...game.moves,{r,x}]};
  }
  function validate(record) {
    if (!record || record.format!=='faultline/1' || !['level','seed','mode'].every(k=>Object.hasOwn(record,k)) || !Array.isArray(record.moves) || record.moves.length>32) throw Error('棋谱格式或长度无效');
    let game=create(record.level,record.seed,record.mode);
    record.moves.forEach((m,i)=>{
      if (!m || !Number.isInteger(m.r) || !Number.isInteger(m.x)) throw Error('第 '+(i+1)+' 手格式错误');
      try { game=play(game,m.r,m.x); } catch {throw Error('第 '+(i+1)+' 手为非法切口');}
    });
    return game;
  }
  function value(game) {
    const memo=new Map();
    function grundy(seg) {
      const key=[seg.r,seg.lo,seg.hi].join('/');
      if (memo.has(key)) return memo.get(key);
      const out=new Set(options(seg).map(x=>grundy({...seg,hi:x})^grundy({...seg,lo:x})));
      let g=0;
      while (out.has(g)) g++;
      memo.set(key,g);
      return g;
    }
    return segments(game).flat().reduce((v,seg)=>v^grundy(seg),0);
  }
  function best(game) {
    const legal=moves(game);
    return legal.find(m=>value(play(game,m.r,m.x))===0) || legal[0] || null;
  }
  // 在完整棋谱中按实战顺序找最早让出必胜局面的着手。
  // 双方均保持胜机时，用第一手正确保胜的实战切割教学。
  function lesson(game) {
    if (!game.moves.length || moves(game).length) return null;
    let before={...game,moves:[]}, firstKept=null;
    for (let index=0;index<game.moves.length;index++) {
      const recorded=game.moves[index];
      const actual=moves(before).find(m=>m.r===recorded.r && m.x===recorded.x);
      const after=play(before,actual.r,actual.x);
      const startValue=value(before);
      if (startValue!==0) {
        const missed=value(after)!==0;
        const sample={index,before,startValue,actual,missed,alternative:missed?best(before):actual};
        if (missed) return sample;
        if (!firstKept) firstKept=sample;
      }
      before=after;
    }
    return firstKept;
  }
  const api={sections,create,rocks,segments,options,moves,play,validate,value,best,lesson};
  if(typeof module!=='undefined' && module.exports) module.exports=api;
  else root.Faultline=api;
})(globalThis);
