(function (root) {
  'use strict';

  const CAPS = Object.freeze([5, 3, 3]);
  const HEAD_CAP = 3;

  // Both ends of a connected line read in the same physical direction:
  // locomotive → switch on the headshunt, switch → buffer on a siding.
  function validState(state) {
    if (!state || !Array.isArray(state.head) || state.head.length > HEAD_CAP ||
        !Array.isArray(state.tracks) || state.tracks.length !== CAPS.length) return false;
    const cars = new Set();
    const lines = [state.head, ...state.tracks];
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      if (!Array.isArray(line) || (i > 0 && line.length > CAPS[i - 1])) return false;
      for (const car of line) {
        if (!Number.isInteger(car) || car < 1 || car > 8 || cars.has(car)) return false;
        cars.add(car);
      }
    }
    return true;
  }

  function validOrder(order) {
    return Array.isArray(order) && order.length > 0 && order.length <= CAPS[0] &&
      new Set(order).size === order.length &&
      Array.from(order).every(car => Number.isInteger(car) && car >= 1 && car <= 8);
  }

  // A move slides the switch boundary through the connected cars. The same
  // operation works on real arrays in the game and compact strings in search.
  function splitAt(lines, track, connected, boundary) {
    const result = lines.slice();
    result[0] = connected.slice(0, boundary);
    result[track + 1] = connected.slice(boundary);
    return result;
  }

  function* transfers(lines) {
    const headSize = lines[0].length;
    for (let track = 0; track < CAPS.length; track++) {
      const connected = lines[0].concat(lines[track + 1]);
      const min = Math.max(0, connected.length - CAPS[track]);
      const max = Math.min(HEAD_CAP, connected.length);
      for (let boundary = min; boundary <= max; boundary++) {
        if (boundary === headSize) continue;
        const type = boundary > headSize ? 'pull' : 'push';
        const move = { track, type, count: Math.abs(boundary - headSize) };
        yield { move, lines: splitAt(lines, track, connected, boundary) };
      }
    }
  }

  function legalMoves(state) {
    if (!validState(state)) return [];
    return Array.from(transfers([state.head, ...state.tracks]), option => option.move);
  }

  function applyMove(state, move) {
    if (!validState(state) || !move || !Number.isInteger(move.track) ||
        move.track < 0 || move.track >= CAPS.length || !Number.isInteger(move.count) ||
        move.count < 1 || move.count > HEAD_CAP ||
        (move.type !== 'pull' && move.type !== 'push')) return null;
    const lines = [state.head, ...state.tracks];
    const connected = state.head.concat(state.tracks[move.track]);
    const boundary = state.head.length + (move.type === 'pull' ? move.count : -move.count);
    if (boundary < 0 || boundary > HEAD_CAP || boundary > connected.length ||
        connected.length - boundary > CAPS[move.track]) return null;
    const [head, ...tracks] = splitAt(lines, move.track, connected, boundary);
    return { head, tracks };
  }

  function isWon(state, order) {
    return validState(state) && validOrder(order) && !state.head.length &&
      order.every((car, i) => state.tracks[0][i] === car);
  }

  function invert(move) {
    return { track: move.track, type: move.type === 'pull' ? 'push' : 'pull', count: move.count };
  }

  function goalPositions(carCount, order) {
    const goals = [];
    for (let a = order.length; a <= Math.min(CAPS[0], carCount); a++) {
      for (let b = 0; b <= CAPS[1]; b++) {
        const c = carCount - a - b;
        if (c < 0 || c > CAPS[2]) continue;
        goals.push(['', order.join('') + '0'.repeat(a - order.length),
          '0'.repeat(b), '0'.repeat(c)].join('|'));
      }
    }
    return goals;
  }

  function searchFront(keys) {
    return { layer: keys, seen: new Map(keys.map(key => [key, null])) };
  }

  function reconstruct(start, goal, meeting) {
    const moves = [];
    let step = start.seen.get(meeting);
    while (step) {
      moves.push(step.move);
      step = start.seen.get(step.previous);
    }
    moves.reverse();
    step = goal.seen.get(meeting);
    while (step) {
      moves.push(invert(step.move));
      step = goal.seen.get(step.previous);
    }
    return moves;
  }

  function solve(state, order) {
    if (!validState(state) || !validOrder(order)) return null;
    const lines = [state.head, ...state.tracks];
    const cars = lines.flat();
    if (order.some(car => !cars.includes(car))) return null;

    // Unordered cars use a single symbol: all of their possible permutations
    // have the same legal transfers and the same win condition.
    const wanted = new Set(order);
    const key = lines.map(line => line.map(car => wanted.has(car) ? car : 0).join('')).join('|');
    const start = searchFront([key]);
    const goal = searchFront(goalPositions(cars.length, order));
    if (goal.seen.has(key)) return [];

    // All moves are reversible. Advance a whole breadth-first layer from the
    // smaller frontier. Its first encounter with the opposite search is optimal.
    while (start.layer.length && goal.layer.length) {
      const active = start.layer.length <= goal.layer.length ? start : goal;
      const other = active === start ? goal : start;
      const nextLayer = [];
      for (const previous of active.layer) {
        for (const option of transfers(previous.split('|'))) {
          const next = option.lines.join('|');
          if (active.seen.has(next)) continue;
          active.seen.set(next, { previous, move: option.move });
          if (other.seen.has(next)) return reconstruct(start, goal, next);
          nextLayer.push(next);
        }
      }
      active.layer = nextLayer;
    }
    return null;
  }

  function level(id, name, difficulty, tracks, order, par) {
    return { id: 'bc-' + id, code: 'BC–' + id, name, difficulty, state: { head: [], tracks }, order, par };
  }

  const LEVELS = [
    level('01', '晨间短驳', '入门', [[7, 2, 8], [4, 1, 3], [6, 5]], [3, 4, 1], 6),
    level('02', '河岸货运', '初级', [[8, 4, 1], [6, 7], [2, 5, 3]], [5, 1, 2], 8),
    level('03', '林场交会', '进阶', [[5, 2, 6, 4], [1, 7], [8, 3]], [4, 8, 6, 3], 10),
    level('04', '山口换编', '进阶', [[3, 6, 1, 5], [2, 8], [4, 7]], [7, 1, 4, 8], 11),
    level('05', '夜班联运', '高级', [[7, 2, 5, 3], [1, 6], [4, 8]], [3, 5, 8, 6, 7], 13),
    level('06', '末班出岔', '专家', [[8, 1, 7, 4], [2, 6], [3, 5]], [6, 1, 3, 2, 5], 15),
  ];

  const engine = { CAPS, HEAD_CAP, LEVELS, legalMoves, applyMove, isWon, solve };
  root.YardEngine = engine;
  if (typeof module !== 'undefined' && module.exports) module.exports = engine;
})(globalThis);
