(function () {
  'use strict';

  const capacities = Object.freeze([5, 3, 3]);
  const levels = [
    {
      id: 'morning', title: '清晨编组', optimum: 3,
      initial: [[2, 5, 3], [1, 4, 8], [6, 7]], target: [2, 1, 4, 5, 3]
    },
    {
      id: 'junction', title: '支线交会', optimum: 4,
      initial: [[1, 5, 3], [7, 8, 2], [6, 4]], target: [2, 4, 1, 5, 3]
    },
    {
      id: 'riverside', title: '河畔货列', optimum: 5,
      initial: [[5, 1, 7, 4], [2, 8], [6, 3]], target: [6, 8, 3, 7, 4]
    },
    {
      id: 'dusk', title: '黄昏换挂', optimum: 6,
      initial: [[1, 2, 6, 5], [4, 3], [8, 7]], target: [3, 7, 1, 6, 5]
    },
    {
      id: 'midnight', title: '午夜末班', optimum: 7,
      initial: [[1, 6, 3, 2, 7], [4], [8, 5]], target: [4, 5, 6, 2, 7]
    }
  ];

  function moves(state) {
    const options = [];
    for (let from = 0; from < capacities.length; from++) {
      for (let to = 0; to < capacities.length; to++) {
        if (from === to) continue;
        const limit = Math.min(3, state[from].length, capacities[to] - state[to].length);
        for (let count = 1; count <= limit; count++) options.push({from, to, count});
      }
    }
    return options;
  }

  // Works on both real car arrays and the compact strings in the search.
  function transfer(state, {from, to, count}) {
    const next = state.slice();
    next[from] = state[from].slice(count);
    next[to] = state[from].slice(0, count).concat(state[to]);
    return next;
  }

  function apply(state, move) {
    if (!move) return null;
    const {from, to, count} = move;
    if (!Number.isInteger(from) || !Number.isInteger(to) || from === to ||
        !state[from] || !state[to] || !Number.isInteger(count) || count < 1 ||
        count > 3 || count > state[from].length || count + state[to].length > capacities[to]) {
      return null;
    }
    return transfer(state, move);
  }

  function won(state, target) {
    return state[0].length === 5 && target.length === 5 &&
      target.every((car, index) => car === state[0][index]);
  }

  function validCars(cars, expectedLength) {
    return Array.isArray(cars) && cars.length === expectedLength &&
      Array.from(cars).every(car => Number.isInteger(car) && car >= 1 && car <= 8) &&
      new Set(cars).size === expectedLength;
  }

  // Rank the requested cars 1–5. The three spare cars are interchangeable for
  // the goal, so the same 1,200-state table solves every target and every date.
  let solutions;
  function solutionTable() {
    if (solutions) return solutions;
    const table = new Map();
    const queue = [];
    for (let left = 0; left <= 3; left++) {
      const key = ['12345', '0'.repeat(left), '0'.repeat(3 - left)].join('|');
      table.set(key, {distance: 0, move: null});
      queue.push(key);
    }
    for (let head = 0; head < queue.length; head++) {
      const key = queue[head];
      const state = key.split('|');
      const distance = table.get(key).distance + 1;
      for (const move of moves(state)) {
        const neighbor = transfer(state, move).join('|');
        if (table.has(neighbor)) continue;
        // Reversing this move takes the neighbor one step closer to the goal.
        table.set(neighbor, {distance, move: {from: move.to, to: move.from, count: move.count}});
        queue.push(neighbor);
      }
    }
    solutions = table;
    return table;
  }

  function solutionFor(state, target) {
    if (!Array.isArray(state) || state.length !== 3 ||
        !capacities.every((capacity, i) => Array.isArray(state[i]) && state[i].length <= capacity) ||
        !validCars([].concat(...state), 8) || !validCars(target, 5)) return null;
    const key = state.map(track => track.map(car => target.indexOf(car) + 1).join('')).join('|');
    return solutionTable().get(key);
  }

  function hint(state, target) {
    const answer = solutionFor(state, target);
    return answer && answer.move ? {...answer.move} : null;
  }

  function issue(tracks, target) {
    const solution = solutionFor(tracks, target);
    if (!solution || solution.distance === 0) return null;
    const code = 'SY1-' + tracks.map(track => track.join('')).join('.') + '-' + target.join('');
    return {
      id: 'custom-' + code, title: '自编货单', code, optimum: solution.distance,
      initial: tracks.map(track => track.slice()), target: target.slice()
    };
  }

  function redeem(text) {
    if (typeof text !== 'string') return null;
    const parts = /^SY1-([1-8]{0,5})[.]([1-8]{0,3})[.]([1-8]{0,3})-([1-8]{5})$/i.exec(text.trim());
    if (!parts) return null;
    const tracks = parts.slice(1, 4).map(track => Array.from(track, Number));
    return issue(tracks, Array.from(parts[4], Number));
  }

  function seededRandom(dateKey) {
    let seed = 2166136261;
    for (const char of dateKey) {
      seed = Math.imul(seed ^ char.charCodeAt(0), 16777619);
    }
    return function (limit) {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      return Math.floor((seed / 4294967296) * limit);
    };
  }

  function getDaily(dateKey) {
    const random = seededRandom(dateKey);
    const optimum = 4 + random(4);
    const candidates = [];
    for (const [key, entry] of solutionTable()) {
      if (entry.distance === optimum) candidates.push(key);
    }
    const template = candidates[random(candidates.length)].split('|');
    const cars = [1, 2, 3, 4, 5, 6, 7, 8];
    for (let i = cars.length - 1; i > 0; i--) {
      const j = random(i + 1);
      [cars[i], cars[j]] = [cars[j], cars[i]];
    }
    let spare = 5;
    const initial = template.map(track => Array.from(track, rank =>
      rank === '0' ? cars[spare++] : cars[Number(rank) - 1]));
    return {id: 'daily-' + dateKey, title: '每日班次', initial, target: cars.slice(0, 5), optimum};
  }

  const engine = {capacities, levels, moves, apply, won, hint, getDaily, issue, redeem};
  if (typeof module !== 'undefined' && module.exports) module.exports = engine;
  else globalThis.YardEngine = engine;
})();
