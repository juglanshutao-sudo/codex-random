/* A socket keeps its position for the entire game. A zero is a permanent gap. */
const Kayles = (() => {
  const acts = [
    {
      name: "First light",
      rows: [3, 5, 7],
      note: "Three banks share a single curtain call.",
    },
    {
      name: "The mirror",
      rows: [4, 4, 1],
      note: "A lone light breaks a perfect reflection.",
    },
    {
      name: "Crossfade",
      rows: [2, 4, 5],
      note: "Compare a pair of even banks with an odd one.",
    },
    {
      name: "False twins",
      rows: [1, 5, 6],
      note: "Compare the values of unequal banks.",
    },
    {
      name: "Intermission",
      rows: [2, 3, 4, 7],
      note: "Look across four banks before you play.",
    },
    {
      name: "Curtain call",
      rows: [4, 5, 6, 7],
      note: "Find a balance among four different lengths.",
    },
  ];
  const values = [0];
  function grundy(length) {
    for (let n = values.length; n <= length; n++) {
      const reachable = new Set();
      for (const count of [1, 2]) {
        for (let left = 0; left <= n - count; left++) {
          reachable.add(values[left] ^ values[n - count - left]);
        }
      }
      let mex = 0;
      while (reachable.has(mex)) mex++;
      values.push(mex);
    }
    return values[length];
  }
  function initial(act) {
    return acts[act].rows.map((n) => "1".repeat(n));
  }
  function runs(board) {
    return board.flatMap((row, bank) =>
      Array.from(row.matchAll(/1+/g), (m) => ({
        bank,
        start: m.index,
        length: m[0].length,
        value: grundy(m[0].length),
      })),
    );
  }
  function value(board) {
    return runs(board).reduce((sum, run) => sum ^ run.value, 0);
  }
  function legal(board, move) {
    if (
      !Array.isArray(move) ||
      move.length !== 3 ||
      !move.every(Number.isInteger)
    )
      return false;
    const [bank, start, count] = move;
    return (
      bank >= 0 &&
      bank < board.length &&
      start >= 0 &&
      (count === 1 || count === 2) &&
      board[bank].slice(start, start + count) === "1".repeat(count)
    );
  }
  function play(board, move) {
    if (!legal(board, move))
      throw Error("This cue touches an empty socket or crosses a bank.");
    const [bank, start, count] = move;
    return board.map((row, i) =>
      i === bank
        ? row.slice(0, start) + "0".repeat(count) + row.slice(start + count)
        : row,
    );
  }
  function choices(board) {
    const parts = runs(board);
    const before = parts.reduce((sum, run) => sum ^ run.value, 0);
    const result = [];
    for (const part of parts) {
      for (let offset = 0; offset < part.length; offset++) {
        for (const count of [1, 2]) {
          const right = part.length - offset - count;
          if (right < 0) continue;
          result.push({
            move: [part.bank, part.start + offset, count],
            after: before ^ part.value ^ grundy(offset) ^ grundy(right),
          });
        }
      }
    }
    return result;
  }
  function best(board) {
    const options = choices(board);
    return options.find((option) => option.after === 0) || options[0];
  }
  // A counterfactual line is computed from a copy of the board; no live cue is consumed.
  function inspect(board, move) {
    const next = play(board, move);
    const before = value(board),
      after = value(next);
    const [bank, start, count] = move;
    const removedFrom = runs(board).find(
      (run) =>
        run.bank === bank &&
        run.start <= start &&
        start < run.start + run.length,
    );
    const left = start - removedFrom.start;
    const right = removedFrom.length - left - count;
    const missed = before !== 0 && after !== 0;
    return {
      before,
      after,
      missed,
      removedFrom,
      left,
      right,
      alternative: missed ? best(board).move : null,
    };
  }
  function continuation(board) {
    const line = [];
    let position = board,
      reply;
    while ((reply = best(position))) {
      line.push(reply.move);
      position = play(position, reply.move);
    }
    return line;
  }
  function firstMiss(game) {
    let board = initial(game.act);
    for (const [index, move] of game.moves.entries()) {
      const next = play(board, move);
      if (value(board) !== 0 && value(next) !== 0) return index + 1;
      board = next;
    }
    return null;
  }
  function fresh(act = 0, mode = "house") {
    return { format: "kayles-stage/1", act, mode, moves: [] };
  }
  function decode(raw) {
    if (typeof raw !== "string" || raw.length > 12000)
      throw Error("Cue file exceeds the 12 KB limit.");
    let doc;
    try {
      doc = JSON.parse(raw);
    } catch {
      throw Error("This file is not valid JSON.");
    }
    if (
      !doc ||
      doc.format !== "kayles-stage/1" ||
      !Number.isInteger(doc.act) ||
      !acts[doc.act] ||
      !["house", "duet"].includes(doc.mode) ||
      !Array.isArray(doc.moves) ||
      doc.moves.length > 32
    )
      throw Error("Unknown cue file, act, players or move list.");
    let board = initial(doc.act);
    const game = fresh(doc.act, doc.mode);
    for (const [i, move] of doc.moves.entries()) {
      if (!legal(board, move))
        throw Error("Illegal move at cue " + (i + 1) + ".");
      if (
        doc.mode === "house" &&
        i % 2 === 1 &&
        value(board) !== 0 &&
        value(play(board, move)) !== 0
      )
        throw Error("House reply at cue " + (i + 1) + " misses a forced win.");
      board = play(board, move);
      game.moves.push([...move]);
    }
    return game;
  }
  function at(game, cursor = game.moves.length) {
    return game.moves.slice(0, cursor).reduce(play, initial(game.act));
  }
  return {
    acts,
    grundy,
    initial,
    runs,
    value,
    legal,
    play,
    choices,
    best,
    inspect,
    continuation,
    firstMiss,
    fresh,
    decode,
    at,
  };
})();
if (typeof module === "object" && module.exports) module.exports = Kayles;
