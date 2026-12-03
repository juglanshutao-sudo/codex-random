/* Sim on six lamps. Shared by the offline page and the Node verification. */
(function (root) {
  'use strict';
  const lamps = [...'ABCDEF'];
  const edges = lamps.flatMap((a, i) => lamps.slice(i + 1).map(b => a + b));
  const bit = e => 1 << edges.indexOf(e);
  const pair = (a, b) => [a,b].sort().join('');
  const links = Object.fromEntries(edges.map(e => [e, lamps.filter(c => !e.includes(c)).map(c => ({
    sideMask: bit(pair(e[0], c)) | bit(pair(e[1], c)), name: [...e,c].sort().join('')
  }))]));
  function closures(mask, edge) {
    return links[edge].filter(t => (mask & t.sideMask) === t.sideMask).map(t => t.name).sort();
  }
  function fresh() { return { masks: [0,0], moves: [], lost: null, triangles: [] }; }
  function free(state) { return edges.filter(e => !((state.masks[0] | state.masks[1]) & bit(e))); }
  function play(state, edge) {
    if (state.lost !== null) throw Error('本局已封盘');
    if (!edges.includes(edge)) throw Error('未知航线');
    if ((state.masks[0] | state.masks[1]) & bit(edge)) throw Error('这条航线已占用');
    const p = state.moves.length % 2, masks = state.masks.slice();
    const triangles = closures(masks[p], edge);
    masks[p] |= bit(edge);
    return { masks, moves: [...state.moves, edge], lost: triangles.length ? p : null, triangles };
  }
  function replay(moves) { return moves.reduce(play, fresh()); }
  // Win as early as possible, otherwise delay defeat. Sorted edge order breaks ties.
  const memo = new Map();
  function rank(x) { return x.win ? 30 - x.line.length : x.line.length; }
  function best(s) {
    if (s.lost !== null) throw Error('残局搜索需要未封盘局面');
    const key = s.masks[0] * 32768 + s.masks[1];
    if (!memo.has(key)) {
      const variations = free(s).map(e => variation(s,e));
      memo.set(key, variations.reduce((a,b) => rank(a) >= rank(b) ? a : b));
    }
    return memo.get(key);
  }
  function variation(s,e) {
    const child = play(s,e);
    if (child.lost !== null) return { win:false, line:[e] };
    const tail = best(child);
    return { win:!tail.win, line:[e,...tail.line] };
  }
  function advise(s, random = Math.random) {
    const remaining = free(s), turn = s.moves.length % 2;
    if (remaining.length <= 8) return { exact:true, ...best(s) };
    // Opening heuristic: minimize opponent safe replies, then maximize own next safe choices.
    const safe = remaining.filter(e => !closures(s.masks[turn],e).length);
    const candidates = (safe.length ? safe : remaining).map(e => {
      const next = play(s,e), other = 1 - turn, rest = free(next);
      const countSafe = p => rest.filter(x => !closures(next.masks[p],x).length).length;
      return {e, score: countSafe(turn) - 5 * countSafe(other)};
    });
    const high = Math.max(...candidates.map(c => c.score));
    const tied = candidates.filter(c => c.score === high);
    return { exact:false, line:[tied[Math.floor(random() * tied.length)].e] };
  }
  function code(moves) { return 'TC1/' + moves.join('-'); }
  function decode(text) {
    const m = /^TC1\/((?:[A-F]{2}(?:-[A-F]{2})*)?)$/.exec(text.trim().toUpperCase());
    if (!m) throw Error('棋谱格式应为 TC1/AB-CD');
    const moves = m[1] ? m[1].split('-') : [];
    if (moves.length > 15) throw Error('棋谱超过 15 手');
    replay(moves);
    return moves;
  }
  const api = {lamps,edges,bit,pair,closures,fresh,free,play,replay,best,variation,rank,advise,code,decode};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.Curfew = api;
})(globalThis);
