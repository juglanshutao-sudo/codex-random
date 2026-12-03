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

  // One suffix table supports puzzle wildcards and exact, ranked address proofs.
  function suffixes(source, first, second, wildcards, marks) {
    const s = Array.from(source), a = Array.from(first), b = Array.from(second);
    if (s.length !== a.length + b.length) {
      return { table: [[{ count: 0n }]], branch: () => null, length: s.length };
    }
    const table = Array.from({ length: a.length + 1 }, () => Array(b.length + 1));
    function branch(i, j, red) {
      const need = red ? a[i] : b[j];
      if (need === undefined || (need !== s[i+j] && !(wildcards && need === "□"))) return null;
      return red ? table[i+1][j] : table[i][j+1];
    }
    for (let i = a.length; i >= 0; i--) {
      for (let j = b.length; j >= 0; j--) {
        const k = i+j, state = { count: 0n, cost: Infinity, next: null };
        table[i][j] = state;
        if (i === a.length && j === b.length && k === s.length) {
          state.count = 1n; state.cost = 0; continue;
        }
        for (const red of [true,false]) {
          const destination = branch(i,j,red);
          if (!destination || !destination.count) continue;
          state.count += destination.count;
          if (marks) {
            const price = destination.cost + Number(marks[k] !== red);
            if (price < state.cost) { state.cost = price; state.next = red; }
          }
        }
      }
    }
    return { table, branch, length: s.length };
  }

  function solve(source, first, second, marks = Array(Array.from(source).length).fill(false)) {
    const { table, length } = suffixes(source,first,second,true,marks);
    const best = table[0][0];
    if (!best.count) return { count: 0n, witness: null, cost: Infinity };
    const witness = [];
    let i = 0, j = 0;
    while (witness.length < length) {
      const move = table[i][j].next;
      witness.push(move);
      if (move) i++; else j++;
    }
    return { count: best.count, witness, cost: best.cost };
  }

  function addressIndex(source, first, second) {
    const { table, branch, length } = suffixes(source,first,second,false,null);
    const count = table[0][0].count;
    function at(ordinal) {
      if (typeof ordinal !== "bigint" || ordinal < 1n || ordinal > count) {
        throw new RangeError("配字号超出范围");
      }
      let i = 0, j = 0;
      const marks = [];
      while (marks.length < length) {
        const reds = branch(i,j,true)?.count ?? 0n;
        const red = ordinal <= reds;
        marks.push(red);
        if (red) i++;
        else { ordinal -= reds; j++; }
      }
      return marks;
    }
    function rank(marks) {
      if (!count || marks.length !== length) throw new RangeError("配字与双笺不符");
      let i = 0, j = 0, ordinal = 1n;
      for (const red of marks) {
        if (typeof red !== "boolean" || !branch(i,j,red)?.count) throw new RangeError("配字与双笺不符");
        if (red) i++;
        else { ordinal += branch(i,j,true)?.count ?? 0n; j++; }
      }
      return ordinal;
    }
    return { count, at, rank };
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
  const api = { read, fits, solve, addressIndex, lineate };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.LetterEngine = api;
})(globalThis);
