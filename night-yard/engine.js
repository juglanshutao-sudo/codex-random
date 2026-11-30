(function () {
  "use strict";

  const sidingCapacities = [5, 3, 3];
  const shunterLimit = 3;
  const stations = [
    { id: "yard-01", name: "松灯站", tracks: [[3, 4], [1, 2], [5, 6]], goal: [5, 1, 2], par: 2 },
    { id: "yard-02", name: "河湾站", tracks: [[6, 4, 3], [1, 2], [5]], goal: [5, 1, 3], par: 3 },
    { id: "yard-03", name: "石桥站", tracks: [[4, 1, 3], [5, 6], [2]], goal: [6, 4, 1, 2], par: 4 },
    { id: "yard-04", name: "雾港站", tracks: [[5], [2, 4], [6, 3, 1]], goal: [2, 3, 6, 1], par: 5 },
    { id: "yard-05", name: "北岔站", tracks: [[6, 5], [2, 3], [4, 1]], goal: [2, 1, 3, 4, 5], par: 6 },
    { id: "yard-06", name: "星浦站", tracks: [[3, 2, 4], [1], [6, 5]], goal: [4, 5, 3, 1, 2], par: 7 },
  ];

  function getCampaigns() {
    return stations.map(station => ({
      ...station,
      tracks: station.tracks.map(track => track.slice()),
      capacities: sidingCapacities.slice(),
      goal: station.goal.slice(),
    }));
  }

  function validYard(tracks, capacities) {
    return Array.isArray(tracks) && tracks.length === 3
      && Array.isArray(capacities) && capacities.length === 3
      && tracks.every((track, index) =>
        Array.isArray(track) && Number.isInteger(capacities[index])
        && track.length <= capacities[index]);
  }

  function isSolved(tracks, goal) {
    return Array.isArray(tracks) && Array.isArray(tracks[0]) && Array.isArray(goal)
      && tracks[0].length >= goal.length && goal.every((car, index) => tracks[0][index] === car);
  }

  function maxTransfer(tracks, capacities, from, to) {
    return Math.min(shunterLimit, tracks[from].length, capacities[to] - tracks[to].length);
  }

  function enumerateMoves(tracks, capacities) {
    const moves = [];
    for (let from = 0; from < tracks.length; from++) {
      for (let to = 0; to < tracks.length; to++) {
        if (from === to) continue;
        const limit = maxTransfer(tracks, capacities, from, to);
        for (let count = 1; count <= limit; count++) {
          moves.push({ from, to, count });
        }
      }
    }
    return moves;
  }

  function legalMoves(tracks, capacities) {
    return validYard(tracks, capacities) ? enumerateMoves(tracks, capacities) : [];
  }

  // Both public car arrays and the solver's compact strings use the same switch-end operation.
  function transfer(tracks, { from, to, count }) {
    return tracks.map((track, index) => {
      if (index === from) return track.slice(count);
      if (index === to) return tracks[from].slice(0, count).concat(track);
      return track.slice();
    });
  }

  function applyMove(tracks, capacities, move) {
    if (!validYard(tracks, capacities) || !move) return null;
    const { from, to, count } = move;
    if (![from, to, count].every(Number.isInteger) || from === to
      || from < 0 || from >= tracks.length || to < 0 || to >= tracks.length
      || count < 1 || count > maxTransfer(tracks, capacities, from, to)) return null;
    return transfer(tracks, move);
  }

  function reconstructRoute(node) {
    const route = [];
    while (node.parent) {
      route.push(node.move);
      node = node.parent;
    }
    return route.reverse();
  }

  function solve(tracks, capacities, goal) {
    if (!validYard(tracks, capacities) || !Array.isArray(goal) || goal.length > capacities[0]) return null;
    if (isSolved(tracks, goal)) return [];
    const stock = new Set(tracks.flat());
    if (!goal.every(car => stock.has(car))) return null;

    // Cars absent from the order are interchangeable for reachability and shortest-path length.
    const symbols = new Map(goal.map((car, index) => [car, String.fromCharCode(65 + index)]));
    const target = goal.map(car => symbols.get(car)).join("");
    const start = tracks.map(track => track.map(car => symbols.get(car) || ".").join(""));
    const queue = [{ tracks: start, parent: null, move: null }];
    const visited = new Set([start.join("|")]);
    for (let index = 0; index < queue.length; index++) {
      const parent = queue[index];
      for (const move of enumerateMoves(parent.tracks, capacities)) {
        const next = transfer(parent.tracks, move);
        const key = next.join("|");
        if (visited.has(key)) continue;
        const node = { tracks: next, parent, move };
        if (next[0].startsWith(target)) return reconstructRoute(node);
        visited.add(key);
        queue.push(node);
      }
    }
    return null;
  }

  // Integer-only seeded mixing keeps each dated order identical across browsers and time zones.
  function dateRandom(dateKey) {
    let state = Number(dateKey.replace(/-/g, ""));
    return function () {
      state = (state + 0x6d2b79f5) >>> 0;
      let value = Math.imul(state ^ (state >>> 15), state | 1);
      value ^= value + Math.imul(value ^ (value >>> 7), value | 61);
      return ((value ^ (value >>> 14)) >>> 0) / 4294967296;
    };
  }

  function shuffledWagons(random) {
    const cars = [1, 2, 3, 4, 5, 6];
    for (let index = cars.length - 1; index > 0; index--) {
      const destination = Math.floor(random() * (index + 1));
      [cars[index], cars[destination]] = [cars[destination], cars[index]];
    }
    return cars;
  }

  function getDaily(dateKey) {
    const random = dateRandom(dateKey);
    const shapes = [[2, 2], [3, 1], [3, 2], [1, 2], [1, 3], [2, 1], [2, 3]];
    const [first, second] = shapes[Math.floor(random() * shapes.length)];
    const cars = shuffledWagons(random);
    const tracks = [cars.slice(0, first), cars.slice(first, first + second), cars.slice(first + second)];
    const capacities = sidingCapacities.slice();
    const length = random() < 0.5 ? 4 : 5;
    let goal, route;
    do {
      goal = shuffledWagons(random).slice(0, length);
      route = solve(tracks, capacities, goal);
    } while (!route || route.length < 3);
    return { id: "daily-" + dateKey, name: "月台站", tracks, capacities, goal, par: route.length };
  }

  const api = { getCampaigns, getDaily, isSolved, legalMoves, applyMove, solve };
  if (typeof window !== "undefined") window.YardEngine = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})();
