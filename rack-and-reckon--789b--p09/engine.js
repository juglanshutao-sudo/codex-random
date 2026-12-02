/* Shared deterministic rules for the offline browser and replay checker. */
const Rack = (() => {
  const stages = [
    {name:'黄铜表盘', target:39, pitches:[1,2], values:[3,7,2,8,4,6,1,9,5,2,7,4], first:0},
    {name:'潮汐刻度', target:42, pitches:[1,2,3], values:[5,1,8,3,7,2,9,4,6,1,8,3,5,7], first:1},
    {name:'午夜校准', target:33, pitches:[2,3], values:[8,-2,5,9,1,6,-3,7,3,2,9,4,6,1], first:0}
  ];
  const blueprints = stages.map(stage => {
    const n = stage.values.length;
    const result = [];
    for (let start = 0; start < n; start++) for (const pitch of stage.pitches) {
      for (const dir of [1,-1]) {
        const cells = [0,1,2].map(i => (start + n + i * dir * pitch) % n);
        const points = stage.values[start] + cells.reduce((s,c) => s + stage.values[c], 0);
        const mask = cells.reduce((bits,c) => bits | 1 << c, 0);
        result.push({start,pitch,dir,cells,points,mask});
      }
    }
    return result;
  });
  function initial(stage=0) {
    return {stage, scores:[0,0], taken:[0,0], moves:[], turn:stages[stage].first};
  }
  function options(s) {
    if (s.moves.length === 4) return [];
    return blueprints[s.stage].filter(m => !(m.mask & (s.taken[0] | s.taken[1])));
  }
  function find(s,m) {
    return blueprints[s.stage].find(x => x.start===m?.start && x.pitch===m?.pitch && x.dir===m?.dir);
  }
  function reason(s) {
    if(s.moves.length===4) return '四手已落';
    if(!options(s).length) return '齿路锁死';
    return null;
  }
  function key(m) { return {start:m.start,pitch:m.pitch,dir:m.dir}; }
  function place(s,raw) {
    const m = find(s,raw);
    if (!m || s.moves.length >= 4 || (m.mask & (s.taken[0]|s.taken[1]))) throw Error('该落齿越界、重叠或发生在结算以后。');
    const scores = s.scores.slice(), taken = s.taken.slice();
    scores[s.turn] += m.points;
    taken[s.turn] |= m.mask;
    return {...s,scores,taken,turn:1-s.turn,moves:[...s.moves,key(m)]};
  }
  function distances(s) {
    return s.scores.map(x => Math.abs(x-stages[s.stage].target));
  }
  function margin(s,player) {
    const d = distances(s);
    return d[1-player] - d[player];
  }
  function value(s,player,alpha=-Infinity,beta=Infinity) {
    const moves = options(s);
    if (!moves.length) return margin(s,player);
    const maximize=s.turn===player;
    let best=maximize ? -Infinity : Infinity;
    for(const m of moves) {
      const v=value(place(s,m),player,alpha,beta);
      best=maximize ? Math.max(best,v) : Math.min(best,v);
      if(maximize) alpha=Math.max(alpha,best);
      else beta=Math.min(beta,best);
      if(beta<=alpha) break;
    }
    return best;
  }
  function computer(s) {
    const moves=options(s);
    let best=-Infinity, choice=null;
    for(const m of moves) {
      const v=value(place(s,m),s.turn,best,Infinity);
      if(v>best) { best=v; choice=m; }
    }
    return choice;
  }
  function analyze(s,chosen) {
    const next=place(s,chosen);
    const replies=options(next).sort((a,b)=>{
      const base=next.scores[next.turn]-stages[s.stage].target;
      return Math.abs(base+a.points)-Math.abs(base+b.points);
    });
    const locks=s.moves.length===3 ? [] :
      options(s).filter(m=>reason(place(s,m))==='齿路锁死');
    return {replies,locks};
  }
  function unpack(record) {
    if(record?.format!=='rack-reckon/1' || !['cpu','duo'].includes(record.mode) ||
       !Array.isArray(record.rounds) || record.rounds.length<1 || record.rounds.length>stages.length)
      throw Error('文件需要 rack-reckon/1 格式和一至三局棋谱。');
    return record.rounds.map((round,i) => {
      if(!Array.isArray(round) || round.length>4) throw Error('每局最多四手。');
      const s=round.reduce(place,initial(i));
      if(i<record.rounds.length-1 && !reason(s)) throw Error('未结算的棋局后不能开启下一局。');
      return s;
    });
  }
  function pack(states,mode) { return {format:'rack-reckon/1',mode,rounds:states.map(s=>s.moves.map(key))}; }
  return {stages,initial,blueprints,options,find,reason,place,distances,margin,value,computer,pack,unpack,key,analyze};
})();
if(typeof module!=='undefined') module.exports=Rack;
