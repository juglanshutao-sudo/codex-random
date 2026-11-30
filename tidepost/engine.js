(function () {
  "use strict";

  const chart = [
    ["鸥尾邮局", 93, 257],
    ["盐灯屿", 211, 105],
    ["蓝布湾", 234, 337],
    ["钟匠岛", 373, 206],
    ["苔顶灯塔", 474, 78],
    ["鲸骨港", 535, 317],
    ["白帆岬", 663, 178]
  ];
  const mainLanes = [[0, 1], [0, 2], [1, 3], [2, 3], [3, 4], [3, 5], [4, 6], [5, 6]];
  const sideLanes = [[1, 2], [1, 4], [2, 5], [4, 5]];
  const windows = [1, 2, 4, 8, 3, 6, 12, 9, 5, 10, 7, 14, 13, 11];

  function makeRandom(seed) {
    let value = 2166136261;
    for (let i = 0; i < seed.length; i++) {
      value = Math.imul(value ^ seed.charCodeAt(i), 16777619) >>> 0;
    }
    return function below(limit) {
      value = (value + 0x6d2b79f5) >>> 0;
      let mixed = Math.imul(value ^ (value >>> 15), value | 1);
      mixed ^= mixed + Math.imul(mixed ^ (mixed >>> 7), mixed | 61);
      return Math.floor(((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296 * limit);
    };
  }

  function deliveriesAt(board, port) {
    const targetIndex = board.targets.indexOf(port);
    return targetIndex === -1 ? 0 : 1 << targetIndex;
  }

  function initial(board) {
    return { at: board.start, phase: board.phase, delivered: deliveriesAt(board, board.start), turns: 0 };
  }

  function options(board, state) {
    if (state.delivered === 3) return [];
    const choices = [];
    const tide = 1 << state.phase;
    for (const { a, b, mask } of board.edges) {
      if (!(mask & tide)) continue;
      if (a === state.at) choices.push(b);
      else if (b === state.at) choices.push(a);
    }
    choices.push(state.at);
    return choices;
  }

  function advance(board, state, destination) {
    return {
      at: destination,
      phase: (state.phase + 1) % 4,
      delivered: state.delivered | deliveriesAt(board, destination),
      turns: state.turns + 1
    };
  }

  function step(board, state, destination) {
    if (!options(board, state).includes(destination)) {
      throw new RangeError("这一步无法航行");
    }
    return advance(board, state, destination);
  }

  function stateIndex(state) {
    return (state.at * 4 + state.phase) * 4 + state.delivered;
  }

  function solve(board, state) {
    if (state.delivered === 3) return [];
    const queue = [state];
    const parents = new Map([[stateIndex(state), null]]);
    for (let i = 0; i < queue.length; i++) {
      const current = queue[i];
      for (const destination of options(board, current)) {
        const next = advance(board, current, destination);
        const index = stateIndex(next);
        if (parents.has(index)) continue;
        parents.set(index, { previous: stateIndex(current), destination });
        if (next.delivered === 3) {
          const path = [];
          for (let link = parents.get(index); link; link = parents.get(link.previous)) {
            path.push(link.destination);
          }
          return path.reverse();
        }
        queue.push(next);
      }
    }
    throw new RangeError("这张海图上无法送达全部邮件");
  }

  function makeBoard(seed, lanes, masks, targets, phase) {
    return {
      seed,
      ports: chart.map(([name, x, y], id) => ({ id, name, x, y })),
      edges: lanes.map(([a, b], index) => ({ a, b, mask: masks[index] })),
      start: 0,
      targets,
      phase,
      par: 0
    };
  }

  function openingBoard(seed) {
    const board = makeBoard(seed, mainLanes, [3, 12, 6, 10, 10, 3, 7, 12], [4, 5], 0);
    board.par = solve(board, initial(board)).length;
    return board;
  }

  function generate(seed) {
    if (typeof seed !== "string") throw new TypeError("航次编号须为文字");
    if (seed === "FOG-017") return openingBoard(seed);
    const below = makeRandom(seed);
    for (let attempt = 0; attempt < 64; attempt++) {
      const extras = sideLanes.slice();
      const lanes = mainLanes.slice();
      const extraCount = below(3);
      for (let i = 0; i < extraCount; i++) {
        lanes.push(extras.splice(below(extras.length), 1)[0]);
      }
      const masks = lanes.map(() => windows[below(windows.length)]);
      const distant = 4 + below(3);
      const otherPorts = [1, 2, 3, 4, 5, 6].filter(port => port !== distant);
      const second = otherPorts[below(otherPorts.length)];
      const targets = below(2) ? [distant, second] : [second, distant];
      const board = makeBoard(seed, lanes, masks, targets, below(4));
      const start = initial(board);
      if (options(board, start).length < 2) continue;
      const path = solve(board, start);
      if (path.length < 6 || path.length > 13) continue;
      board.par = path.length;
      return board;
    }
    return openingBoard(seed);
  }

  const engine = { generate, initial, options, step, solve };
  globalThis.TideEngine = engine;
  if (typeof module !== "undefined" && module.exports) module.exports = engine;
})();
