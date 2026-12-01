/* Deterministic game rules; identical entry points in browsers and Node. */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.ButtonEscrow = api;
})(globalThis, function () {
  'use strict';
  const colors = ['coral', 'cobalt', 'pearl'];
  const lotCount = 7;
  const reserve = 3;
  const rates = [[2,0,1,1], [0,2,1,1]];
  const firstDeal = 1921;

  function makeDeal(seed) {
    if (!Number.isInteger(seed) || seed < 1 || seed > 999999) throw Error('Deal number must be between 1 and 999999.');
    let x = seed;
    function random(n) {
      x = (Math.imul(1664525, x) + 1013904223) >>> 0;
      return Math.floor(x / 4294967296 * n);
    }
    return Array.from({length:lotCount}, (_, i) => {
      const base = [0,0,0,0];
      const size = 2 + ((i + 1) % 3);
      for (let j=0; j<size; j++) base[random(colors.length)]++;
      return {base, spool: random(colors.length), fee: 1 + random(6)};
    });
  }

  function start() {
    return {lot:0, turn:0, passed:0, stock:[reserve,reserve], scores:[0,0]};
  }
  function pot(deal, s) {
    if (s.lot >= lotCount) return [0,0,0,0];
    const lot = deal[s.lot], amounts = lot.base.slice();
    amounts[lot.spool] += s.passed;
    amounts[3] += s.passed;
    return amounts;
  }
  function value(amounts, player) {
    return amounts.reduce((n,count,i) => n + count * rates[player][i], 0);
  }
  function claim(deal,s,player) {
    return value(pot(deal,s),player) - deal[s.lot].fee;
  }
  function apply(deal,s,action) {
    if (s.lot >= lotCount) throw Error('This deal is finished.');
    const next = {...s, stock:s.stock.slice(), scores:s.scores.slice(), turn:1-s.turn};
    if (action === 'take') {
      next.scores[s.turn] += claim(deal,s,s.turn);
      next.lot++;
      next.passed=0;
    } else if (action === 'pass') {
      if (!s.stock[s.turn]) throw Error('Your reserve is empty. Take the pot.');
      next.stock[s.turn]--;
      next.passed++;
    } else throw Error('Unknown move.');
    return next;
  }

  // Prior scores are additive. Memoize only the remaining game and its marginal score.
  function analyst(deal) {
    const memo = new Map();
    function forecast(s) {
      if (s.lot===lotCount) return 0;
      const key = [s.lot,s.turn,s.passed,...s.stock].join('/');
      if (memo.has(key)) return memo.get(key);
      const options = branches(s);
      const best = s.turn===0 ? Math.max(...Object.values(options)) : Math.min(...Object.values(options));
      memo.set(key,best);
      return best;
    }
    function branches(s) {
      const take = apply(deal,s,'take');
      const sign = s.turn===0 ? 1 : -1;
      const options = {take: sign*claim(deal,s,s.turn) + forecast(take)};
      if (s.stock[s.turn]) options.pass = forecast(apply(deal,s,'pass'));
      return options;
    }
    function pick(s) {
      const {take,pass} = branches(s);
      if (pass===undefined) return 'take';
      return (s.turn===0 ? pass>take : pass<take) ? 'pass' : 'take';
    }
    return {branches,pick,forecast};
  }
  function replay(seed, moves) {
    if (!Array.isArray(moves) || moves.length>lotCount+2*reserve) throw Error('Invalid move record.');
    const deal = makeDeal(seed);
    const states = [start()];
    for (const action of moves) states.push(apply(deal,states[states.length-1],action));
    return {deal,states};
  }
  return {colors,lotCount,reserve,rates,firstDeal,makeDeal,start,pot,value,claim,apply,analyst,replay};
});
