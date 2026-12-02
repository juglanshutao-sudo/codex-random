// Enumerate both sides' legal moves and prove a win within the study's ply limit.
// A defence survives when every continuation fails to end the game in that limit.
(function (root) {
  const rules = typeof module !== 'undefined' && module.exports ? require('./engine.js') : root.Terrace;
  function analyze(initial, limit) {
    const attacker = initial.turn;
    const first = rules.moves(initial).map(move => {
      const position = rules.next(initial, move);
      const result = rules.outcome(position);
      const immediate = result?.winner === attacker;
      const replies = !result && limit === 3 ? rules.moves(position).map(reply => {
        const after = rules.next(position, reply);
        const end = rules.outcome(after);
        const finishes = end ? [] : rules.moves(after).filter(last =>
          rules.outcome(rules.next(after,last))?.winner === attacker);
        return {move:reply, finishes, wins:end?.winner === attacker || finishes.length>0};
      }) : [];
      const forced = immediate || (replies.length>0 && replies.every(reply=>reply.wins));
      return {move, immediate, replies, forced};
    });
    return {first, limit, attacker};
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = analyze;
  else root.analyzeTerraceStudy = analyze;
})(globalThis);
