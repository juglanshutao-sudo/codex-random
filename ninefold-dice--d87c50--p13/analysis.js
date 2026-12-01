"use strict";
const TourOdds = (() => {
  const game = typeof module !== "undefined" ? require("./engine.js") : DiceClub;
  const planners = new Map();
  function planner(order) {
    // Each of the eight opener/branch pairs is equally likely. Duplicate lines
    // are intentional for the deterministic Mimic.
    const plans = [0, 1, 2].map(table => [0, 1, 2, 3].flatMap(opener =>
      [0, 1].map(branch => game.tacticalLineup(table, order, opener, branch))));
    const memo = new Map();
    const weight = (p, win, lose) => p * win + (1 - p) * lose;

    function futures(table, seen, won, tables, tokens) {
      const keepWin = value(table, seen, won + 1, tables, tokens);
      const keepLoss = value(table, seen, won, tables, tokens);
      const redrawWin = tokens ? value(table, seen, won + 1, tables, tokens - 1) : 0;
      const redrawLoss = tokens ? value(table, seen, won, tables, tokens - 1) : 0;
      return (you, foe, die) => {
        const keep = weight(you === foe ? 0.5 : Number(you > foe), keepWin, keepLoss);
        const redraw = tokens ? weight(game.redrawChance(die, foe) / 12, redrawWin, redrawLoss) : null;
        return {keep, redraw};
      };
    }
    // "seen" is the ordered list of public rival dice already resolved at this table.
    function value(table, seen, won, tables, tokens) {
      if (tables >= 2) return 1;
      if (table - tables >= 2) return 0;
      if (won >= 2 || seen.length - won >= 2)
        return value(table + 1, [], 0, tables + Number(won >= 2), tokens);
      const key = [table, seen.join(""), won, tables, tokens].join("/");
      if (memo.has(key)) return memo.get(key);

      const next = new Map();
      let totalPlans = 0;
      for (const plan of plans[table]) {
        if (!seen.every((id, i) => plan[i] === id)) continue;
        const rival = plan[seen.length];
        next.set(rival, (next.get(rival) || 0) + 1);
        totalPlans++;
      }
      const you = order[seen.length];
      let total = 0;
      for (const [rival, multiplicity] of next) {
        const evaluate = futures(table, [...seen, rival], won, tables, tokens);
        let sum = 0;
        for (const a of game.dice[you].faces) {
          for (const b of game.dice[rival].faces) {
            const {keep, redraw} = evaluate(a, b, you);
            sum += Math.max(keep, redraw ?? 0);
          }
        }
        total += multiplicity * sum / 36;
      }
      const expected = total / totalPlans;
      memo.set(key, expected);
      return expected;
    }
    return {futures};
  }

  // The entry point accepts only information already revealed to the player.
  function publicPosition(s) {
    if (s.phase !== "decision") throw new Error("Tour odds need a revealed cast.");
    const past = s.results.filter(r => r.table === s.table);
    return {table:s.table, order:s.order, seen:[...past.map(r=>r.rival), s.current.rival],
      won:past.filter(r=>r.win).length, tables:game.tableWins(s.results.filter(r=>r.table<s.table)),
      tokens:s.reserve, you:s.current.original, foe:s.current.enemy};
  }
  function compare(p) {
    const key = p.order.join("");
    if (!planners.has(key)) planners.set(key, planner(p.order));
    const evaluate = planners.get(key).futures(p.table,p.seen,p.won,p.tables,p.tokens);
    return evaluate(p.you,p.foe,p.order[p.seen.length-1]);
  }
  return {publicPosition,compare};
})();
if (typeof module !== "undefined") module.exports=TourOdds;
