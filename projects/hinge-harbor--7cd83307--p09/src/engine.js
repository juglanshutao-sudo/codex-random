/* Shared by the offline game and Node verification. Cells use row-major order. */
(function (root, factory) {
  const engine = factory();
  if (typeof module !== 'undefined') module.exports = engine;
  else root.Harbor = engine;
})(globalThis, () => {
  'use strict';
  function goal(width) {
    return '12345678'.slice(0, 2 * width);
  }
  function ring(width, port) {
    return [port, port + 1, port + width + 1, port + width];
  }
  function turn(state, port, sign) {
    const cells = ring(state.length / 2, port);
    const result = state.split('');
    cells.forEach((cell, i) => { result[cells[(i + sign + 4) % 4]] = state[cell]; });
    return result.join('');
  }

  const tables = new Map();
  function distances(signs) {
    const key = signs.join(',');
    if (tables.has(key)) return tables.get(key);
    const finish = goal(signs.length + 1);
    const queue = [finish];
    const distance = new Map([[finish, 0]]);
    for (let head = 0; head < queue.length; head++) {
      const current = queue[head];
      const depth = distance.get(current) + 1;
      signs.forEach((sign, port) => {
        const before = turn(current, port, -sign);
        if (!distance.has(before)) {
          distance.set(before, depth);
          queue.push(before);
        }
      });
    }
    tables.set(key, distance);
    return distance;
  }
  function solution(state, signs) {
    const distance = distances(signs);
    if (!distance.has(state)) return null;
    const route = [];
    while (distance.get(state)) {
      const port = signs.findIndex((sign, p) =>
        distance.get(turn(state, p, sign)) === distance.get(state) - 1);
      route.push(port);
      state = turn(state, port, signs[port]);
    }
    return route;
  }
  const pathCounts = new Map();
  function chart(state, signs) {
    const key = signs.join(','), distance = distances(signs);
    if (!distance.has(state)) return null;
    let counts = pathCounts.get(key);
    if (!counts) {
      counts = new Map([[goal(signs.length+1),1]]);
      // Distance entries are inserted by BFS layer. All shortest successors of
      // a state already have their counts when its own layer is visited.
      for (const [layout,depth] of distance) {
        if (!depth) continue;
        let total = 0;
        signs.forEach((sign,p)=>{
          const child = turn(layout,p,sign);
          if (distance.get(child) === depth-1) total += counts.get(child);
        });
        counts.set(layout,total);
      }
      pathCounts.set(key,counts);
    }
    return {
      distance:distance.get(state),
      count:counts.get(state),
      options:signs.map((sign,p)=>{
        const next = turn(state,p,sign);
        return {port:p, distance:distance.get(next), count:counts.get(next)};
      })
    };
  }
  function boardAfter(level, moves) {
    return moves.reduce((state, p) => turn(state, p, level.signs[p]), level.start);
  }
  function validRun(level, moves) {
    if (!Array.isArray(moves) || moves.length > level.limit) return false;
    let state = level.start;
    for (const p of moves) {
      if (!Number.isInteger(p) || p < 0 || p >= level.signs.length || state === goal(level.signs.length + 1)) return false;
      state = turn(state, p, level.signs[p]);
    }
    return true;
  }
  return {goal, ring, turn, distances, solution, chart, boardAfter, validRun};
});
