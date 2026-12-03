/* Pure rules. Coordinates count across a row from zero. A move is [kind, fixed, target]. */
(function (root) {
  "use strict";
  const fresh = (w=5, h=5) => ({w,h,turn:0,pins:[true,true],tiles:[]});
  const cells = s => {
    const occ = Array(s.w*s.h).fill(-1);
    s.tiles.forEach(([p,a,b],i) => { occ[a]=i; occ[b]=i; });
    return occ;
  };
  const adjacent = (s,i,j) => j>=0 && j<s.w*s.h &&
    Math.abs(i%s.w-j%s.w)+Math.abs(Math.floor(i/s.w)-Math.floor(j/s.w))===1;
  function moves(s) {
    const occ=cells(s), out=[], step=s.turn===0 ? 1 : s.w;
    for (let a=0;a<occ.length;a++) {
      const b=a+step;
      if (occ[a]===-1 && adjacent(s,a,b) && occ[b]===-1) out.push(["p",a,b]);
    }
    if (s.pins[s.turn]) for (const [owner,a,b] of s.tiles) {
      if (owner!==s.turn) continue;
      const offset=Math.floor(a/s.w)===Math.floor(b/s.w) ? s.w : 1;
      for (const hinge of [a,b]) for (const d of [-offset,offset]) {
        const to=hinge+d;
        if (adjacent(s,hinge,to) && occ[to]===-1) out.push(["r",hinge,to]);
      }
    }
    return out;
  }
  function next(s,[kind,a,b]) {
    const tiles=s.tiles.slice(),pins=s.pins.slice();
    const piece=[s.turn,Math.min(a,b),Math.max(a,b)];
    if (kind==="p") tiles.push(piece);
    else {
      const idx=tiles.findIndex(t=>t[1]===a || t[2]===a);
      tiles[idx]=piece;
      pins[s.turn]=false;
    }
    return {...s,tiles,pins,turn:1-s.turn};
  }
  const same = (a,b) => Array.isArray(a) && a.length===3 && a.every((v,i)=>v===b[i]);
  function play(s,m) {
    if (!moves(s).some(x=>same(m,x))) throw Error("行动与当前局面不符");
    return next(s,m);
  }
  const key = s => [s.w,s.h,s.turn,...s.pins,...s.tiles.map(t=>t.join(".")).sort()].join("|");
  function solve(s,limit=60000) {
    const memo=new Map();
    let nodes=0;
    function value(state) {
      const k=key(state);
      if (memo.has(k)) return memo.get(k);
      if (++nodes>limit) throw RangeError("budget");
      const legal=moves(state);
      let best=-1;
      for (const m of legal) if (value(next(state,m))===-1) {best=1;break;}
      memo.set(k,best); return best;
    }
    try {
      const scores=moves(s).map(m=>({m,v:-value(next(s,m))}));
      return {exact:true,nodes,scores,move:(scores.find(x=>x.v===1)||scores[0])?.m||null};
    } catch (e) { if (!(e instanceof RangeError) || e.message!=="budget") throw e; return {exact:false,nodes}; }
  }
  function mobility(s,player) {
    const legal=moves({...s,turn:player});
    const count=legal.filter(m=>m[0]==="p").length;
    return count*4+Math.min(3,legal.length-count)+Number(s.pins[player]);
  }
  function estimate(s) {
    const player=s.turn;
    let move=null,best=-Infinity;
    for (const m of moves(s)) {
      const child=next(s,m), replies=moves(child);
      let score=1000;
      for (const reply of replies) {
        const after=next(child,reply);
        score=Math.min(score,moves(after).length ? mobility(after,player)-mobility(after,1-player) : -999);
      }
      if (score>best) {best=score;move=m;}
    }
    return {exact:false,move};
  }
  function advise(s) {
    if (s.w*s.h-2*s.tiles.length<=9) {
      const result=solve(s);
      if (result.exact) return result;
    }
    return estimate(s);
  }
  // Each row changes only the two resource bits. Never report an unproven win.
  function comparePins(state, limit=60000) {
    if (state.w * state.h - 2 * state.tiles.length > 9) return null;
    const budgets = [[true,true], [true,false], [false,true], [false,false]];
    return budgets.map(pins => {
      const variant = {...state,pins};
      const actual = pins.every((value,player) => value === state.pins[player]);
      const result = solve(variant,limit);
      if (!result.exact) return {pins,actual,exact:false};
      return {
        pins,actual,exact:true,
        legalCount:result.scores.length,
        winners:result.scores.filter(entry=>entry.v===1).map(entry=>entry.m)
      };
    });
  }
  const coord=(s,n)=>String.fromCharCode(65+n%s.w)+(1+Math.floor(n/s.w));
  const label=(s,[k,a,b])=>k==="p" ? '放 '+coord(s,a)+'–'+coord(s,b) : '轴 '+coord(s,a)+' → '+coord(s,b);
  const api={fresh,cells,adjacent,moves,play,same,key,solve,advise,comparePins,coord,label};
  if (typeof module!=="undefined" && module.exports) module.exports=api;
  else root.Hinge=api;
})(globalThis);
