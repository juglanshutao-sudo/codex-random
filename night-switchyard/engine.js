(() => {
  'use strict';

  const HEAD_CAP = 3;
  const CAPS = Object.freeze([5, 3, 3]);

  // Each row reads left to right, just as it does in the yard drawing.
  function shift(id, name, brief, tracks, target) {
    return { id, name, brief, start: { head: [], tracks }, target };
  }

  const levels = [
    shift('first-coupling', '初次挂接', 'B 道的两节车已经排好，把它们一起牵到 A 道。',
      [[3], [1, 2], [4, 5]], [1, 2, 3]),
    shift('cold-storage', '冷库加挂', '冷库等着发车。把 B 道第二节货车挂在 A 道最前面。',
      [[2, 3], [4, 1], [5]], [1, 2, 3]),
    shift('dock-transfer', '码头交接', '码头送来了两批货，先给发车线腾出位置。',
      [[5, 3], [2, 4], [1, 6]], [1, 2, 3]),
    shift('late-freight', '迟到的货列', '四节车来自三条股道，牵出线一次最多容下三节。',
      [[6, 4, 3], [1, 5], [2, 7]], [3, 7, 4, 2]),
    shift('crossing-order', '交叉运单', '两条存车线都已占满，留意每一次腾出的空位。',
      [[1, 8], [2, 5, 3], [6, 7, 4]], [1, 4, 2, 7]),
    shift('last-departure', '末班编组', '五节货车必须按单出发，A 道的每一个车位都有用。',
      [[8, 6, 3], [1, 7, 4], [2, 5]], [7, 2, 3, 4, 5])
  ];

  function isState(state) {
    if (!state || !Array.isArray(state.head) || state.head.length > HEAD_CAP
        || !Array.isArray(state.tracks) || state.tracks.length !== CAPS.length) return false;
    const occupied = new Set();
    const rows = [state.head, ...state.tracks];
    for (let i = 0; i < rows.length; i++) {
      const row = rows[i];
      if (!Array.isArray(row) || (i > 0 && row.length > CAPS[i - 1])) return false;
      for (const car of row) {
        if (!Number.isInteger(car) || car < 1 || car > 8 || occupied.has(car)) return false;
        occupied.add(car);
      }
    }
    return true;
  }

  function limit(head, row, track, dir) {
    if (dir === 'pull') return Math.min(HEAD_CAP - head.length, row.length);
    if (dir === 'push') return Math.min(head.length, CAPS[track] - row.length);
    return 0;
  }

  // The same operation works on the arrays used by the UI and the strings used by search.
  function transfer(head, row, dir, count) {
    if (dir === 'pull') return [head.concat(row.slice(0, count)), row.slice(count)];
    return [head.slice(0, -count), head.slice(-count).concat(row)];
  }

  function forEachMove(head, tracks, visit) {
    for (let track = 0; track < tracks.length; track++) {
      for (const dir of ['pull', 'push']) {
        const max = limit(head, tracks[track], track, dir);
        for (let count = 1; count <= max; count++) visit(track, dir, count);
      }
    }
  }

  function legalMoves(state) {
    if (!isState(state)) return [];
    const moves = [];
    forEachMove(state.head, state.tracks, (track, dir, count) => {
      moves.push({ track, dir, count });
    });
    return moves;
  }

  function apply(state, move) {
    if (!isState(state) || !move) return null;
    const { track, dir, count } = move;
    if (!Number.isInteger(track) || track < 0 || track >= CAPS.length
        || !Number.isInteger(count) || count < 1
        || count > limit(state.head, state.tracks[track], track, dir)) return null;
    const tracks = state.tracks.slice();
    const [head, row] = transfer(state.head, tracks[track], dir, count);
    tracks[track] = row;
    return { head, tracks };
  }

  function won(state, target) {
    return isState(state) && Array.isArray(target) && target.length > 0
      && state.head.length === 0 && state.tracks[0].length === target.length
      && state.tracks[0].every((car, i) => car === target[i]);
  }

  function opposite(move) {
    return { ...move, dir: move.dir === 'pull' ? 'push' : 'pull' };
  }

  function routeThrough(meeting, forward, backward) {
    const route = [];
    for (let node = forward.get(meeting); node.move; node = node.parent) route.push(node.move);
    route.reverse();
    for (let node = backward.get(meeting); node.move; node = node.parent) route.push(opposite(node.move));
    return route;
  }

  // Extend exactly one breadth-first layer. Every move costs one, regardless of its length.
  function expand(frontier, own, other) {
    const next = [];
    for (const parent of frontier) {
      const [head, ...tracks] = parent.key.split('|');
      let meeting = null;
      forEachMove(head, tracks, (track, dir, count) => {
        if (meeting !== null) return;
        const oldRow = tracks[track];
        const [newHead, newRow] = transfer(head, oldRow, dir, count);
        tracks[track] = newRow;
        const key = newHead + '|' + tracks.join('|');
        tracks[track] = oldRow;
        if (own.has(key)) return;
        const child = { key, parent, move: { track, dir, count } };
        own.set(key, child);
        if (other.has(key)) meeting = key;
        else next.push(child);
      });
      if (meeting !== null) return { meeting };
    }
    return { next };
  }

  function solve(state, target) {
    if (!isState(state) || !Array.isArray(target) || !target.length || target.length > CAPS[0]) return null;
    const cars = [state.head, ...state.tracks].flat();
    const wanted = new Set(target);
    if (wanted.size !== target.length || Array.from(wanted).some(car => !cars.includes(car))) return null;
    const extra = cars.length - target.length;
    if (extra > CAPS[1] + CAPS[2]) return null;
    if (won(state, target)) return [];

    // Non-manifest wagons have identical constraints. Replacing all their labels with
    // zero preserves legal paths and their length, while collapsing equivalent layouts.
    const normalize = row => row.map(car => wanted.has(car) ? car : 0).join('');
    const startKey = [state.head, ...state.tracks].map(normalize).join('|');
    const root = { key: startKey, parent: null, move: null };
    const forward = new Map([[startKey, root]]);
    const backward = new Map();
    let starts = [root];
    let goals = [];
    for (let b = Math.max(0, extra - CAPS[2]); b <= Math.min(CAPS[1], extra); b++) {
      const key = ['', target.join(''), '0'.repeat(b), '0'.repeat(extra - b)].join('|');
      const goal = { key, parent: null, move: null };
      backward.set(key, goal);
      goals.push(goal);
    }

    while (starts.length && goals.length) {
      const fromStart = starts.length <= goals.length;
      const layer = fromStart ? expand(starts, forward, backward) : expand(goals, backward, forward);
      if (layer.meeting !== undefined) return routeThrough(layer.meeting, forward, backward);
      if (fromStart) starts = layer.next;
      else goals = layer.next;
    }
    return null;
  }

  const api = { CAPS, HEAD_CAP, levels, isState, legalMoves, apply, won, solve };
  globalThis.YardEngine = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})();
