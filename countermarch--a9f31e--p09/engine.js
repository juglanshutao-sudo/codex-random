/* The engine has no browser, clock, storage or random dependencies. */
const Tide = (() => {
  const SIZE = 7;
  const names = Array.from({length: 49}, (_, i) =>
    String.fromCharCode(65 + i % 7) + String(7 - Math.floor(i / 7)));
  const layouts = {
    strait: {name: '双灯浅滩', english: 'Twinlight Shoals', start: ['C3', 'E5'],
      water: ['A7','B7','A6','F7','G7','G6','A2','A1','B1','G2','F1','G1']},
    narrows: {name: '针眼海峡', english: 'Needle Sound', start: ['B4','F4'],
      water: ['A7','G7','A1','G1','D7','D6','D2','D1','C5','E3','A4','G4']},
    basin: {name: '满月海盆', english: 'Moon Basin', start: ['B2','F6'],
      water: ['A7','G7','A1','G1','D5','C4','E4','D3']}
  };
  const near = names.map((_, cell) => names.map((_, i) => i)
    .filter(i => cell !== i && Math.max(Math.abs(cell % 7 - i % 7),
                  Math.abs(Math.floor(cell / 7) - Math.floor(i / 7))) === 1));
  function initial(layout = 'strait') {
    if (!Object.hasOwn(layouts, layout)) throw Error('未知布局');
    const config = layouts[layout];
    const water = new Uint8Array(49);
    config.water.forEach(name => {water[names.indexOf(name)] = 1;});
    return {layout, water, pos:config.start.map(name => names.indexOf(name)), turn:0, ply:0};
  }
  function free(state, i) {
    return !state.water[i] && !state.pos.includes(i);
  }
  function legal(state, side = state.turn) {
    return near[state.pos[side]].filter(i => free(state, i));
  }
  function step(state, to) {
    if (!legal(state).includes(to)) throw Error('非法走子');
    const next = {...state, water:state.water.slice(), pos:state.pos.slice(),
      turn:1-state.turn, ply:state.ply+1};
    next.water[next.pos[state.turn]] = 1;
    next.pos[state.turn] = to;
    return next;
  }
  function distance(state, start) {
    const dist = new Uint8Array(49).fill(99), queue = [start];
    dist[start] = 0;
    for (let p = 0; p < queue.length; p++) {
      const from = queue[p];
      for (const to of near[from]) if (dist[to] === 99 && free(state, to)) {
        dist[to] = dist[from]+1;
        queue.push(to);
      }
    }
    return dist;
  }
  function estimate(state) {
    const side = state.turn;
    const a = distance(state, state.pos[side]);
    const b = distance(state, state.pos[1-side]);
    let territory = 0;
    for (let i = 0; i < 49; i++) territory += Math.sign(b[i] - a[i]);
    return 5*territory + 3*(legal(state,side).length - legal(state,1-side).length);
  }
  function search(state, depth = 3) {
    let nodes = 0;
    function probe(s, remaining, alpha, beta) {
      nodes++;
      const moves = legal(s);
      if (!moves.length) return -10000 + s.ply;
      if (!remaining) return estimate(s);
      let best = -Infinity;
      for (const to of moves) {
        best = Math.max(best, -probe(step(s, to), remaining-1, -beta, -alpha));
        alpha = Math.max(alpha, best);
        if (alpha >= beta) break;
      }
      return best;
    }
    let move = null, score = -Infinity;
    for (const to of legal(state)) {
      const value = -probe(step(state,to),depth-1,-Infinity,-score);
      if (value > score) {score = value; move = to;}
    }
    return {move, score: move === null ? -10000 + state.ply : score, nodes, depth};
  }
  function alternatives(state) {
    // Search each root move with its own open window so every reported score is exact
    // at the stated horizon, including moves an ordinary root search could prune.
    return legal(state).map(move=>{
      const child=step(state,move);
      const reply=search(child,2);
      const end=reply.move===null?child:step(child,reply.move);
      return {move,reply:reply.move,score:-reply.score,
        ownExits:legal(end,state.turn).length,theirExits:legal(end,1-state.turn).length};
    }).sort((a,b)=>b.score-a.score);
  }
  function signature(payload) {
    let hash = 2166136261;
    for (const char of payload) hash = Math.imul(hash ^ char.charCodeAt(0),16777619);
    return (hash >>> 0).toString(16).padStart(8,'0');
  }
  function encode(layout, depth, moves) {
    const payload = ['TIDE1',layout,String(depth),moves.map(i => names[i]).join('.')].join('/');
    return payload + '/' + signature(payload);
  }
  function decode(input) {
    if (typeof input !== 'string' || input.length > 280) throw Error('棋谱长度无效');
    const parts = input.trim().split('/');
    if (parts.length !== 5 || parts[0] !== 'TIDE1') throw Error('棋谱格式不符');
    if (signature(parts.slice(0,4).join('/')) !== parts[4]) throw Error('校验码不符，请重新复制整段棋谱');
    const depth = Number(parts[2]);
    if (!['2','3','4'].includes(parts[2])) throw Error('搜索级别无效');
    const states = [initial(parts[1])], moves = [];
    for (const name of parts[3] ? parts[3].split('.') : []) {
      const to = names.indexOf(name);
      try {states.push(step(states.at(-1), to));}
      catch {throw Error('第 ' + (moves.length+1) + ' 手不符合走子规则');}
      moves.push(to);
    }
    return {layout:parts[1],depth,moves,states};
  }
  return {SIZE,names,layouts,initial,legal,step,search,alternatives,encode,decode,signature};
})();
if (typeof module !== 'undefined' && module.exports) module.exports = Tide;
