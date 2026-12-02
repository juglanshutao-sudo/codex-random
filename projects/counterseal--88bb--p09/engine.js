/* Four die positions are read clockwise from the upper left. */
(function (root) {
  "use strict";
  const names = {A: "Acorn", E: "Eye", M: "Moth", S: "Star", "*": "Any"};
  const plates = [
    ["First impression", "A bookplate for the night garden.", "AMES", ["AM", "ME"], 2],
    ["Return address", "Two return marks for the observatory.", "EASM", ["AE", "SE"], 2],
    ["Night shift", "A shift register for the lamplighters.", "MESA", ["SM", "ES", "AE"], 2],
    ["Blind emboss", "One open die on the bindery's order.", "SAEM", ["*E", "SE", "AM"], 1],
    ["Mirror writing", "Cut paired marks for a set of facing pages.", "ASME", ["EA", "AE", "MS", "SM"], 2],
    ["Field notes", "Four collector's marks for a pocket herbarium.", "ESAM", ["S*", "*M", "MA", "EM"], 1],
    ["The long edition", "A five-part colophon for the travelling press.", "MASE", ["AM", "MS", "ES", "SE", "EA"], 1],
    ["Master's proof", "The final plate carries the workshop's signature.", "SEMA", ["MA", "AM", "ES", "SM", "A*", "*E"], 0]
  ].map(([title, brief, start, orders, slack]) => ({title, brief, start, orders, slack}));
  const complete = (plate, state) => state.mask === (1 << plate.orders.length) - 1;
  const initial = plate => ({ring: plate.start, mask: 0});
  const matches = (pair, ring) => [...pair].every((die, i) => die === "*" || die === ring[i]);
  function step(plate, state, action) {
    if (complete(plate, state)) return null;
    const {ring, mask} = state;
    if (action === "L") return {ring: ring.slice(1) + ring[0], mask};
    if (action === "R") return {ring: ring[3] + ring.slice(0, 3), mask};
    if (action === "X") return {ring: ring[1] + ring[0] + ring.slice(2), mask};
    if (Number.isInteger(action) && action >= 0 && action < plate.orders.length &&
        !(mask & (1 << action)) && matches(plate.orders[action], ring)) {
      return {ring, mask: mask | (1 << action)};
    }
    return null;
  }
  function trace(plate, moves) {
    const states = [initial(plate)];
    for (const move of moves) {
      const next = step(plate, states.at(-1), move);
      if (!next) return null;
      states.push(next);
    }
    return states;
  }
  function solve(plate, start = initial(plate)) {
    const key = s => s.ring + "/" + s.mask;
    const back = new Map([[key(start), null]]);
    const queue = [start];
    const moves = [...plate.orders.keys(), "L", "R", "X"];
    for (let i = 0; i < queue.length; i++) {
      const here = queue[i];
      if (complete(plate, here)) {
        let node = back.get(key(here));
        const path = [];
        while (node) {
          path.push(node.move);
          node = back.get(node.parent);
        }
        return path.reverse();
      }
      for (const move of moves) {
        const next = step(plate, here, move);
        if (!next || back.has(key(next))) continue;
        back.set(key(next), {parent: key(here), move});
        queue.push(next);
      }
    }
    return null;
  }
  const routes = plates.map(plate => solve(plate));
  const budget = i => routes[i].length + plates[i].slack;
  function validMoves(i, moves, mustFinish = false) {
    if (!Array.isArray(moves) || moves.length > budget(i)) return false;
    const states = trace(plates[i], moves);
    return !!states && (!mustFinish || complete(plates[i], states.at(-1)));
  }
  const engine = {names, plates, initial, matches, step, trace, solve, complete, routes, budget, validMoves};
  if (typeof module !== "undefined") module.exports = engine;
  else root.Counterseal = engine;
})(globalThis);
