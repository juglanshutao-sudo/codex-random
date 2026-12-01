/* The board ends with Home. An action names a pit and a direction. */
"use strict";
const SeedEngine = (() => {
  const sum = (board) => board.reduce((a, b) => a + b, 0);
  const stateKey = (state) => state.board.join(",") + "/" + state.turns;
  const end = (board) => board.slice(0, -1).every((n) => n === 0);
  function validate(state) {
    if (
      !state ||
      !Array.isArray(state.board) ||
      state.board.length < 4 ||
      state.board.length > 7 ||
      !state.board.every((n) => Number.isSafeInteger(n) && n >= 0) ||
      sum(state.board) > 24 ||
      !Number.isInteger(state.turns) ||
      state.turns < 0 ||
      state.turns > 1
    )
      throw new Error(
        "Expected 3–6 pits and Home, at most 24 seeds, and 0 or 1 turn tokens.",
      );
  }
  function choices(state) {
    return state.board.slice(0, -1).flatMap((count, pit) =>
      count
        ? state.turns
          ? [
              { pit, dir: 1 },
              { pit, dir: -1 },
            ]
          : [{ pit, dir: 1 }]
        : [],
    );
  }
  function play(state, action, trace = false) {
    validate(state);
    const board = [...state.board],
      home = board.length - 1;
    let pit = action.pit;
    const dir = action.dir;
    if (
      !Number.isInteger(pit) ||
      pit < 0 ||
      pit >= home ||
      !board[pit] ||
      (dir !== 1 && !(dir === -1 && state.turns))
    )
      throw new Error("Unavailable sow.");
    const turns = state.turns - Number(dir === -1);
    const frames = [],
      legs = [],
      seen = new Set();
    const finish = (outcome) => ({
      state: { board, turns },
      outcome,
      legs,
      frames,
    });
    while (true) {
      const mark = board.join(",") + ":" + pit;
      if (seen.has(mark)) return finish("cycle");
      seen.add(mark);
      const from = pit,
        count = board[pit];
      board[pit] = 0;
      if (trace)
        frames.push({ board: [...board], pit, hand: count, kind: "lift" });
      for (let remaining = count; remaining > 0; remaining--) {
        pit = (pit + dir + board.length) % board.length;
        board[pit]++;
        if (trace)
          frames.push({
            board: [...board],
            pit,
            hand: remaining - 1,
            kind: "drop",
          });
      }
      legs.push({ from, to: pit, count });
      if (pit === home) return finish(end(board) ? "won" : "home");
      if (board[pit] === 1) return finish("stranded");
    }
  }
  // Successful nonterminal moves increase Home, so this graph is a DAG.
  function analyse(start) {
    validate(start);
    const graph = new Map();
    function visit(state) {
      const key = stateKey(state);
      if (graph.has(key)) return graph.get(key);
      const row = { state, edges: [], best: null, wins: 0, shortestWins: 0 };
      graph.set(key, row);
      if (end(state.board)) {
        row.best = [];
        row.wins = 1;
        row.shortestWins = 1;
        return row;
      }
      for (const action of choices(state)) {
        const result = play(state, action);
        const edge = {
          action,
          outcome: result.outcome,
          to: stateKey(result.state),
        };
        row.edges.push(edge);
        if (!["won", "home"].includes(result.outcome)) continue;
        const child = visit(result.state);
        row.wins += child.wins;
        if (!child.best) continue;
        const path = [action, ...child.best];
        if (row.best === null || path.length < row.best.length) {
          row.best = path;
          row.shortestWins = child.shortestWins;
        } else if (path.length === row.best.length)
          row.shortestWins += child.shortestWins;
      }
      return row;
    }
    const root = visit(start);
    return { root, graph };
  }
  function certificate(state) {
    const { root, graph } = analyse(state);
    if (root.best)
      return { version: 1, type: "solution", start: state, moves: root.best };
    return {
      version: 1,
      type: "closed",
      start: state,
      positions: [...graph.values()].map((row) => row.state),
    };
  }
  // Independent of the search: replay a winning line or check closure under every choice.
  function verify(proof) {
    try {
      if (!proof || proof.version !== 1) return false;
      validate(proof.start);
      if (proof.type === "solution") {
        let state = proof.start;
        for (const action of proof.moves) {
          const result = play(state, action);
          if (!["home", "won"].includes(result.outcome)) return false;
          state = result.state;
        }
        return end(state.board);
      }
      if (proof.type !== "closed" || !Array.isArray(proof.positions))
        return false;
      const positions = new Set(
        proof.positions.map((state) => {
          validate(state);
          return stateKey(state);
        }),
      );
      if (!positions.has(stateKey(proof.start))) return false;
      return proof.positions.every(
        (state) =>
          !end(state.board) &&
          choices(state).every((action) => {
            const result = play(state, action);
            return (
              result.outcome === "stranded" ||
              result.outcome === "cycle" ||
              (result.outcome === "home" &&
                positions.has(stateKey(result.state)))
            );
          }),
      );
    } catch {
      return false;
    }
  }
  return {
    sum,
    validate,
    stateKey,
    end,
    choices,
    play,
    analyse,
    certificate,
    verify,
  };
})();
if (typeof module !== "undefined" && module.exports)
  module.exports = SeedEngine;
