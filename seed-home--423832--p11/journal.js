"use strict";
const SeedJournal = (() => {
  const E =
    typeof module !== "undefined" && module.exports
      ? require("./engine")
      : SeedEngine;
  const fresh = (level) => ({
    nodes: [
      {
        parent: null,
        action: null,
        state: { board: [...level.pits, 0], turns: level.turns || 0 },
        outcome: "start",
      },
    ],
    cursor: 0,
    declared: false,
  });
  // Lookups live outside the saved document; loading reconstructs them from verified moves.
  const children = new WeakMap();
  function append(book, action, trace = true) {
    const node = book.nodes[book.cursor];
    if (!["start", "home"].includes(node.outcome))
      throw new Error("Return to an earlier turn first.");
    const result = E.play(node.state, action, trace);
    if (!children.has(book)) children.set(book, new Map());
    const index = children.get(book),
      edge = book.cursor + "/" + action.pit + "/" + action.dir;
    if (index.has(edge)) book.cursor = index.get(edge);
    else {
      book.nodes.push({
        parent: book.cursor,
        action: { pit: action.pit, dir: action.dir },
        state: result.state,
        outcome: result.outcome,
      });
      book.cursor = book.nodes.length - 1;
      index.set(edge, book.cursor);
    }
    return result;
  }
  function encode(book) {
    return {
      cursor: book.cursor,
      declared: book.declared,
      moves: book.nodes
        .slice(1)
        .map((n) => [n.parent, n.action.pit, n.action.dir]),
    };
  }
  // Reconstruct from actions and a known starting board. Serialized outcomes are never trusted.
  function decode(data, level) {
    if (
      !data ||
      !Array.isArray(data.moves) ||
      typeof data.declared !== "boolean"
    )
      throw new Error("Invalid journal.");
    const book = fresh(level);
    for (const [i, record] of data.moves.entries()) {
      if (!Array.isArray(record) || record.length !== 3)
        throw new Error("Invalid move record.");
      const [parent, pit, dir] = record;
      if (!Number.isInteger(parent) || parent < 0 || parent > i)
        throw new Error("Broken branch.");
      book.cursor = parent;
      append(book, { pit, dir }, false);
      if (book.cursor !== i + 1) throw new Error("Duplicate branch.");
    }
    if (
      !Number.isInteger(data.cursor) ||
      data.cursor < 0 ||
      data.cursor >= book.nodes.length
    )
      throw new Error("Unknown turn.");
    book.cursor = data.cursor;
    book.declared = data.declared;
    if (
      book.declared &&
      (!level.diagnostic || E.analyse(book.nodes[0].state).root.best !== null)
    )
      throw new Error("Invalid diagnosis.");
    return book;
  }
  function lineage(book) {
    const ids = [];
    let id = book.cursor;
    while (id !== null) {
      ids.push(id);
      id = book.nodes[id].parent;
    }
    return ids.reverse();
  }
  const complete = (book) =>
    book.declared || book.nodes.some((n) => n.outcome === "won");
  return { fresh, append, encode, decode, lineage, complete };
})();
if (typeof module !== "undefined" && module.exports)
  module.exports = SeedJournal;
