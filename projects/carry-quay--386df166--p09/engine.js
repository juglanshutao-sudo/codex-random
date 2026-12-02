/* A finite, zero-sum, perfect-information game. Each increment advances
   the mixed-radix number, so the recursive search always terminates. */
const Quay = (() => {
  const bases = [2, 3, 3];
  const prizes = [1, 2, 3];
  const openings = [
    {name: '早班装船', digits: [1, 0, 0], tip: '从一份待转运的货物开始。'},
    {name: '空港启航', digits: [0, 0, 0], tip: '空仓起步，先手有两条保平路线。'},
    {name: '封轮残局', digits: [1, 1, 1], tip: '寻找主动封轮、赢下两分的路线。'},
    {name: '交班残局', digits: [1, 1, 0], tip: '及时封轮，是先手守住平局的唯一机会。'}
  ];
  function transfer(digits, wheel) {
    const next = digits.slice();
    const chain = [];
    for (let i = wheel; i < bases.length; i++) {
      next[i]++;
      if (next[i] < bases[i]) break;
      next[i] = 0;
      chain.push(i);
    }
    return {digits: next, chain, gain: chain.reduce((a, i) => a + prizes[i], 0), done: chain.includes(2)};
  }
  function create(opening = 0) {
    return {digits: openings[opening].digits.slice(), scores: [0, 0], seals: [true, true], player: 0, ban: -1, done: false, moves: []};
  }
  function play(state, wheel, seal = -1) {
    if (state.done || !Number.isInteger(wheel) || wheel < 0 || wheel > 2 || wheel === state.ban) throw Error('该轮不可操作');
    const result = transfer(state.digits, wheel);
    if (!Number.isInteger(seal) || seal < -1 || seal > 2 || (seal >= 0 && (!state.seals[state.player] || result.done))) throw Error('此时无法封轮');
    const scores = state.scores.slice(), seals = state.seals.slice();
    scores[state.player] += result.gain;
    if (seal >= 0) seals[state.player] = false;
    const move = {player: state.player, wheel, seal, gain: result.gain, chain: result.chain, digits: result.digits};
    return {digits:result.digits, scores, seals, player:1-state.player, ban:seal, done:result.done, moves:[...state.moves, move]};
  }
  const cache = new Map();
  function search(digits, ban, ownSeal, otherSeal) {
    const key = [digits.join(''),ban,+ownSeal,+otherSeal].join('/');
    if (!cache.has(key)) cache.set(key, Math.max(...options(digits,ban,ownSeal,otherSeal).map(m => m.value)));
    return cache.get(key);
  }
  function options(digits, ban, ownSeal, otherSeal) {
    const actions = [];
    for (let wheel = 0; wheel < 3; wheel++) {
      if (wheel === ban) continue;
      const next = transfer(digits, wheel);
      const seals = ownSeal && !next.done ? [-1,0,1,2] : [-1];
      for (const seal of seals) {
        const value = next.done ? next.gain : next.gain - search(next.digits,seal,otherSeal,ownSeal && seal < 0);
        actions.push({wheel, seal, value, gain:next.gain});
      }
    }
    return actions;
  }
  function ranked(state) {
    if (state.done) return [];
    return options(state.digits,state.ban,state.seals[state.player],state.seals[1-state.player])
      .sort((a,b) => b.value-a.value || a.seal-b.seal || b.gain-a.gain || a.wheel-b.wheel);
  }
  return {bases, prizes, openings, create, transfer, play, ranked, options};
})();
if (typeof module !== 'undefined') module.exports = Quay;
