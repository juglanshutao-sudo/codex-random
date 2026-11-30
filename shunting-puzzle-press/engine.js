(() => {
  "use strict";

  const capacities = [3, 5, 3, 3];

  function validCar(id) {
    return Number.isInteger(id) && id >= 0 && id < 6;
  }

  function validState(state) {
    if (!state || !Array.isArray(state.sidings) || state.sidings.length !== 3) return false;
    const rows = [state.head, ...state.sidings];
    const seen = new Set();
    for (let i = 0; i < rows.length; i++) {
      const row = rows[i];
      if (!Array.isArray(row) || row.length > capacities[i]) return false;
      for (const car of row) {
        if (!validCar(car) || seen.has(car)) return false;
        seen.add(car);
      }
    }
    return seen.size === 6;
  }

  function validTarget(target) {
    return Array.isArray(target) && [3, 4].includes(target.length) &&
      Array.from(target).every(validCar) && new Set(target).size === target.length;
  }

  function solved(state, target) {
    return validState(state) && validTarget(target) && state.head.length === 0 &&
      state.sidings[0].length === target.length && target.every((car, i) => state.sidings[0][i] === car);
  }

  function legalMoves(rows) {
    const options = [];
    for (let track = 0; track < 3; track++) {
      const siding = track + 1;
      const pull = Math.min(rows[siding].length, capacities[0] - rows[0].length);
      const push = Math.min(rows[0].length, capacities[siding] - rows[siding].length);
      for (let n = 1; n <= pull; n++) options.push({ track, dir: "pull", n });
      for (let n = 1; n <= push; n++) options.push({ track, dir: "push", n });
    }
    return options;
  }

  function moves(state) {
    return validState(state) ? legalMoves([state.head, ...state.sidings]) : [];
  }

  // Each string starts at the turnout. The last car to cross becomes the nearest car.
  function transfer(rows, { track, dir, n }) {
    const source = dir === "pull" ? track + 1 : 0;
    const destination = dir === "pull" ? 0 : track + 1;
    const result = rows.slice();
    const cut = rows[source].slice(0, n).split("").reverse().join("");
    result[source] = rows[source].slice(n);
    result[destination] = cut + rows[destination];
    return result;
  }

  function apply(state, move) {
    if (!move || !moves(state).some(({ track, dir, n }) =>
      track === move.track && dir === move.dir && n === move.n)) return null;
    const rows = [state.head, ...state.sidings].map(row => row.join(""));
    const [head, ...sidings] = transfer(rows, move).map(row => Array.from(row, Number));
    return { head, sidings };
  }

  function reverseMove({ track, dir, n }) {
    return { track, dir: dir === "pull" ? "push" : "pull", n };
  }

  function trace(parents, key) {
    const route = [];
    let edge = parents.get(key);
    while (edge) {
      route.push(edge.move);
      edge = parents.get(edge.previous);
    }
    return route;
  }

  function solve(state, target) {
    if (!validState(state) || !validTarget(target)) return null;
    // Cars absent from the manifest are interchangeable for the search. Any
    // route through this smaller graph works with the actual numbered cars.
    const encode = row => row.map(car => target.includes(car) ? car : "x").join("");
    const start = [state.head, ...state.sidings].map(encode).join("|");
    const goals = [];
    const spares = 6 - target.length;
    for (let left = 0; left <= spares; left++) {
      goals.push(["", target.join(""), "x".repeat(left), "x".repeat(spares - left)].join("|"));
    }
    if (goals.includes(start)) return [];

    const forward = { frontier: [start], parents: new Map([[start, null]]) };
    const backward = { frontier: goals, parents: new Map(goals.map(goal => [goal, null])) };
    while (forward.frontier.length && backward.frontier.length) {
      const side = forward.frontier.length <= backward.frontier.length ? forward : backward;
      const other = side === forward ? backward : forward;
      const next = [];
      for (const previous of side.frontier) {
        const rows = previous.split("|");
        for (const move of legalMoves(rows)) {
          const key = transfer(rows, move).join("|");
          if (side.parents.has(key)) continue;
          side.parents.set(key, { previous, move });
          if (other.parents.has(key)) {
            return trace(forward.parents, key).reverse().concat(trace(backward.parents, key).map(reverseMove));
          }
          next.push(key);
        }
      }
      side.frontier = next;
    }
    return null;
  }

  function hint(state, target) {
    const route = solve(state, target);
    return route && route.length ? route[0] : null;
  }

  function job(id, title, sidings, target, par) {
    return { id, title, initial: { head: [], sidings }, target, par };
  }

  const levels = [
    job("yard-01", "首次挂接", [[1, 2], [0, 3], [4, 5]], [0, 1, 2], 2),
    job("yard-02", "腾出发车线", [[3, 0, 4], [2], [1, 5]], [2, 0, 4], 4),
    job("yard-03", "拆解车组", [[4, 1], [5, 3], [0, 2]], [3, 5, 1], 6),
    job("yard-04", "交错编组", [[2, 5], [0, 4, 3], [1]], [4, 1, 3, 0], 8),
    job("yard-05", "窄道换位", [[4, 0, 3], [1, 5], [2]], [1, 3, 2, 5], 9),
    job("yard-06", "末班发车", [[5, 2, 3], [1, 0], [4]], [2, 0, 5, 4], 10),
  ];

  function daily(day = new Date().toISOString().slice(0, 10)) {
    if (typeof day !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(day)) return null;
    const stamp = new Date(`${day}T00:00:00Z`);
    if (Number.isNaN(stamp.getTime()) || stamp.toISOString().slice(0, 10) !== day) return null;

    let seed = 2166136261;
    for (const char of day) seed = Math.imul(seed ^ char.charCodeAt(0), 16777619);
    function pick(limit) {
      seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
      return Math.floor((seed / 4294967296) * limit);
    }
    function shuffle() {
      const cars = [0, 1, 2, 3, 4, 5];
      for (let i = cars.length - 1; i > 0; i--) {
        const j = pick(i + 1);
        [cars[i], cars[j]] = [cars[j], cars[i]];
      }
      return cars;
    }

    const id = `daily-${day}`;
    const title = "每日调度";
    const target = shuffle().slice(0, 3 + pick(2));
    const layouts = [[2, 2], [3, 1], [2, 3], [1, 2], [3, 2], [1, 3], [4, 1]];
    for (let attempt = 0; attempt < 8; attempt++) {
      const cars = shuffle();
      const [a, b] = layouts[pick(layouts.length)];
      const sidings = [cars.splice(0, a), cars.splice(0, b), cars];
      const route = solve({ head: [], sidings }, target);
      if (route && route.length >= 6 && route.length <= 9) {
        return job(id, title, sidings, target, route.length);
      }
    }
    // A relabelled campaign layout preserves its proven par and caps startup work.
    const fallback = levels[3];
    const labels = shuffle();
    const relabel = row => row.map(car => labels[car]);
    return job(id, title, fallback.initial.sidings.map(relabel), relabel(fallback.target), fallback.par);
  }

  const engine = { levels, validState, moves, apply, solved, solve, hint, daily };
  if (typeof window !== "undefined") window.RailEngine = engine;
  if (typeof module !== "undefined" && module.exports) module.exports = engine;
})();
