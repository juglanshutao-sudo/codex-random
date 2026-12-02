// A sheet is identified by its index. Its two conjugate leaves are 2i and 2i+1.
(function (root) {
  "use strict";
  function leaves(board) {
    const first = board.map(p => p.sheet * 2 + p.flip);
    return first.concat(first.map(id => id ^ 1).reverse());
  }
  function* boards(count, placed = [], used = new Set()) {
    if (placed.length === count) { yield placed; return; }
    for (let sheet = 0; sheet < count; sheet++) {
      if (used.has(sheet)) continue;
      const next = new Set(used).add(sheet);
      for (const flip of [0, 1]) {
        yield* boards(count, [...placed, {sheet, flip}], next);
      }
    }
  }
  function fits(rule, order) {
    const at = order.indexOf(rule.leaf);
    switch (rule.kind) {
      case "signature": return at + 1 === rule.position;
      case "catchword": return at >= 0 && rule.opens.includes(order[at + 1]);
      case "text": return at < order.indexOf(rule.later);
      default: throw Error("Unknown evidence type");
    }
  }
  function candidates(count, rules) {
    return [...boards(count)].map(leaves).filter(order => rules.every(r => fits(r, order)));
  }
  function supports(c, cited, witness) {
    const rules = cited.map(i => c.clues[i]);
    if (rules.length !== 2 || rules.filter(r => r.kind === "text").length !== 1) return false;
    const orders = candidates(c.sheets.length, rules);
    return orders.length > 0 && orders.every(order => fits(c.witnesses[witness].claim,order));
  }
  // Preserve a representative binding for each compatible witness. When
  // several work, keep as much of the player's current leaf order as possible.
  function compareReadings(c, cited, board) {
    const rules = cited.map(i => c.clues[i]);
    const admissible = candidates(c.sheets.length, rules);
    const current = leaves(board);
    return c.witnesses.map(w => {
      const compatible = admissible.filter(order => fits(w.claim, order));
      let best = null, distance = Infinity;
      for (const order of compatible) {
        const difference = order.filter((id, i) => id !== current[i]).length;
        if (difference < distance) { best = order; distance = difference; }
      }
      return {count:compatible.length, order:best};
    });
  }
  const api = {leaves, boards, fits, candidates, supports, compareReadings};
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.CatchwordEngine = api;
})(globalThis);
