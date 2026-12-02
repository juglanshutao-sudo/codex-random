'use strict';
const LOOM = (() => {
  const labels = 'ABCD';
  const wrap = n => ((n % 4) + 4) % 4;
  // phase is the index of the upper-near hole before turning. On the right
  // face, a forward turn moves that hole across the top and towards the far end.
  function step(card, state, turn) {
    const f = turn === 'F';
    const phase = wrap(state.phase + (f ? -1 : 1));
    const hole = f ? state.phase : phase;
    const twist = state.twist + (f ? 1 : -1);
    return {phase, twist, hole: labels[hole], color: card.holes[hole], turn,
      slant: (card.thread === 'S') === f ? '/' : '\\',
      reverse: Boolean(state.turn && state.turn !== turn)};
  }
  function simulate(project, repeats = 1) {
    let state = project.cards.map(c => ({phase: c.start, twist: 0}));
    const peaks = state.map(() => 0);
    const rows = [];
    for (let rep = 0; rep < repeats; rep++) {
      for (const turns of project.picks) {
        state = project.cards.map((card, i) => step(card, state[i], turns[i]));
        state.forEach((s, i) => { peaks[i] = Math.max(peaks[i], Math.abs(s.twist)); });
        rows.push(state);
      }
    }
    return {rows, peaks, end: state};
  }
  return {step, simulate, labels};
})();
if (typeof module !== 'undefined') module.exports = LOOM;
