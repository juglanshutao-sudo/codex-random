(function (root, factory) {
  const api = factory();
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.Terrace = api;
})(globalThis, function () {
  'use strict';
  const E = 0, G = 1, T = 2;
  const adj = Array.from({length: 25}, () => []);
  const jumps = Array.from({length: 25}, () => []);
  function index(x, y) { return x < 0 || x > 4 || y < 0 || y > 4 ? -1 : 5 * y + x; }
  for (let p = 0; p < 25; p++) {
    const x = p % 5, y = Math.floor(p / 5);
    for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) {
      if ((!dx && !dy) || (dx && dy && (x + y) % 2)) continue;
      const next = index(x + dx, y + dy), far = index(x + 2 * dx, y + 2 * dy);
      if (next >= 0) adj[p].push(next);
      if (far >= 0) jumps[p].push([next, far]);
    }
  }
  function initial() {
    const board = new Array(25).fill(E);
    for (const p of [0, 4, 20, 24]) board[p] = T;
    return {board, turn:G, placed:0, taken:0};
  }
  function key(s) { return s.board.join('') + '/' + s.turn + '/' + s.placed; }
  function moves(s, side = s.turn) {
    const result = [], b = s.board;
    if (side === G && s.placed < 20) {
      for (let to = 0; to < 25; to++) if (!b[to]) result.push({from:-1, to, over:-1});
      return result;
    }
    for (let from = 0; from < 25; from++) {
      if (b[from] !== side) continue;
      for (const to of adj[from]) if (!b[to]) result.push({from, to, over:-1});
      if (side === T) for (const [over, to] of jumps[from]) {
        if (b[over] === G && !b[to]) result.push({from, to, over});
      }
    }
    return result;
  }
  function next(s, m) {
    const board = s.board.slice();
    if (m.from >= 0) board[m.from] = E;
    if (m.over >= 0) board[m.over] = E;
    board[m.to] = s.turn;
    return {board, turn:3-s.turn, placed:s.placed+(m.from<0), taken:s.taken+(m.over>=0)};
  }
  function outcome(s, history = [], available) {
    if (s.taken >= 5) return {winner:T, reason:'capture'};
    if (!(available || moves(s)).length) return {winner:3-s.turn, reason:'blocked'};
    if (s.placed === 20 && history.length) {
      const k = key(s);
      let repeated = 0;
      for (const value of history) if (value === k && ++repeated >= 3) return {winner:0, reason:'repeat'};
    }
    return null;
  }
  function move(s, from, to, history = []) {
    const actions = moves(s);
    if (outcome(s, history, actions)) throw Error('棋局已结束');
    const m = actions.find(a => a.from === from && a.to === to);
    if (!m) throw Error('落点不合法');
    return next(s, m);
  }
  function restore(start, records) {
    const states = [start], history = [key(start)];
    for (const r of records) {
      if (!Array.isArray(r) || r.length !== 2) throw Error('棋谱损坏');
      const s = move(states[states.length - 1], r[0], r[1], history);
      states.push(s);
      history.push(key(s));
    }
    return states;
  }
  function coord(i) { return 'ABCDE'[i % 5] + (5 - Math.floor(i/5)); }
  function pressure(s) {
    let walks = 0, leaps = 0, trapped = 0, centre = 0;
    for (let p = 0; p < 25; p++) if (s.board[p] === T) {
      const choices = adj[p].filter(q => !s.board[q]).length;
      const captures = jumps[p].filter(([q,r]) => s.board[q] === G && !s.board[r]).length;
      walks += choices; leaps += captures; trapped += choices + captures === 0;
      centre += adj[p].length;
    }
    return {walks, leaps, trapped, centre};
  }
  function evaluate(s) {
    const p = pressure(s);
    return s.taken*235 + p.walks*4 + p.leaps*(s.turn === T ? 63 : 23)
      - p.trapped*(s.placed > 12 ? 60 : 33) + p.centre*2;
  }
  // Iterative deepening discards a partially searched root; the fixed node budget
  // makes the move reproducible on different machines.
  function choose(s, history = [], level = 'ridge') {
    const limits = level === 'trail' ? [2,1600] : [5,18000];
    const maxDepth = limits[0], budget = limits[1], budgetEnd = {};
    const seen = new Map();
    for (const k of history) seen.set(k, (seen.get(k) || 0) + 1);
    if (!seen.has(key(s))) seen.set(key(s), 1);
    let nodes = 0, completed = 0;
    const rootActions = moves(s);
    if (outcome(s, history, rootActions)) return {move:null, nodes, depth:0};
    let best = rootActions[0];
    function search(pos, depth, alpha, beta, ply) {
      if (++nodes > budget) throw budgetEnd;
      if (pos.taken >= 5) return 100000-ply;
      const list = moves(pos);
      if (!list.length) return pos.turn === G ? 100000-ply : -100000+ply;
      if (pos.placed === 20 && seen.get(key(pos)) >= 3) return 0;
      if (!depth) return evaluate(pos);
      const max = pos.turn === T;
      const children = list.map(m => {
        const n = next(pos, m);
        return {m, n, rank:evaluate(n)};
      }).sort((a,b) => max ? b.rank-a.rank : a.rank-b.rank);
      let value = max ? -Infinity : Infinity;
      for (const {n} of children) {
        const k = key(n), count = seen.get(k) || 0;
        seen.set(k, count+1);
        const v = search(n, depth-1, alpha, beta, ply+1);
        if (count) seen.set(k,count); else seen.delete(k);
        value = max ? Math.max(value,v) : Math.min(value,v);
        if (max) alpha = Math.max(alpha,value); else beta = Math.min(beta,value);
        if (alpha >= beta) break;
      }
      return value;
    }
    for (let depth = 1; depth <= maxDepth; depth++) {
      const ordered = [best, ...rootActions.filter(m => m !== best)];
      let choice = best, score = s.turn === T ? -Infinity : Infinity;
      try {
        for (const m of ordered) {
          const n = next(s,m), k = key(n), before = seen.get(k) || 0;
          seen.set(k,before+1);
          const v = search(n,depth-1,s.turn===T?score:-Infinity,s.turn===G?score:Infinity,1);
          if (before) seen.set(k,before); else seen.delete(k);
          if (s.turn===T ? v>score : v<score) {score=v; choice=m;}
        }
      } catch (error) { if (error === budgetEnd) break; throw error; }
      best = choice; completed = depth;
      if (Math.abs(score)>99000) break;
    }
    return {move:best, nodes:Math.min(nodes,budget), depth:completed};
  }
  return {G,T,E,adj,jumps,initial,key,moves,move,restore,next,outcome,pressure,choose,coord};
});
