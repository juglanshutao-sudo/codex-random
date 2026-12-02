/* Pure rules. The browser and Node use the same replay validator and exact solver. */
(function (host) {
  'use strict';
  const FULL = 511;
  const ROUNDS = 3;
  const bits = Array.from({length: 10}, (_, i) => 1 << (i - 1));
  function tiles(mask) {
    return [1,2,3,4,5,6,7,8,9].filter(n => mask & bits[n]);
  }
  const open = Array.from({length: FULL + 1}, (_, mask) => tiles(mask));
  const sum = open.map(nums => nums.reduce((a,b) => a+b, 0));
  const scale = open.map(nums => 36n ** BigInt(nums.length));
  function newPolicy() {
    const chance = Array(FULL + 1).fill(0n);
    chance[0] = 1n;
    return {
      score: Array(FULL + 1).fill(0n),
      chance,
      moves: Array.from({length: FULL + 1}, () => Array.from({length: 13}, () => []))
    };
  }
  const points = newPolicy();
  const finish = newPolicy();
  const choices = points.moves;
  const diceCount = mask => sum[mask] <= 6 ? 1 : 2;
  // All successor values can be compared and averaged using the parent's denominator.
  const scaled = (values, child, parent) => values[child] * (scale[parent] / scale[child]);
  function compare(values,mask,a,b) {
    const x=scaled(values,mask ^ a,mask);
    const y=scaled(values,mask ^ b,mask);
    return x < y ? -1 : x > y ? 1 : 0;
  }
  function accumulate(policy, mask, move, weight) {
    const score = move ? scaled(policy.score,mask ^ move,mask) : BigInt(sum[mask]) * scale[mask];
    const chance = move ? scaled(policy.chance,mask ^ move,mask) : 0n;
    policy.score[mask] += weight * score / 36n;
    policy.chance[mask] += weight * chance / 36n;
  }
  for (let mask = 1; mask <= FULL; mask++) {
    for (let subset = mask; subset; subset = (subset - 1) & mask) {
      if (sum[subset] <= 12) choices[mask][sum[subset]].push(subset);
    }
    for (let roll = 1; roll <= 12; roll++) {
      const legal = choices[mask][roll];
      legal.sort((a,b) => compare(points.score,mask,a,b) || a-b);
      const byFinish = [...legal].sort((a,b) => compare(finish.chance,mask,b,a) ||
        compare(finish.score,mask,a,b) || a-b);
      finish.moves[mask][roll] = byFinish;
      const weight = BigInt(diceCount(mask) === 1 ? (roll <= 6 ? 6 : 0) : Math.max(0, 6 - Math.abs(7 - roll)));
      accumulate(points, mask, legal[0], weight);
      accumulate(finish, mask, byFinish[0], weight);
    }
  }
  function metric(values, mask) { return Number(values[mask]) / Number(scale[mask]); }
  function expected(mask) { return metric(points.score,mask); }
  function outlook(mask, goal) {
    const policy = goal === 'finish' ? finish : points;
    return {score:metric(policy.score,mask),chance:metric(policy.chance,mask)};
  }
  function ranked(mask, roll, goal) { return (goal === 'finish' ? finish : points).moves[mask][roll]; }
  function hash(seed) {
    let n = 2166136261;
    for (let i = 0; i < seed.length; i++) n = Math.imul(n ^ seed.charCodeAt(i), 16777619);
    return n >>> 0;
  }
  function dice(seed, round, turn, count) {
    let state = hash(JSON.stringify([seed, round, turn]));
    function face() {
      let u;
      do {
        state = (state + 0x6d2b79f5) >>> 0;
        let x = Math.imul(state ^ (state >>> 15), 1 | state);
        x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
        u = (x ^ (x >>> 14)) >>> 0;
      } while (u >= 4294967292);
      return 1 + u % 6;
    }
    return Array.from({length: count}, face);
  }
  function start(seed) {
    if (typeof seed !== 'string' || !seed.trim() || seed.trim().length > 40) throw Error('Seed must contain 1–40 characters.');
    return {version: 1, seed: seed.trim(), actions: ['roll']};
  }
  // Derive every board, die and score from the action stream; saves cannot supply dice or scores.
  function replay(record) {
    if (!record || record.version !== 1 || typeof record.seed !== 'string' || !record.seed.trim() ||
        record.seed !== record.seed.trim() || record.seed.length > 40 || !Array.isArray(record.actions) ||
        record.actions.length > 65 || record.actions[0] !== 'roll') throw Error('Invalid campaign.');
    const state = {seed: record.seed, round: 1, mask: FULL, phase: 'ready', rounds: [[]], scores: [], dice: [], target: 0};
    for (const action of record.actions) {
      const turns = state.rounds[state.round - 1];
      if (action === 'roll' && state.phase === 'ready') {
        const faces = dice(record.seed, state.round, turns.length + 1, diceCount(state.mask));
        const target = faces.reduce((a,b) => a+b, 0);
        state.dice = faces;
        state.target = target;
        turns.push({before: state.mask, faces, target, move: null});
        state.phase = choices[state.mask][target].length ? 'choose' : 'ended';
      } else if (Number.isInteger(action) && state.phase === 'choose' && choices[state.mask][state.target].includes(action)) {
        turns[turns.length - 1].move = action;
        state.mask ^= action;
        state.phase = state.mask ? 'ready' : 'ended';
      } else if (action === 'next' && state.phase === 'ended' && state.round < ROUNDS) {
        state.round++;
        state.rounds.push([]);
        state.mask = FULL;
        state.phase = 'ready';
        state.dice = [];
        state.target = 0;
      } else throw Error('Illegal campaign action.');
      if (state.phase === 'ended') state.scores.push(sum[state.mask]);
    }
    return state;
  }
  const api = {FULL,ROUNDS,tiles,sum,choices,expected,outlook,ranked,diceCount,dice,start,replay};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else host.Shutter = api;
})(globalThis);
