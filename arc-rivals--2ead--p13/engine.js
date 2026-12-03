/* Eight ordered holes, shared moves, independent beneficiaries. */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.ArcGame = api;
})(globalThis, function () {
  'use strict';
  const holes = [1,2,3,4,5,6,7,8];
  function canonical(pair) {
    if (!Array.isArray(pair) || pair.length !== 2 ||
        pair.some(v => !Number.isInteger(v) || v < 1 || v > 8) || pair[0] === pair[1]) {
      throw new RangeError('一针需要两个不同的 1–8 号孔。');
    }
    return [...pair].sort((a,b) => a-b);
  }
  function relation(first, second) {
    let [a,b] = canonical(first), [c,d] = canonical(second);
    if ([a,b].some(x => x === c || x === d)) throw new RangeError('两针不可共孔。');
    if (c < a) return relation([c,d],[a,b]);
    if (b < c) return 'apart';
    return b < d ? 'cross' : 'nest';
  }
  function stitch(history, pair) {
    if (history.length >= 4) throw new RangeError('四针已完局。');
    const ordered = canonical(pair);
    if (history.some(prev => prev.some(h => ordered.includes(h)))) throw new RangeError('已用孔不可再次落针。');
    return [...history, ordered];
  }
  function replay(list) {
    if (!Array.isArray(list)) throw new TypeError('棋谱必须是按顺序排列的孔对。');
    return list.reduce(stitch, []);
  }
  function ledger(history) {
    const pairs = [], score = {cross:0,nest:0,apart:0};
    history.forEach((pair, j) => {
      for (let i=0; i<j; i++) {
        const kind = relation(history[i],pair);
        pairs.push({i,j,kind});
        score[kind]++;
      }
    });
    return {pairs,score,margin:score.cross-score.nest};
  }
  function moves(history) {
    const free = holes.filter(h => !history.some(pair => pair.includes(h)));
    return free.flatMap((x,i) => free.slice(i+1).map(y => [x,y]));
  }
  const cache = new Map();
  function solve(history) {
    // A matching fixes all accrued scores, remaining holes, and the seat to move.
    const key = history.map(pair => pair.join('')).sort().join('.');
    if (cache.has(key)) return cache.get(key);
    const maximizing = history.length % 2 === 0;
    let result = null;
    for (const move of moves(history)) {
      const after = solve(stitch(history,move));
      if (!result || (maximizing ? after.margin > result.margin : after.margin < result.margin)) {
        result = {margin:after.margin,line:[move,...after.line]};
      }
    }
    if (!result) result = {margin:ledger(history).margin,line:[]};
    cache.set(key,result);
    return result;
  }
  return {holes,relation,stitch,replay,ledger,moves,solve};
});
