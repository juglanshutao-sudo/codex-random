/* Each code point has an immutable zero-based address, including punctuation. */
(function (root) {
  "use strict";
  function read(source, marks) {
    const chars = Array.from(source);
    if (chars.length !== marks.length || marks.some(x => typeof x !== "boolean"))
      throw new Error("字位记录与底稿不符");
    const sides = [[], []];
    chars.forEach((text, index) => sides[marks[index] ? 0 : 1].push({ text, index }));
    return sides;
  }

  function fits(actual, pattern) {
    const a = Array.from(actual), p = Array.from(pattern);
    return a.length === p.length && p.every((x, i) => x === "□" || x === a[i]);
  }

  // Suffix table stores every feasible branch count and the nearest completion.
  function solve(source, first, second, marks = Array(Array.from(source).length).fill(false)) {
    const s = Array.from(source), a = Array.from(first), b = Array.from(second);
    if (s.length !== a.length + b.length) return { count: 0n, witness: null, cost: Infinity };
    const table = Array.from({ length: a.length + 1 }, () => Array(b.length + 1));
    for (let i = a.length; i >= 0; i--) {
      for (let j = b.length; j >= 0; j--) {
        const k = i + j, state = { count: 0n, cost: Infinity, next: null };
        table[i][j] = state;
        if (k === s.length) { state.count = 1n; state.cost = 0; continue; }
        for (const move of [true, false]) {
          const need = move ? a[i] : b[j];
          if (need !== s[k] && need !== "□") continue;
          const dest = move ? table[i + 1][j] : table[i][j + 1];
          if (!dest.count) continue;
          state.count += dest.count;
          const price = dest.cost + Number(marks[k] !== move);
          if (price < state.cost) { state.cost = price; state.next = move; }
        }
      }
    }
    const best = table[0][0];
    if (!best.count) return { count: 0n, witness: null, cost: Infinity };
    const witness = [];
    let i = 0, j = 0;
    while (witness.length < s.length) {
      const move = table[i][j].next;
      witness.push(move);
      if (move) i++; else j++;
    }
    return { count: best.count, witness, cost: best.cost };
  }

  function lineate(entries, ends) {
    const rows = [];
    let row = [];
    for (const ch of entries) {
      row.push(ch);
      if (ends.has(ch.index)) { rows.push(row); row = []; }
    }
    if (row.length) rows.push(row);
    return rows;
  }
  const api = { read, fits, solve, lineate };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.LetterEngine = api;
})(globalThis);
