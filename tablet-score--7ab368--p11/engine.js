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
  // Compute the next physical pick after whole repeats, without materializing
  // previous rows. Whole repeats shift twist and hole phase by opposite signs.
  function atPick(project,done) {
    const m=project.picks.length;
    if(!Number.isSafeInteger(done)||done<0||done>=999*m) throw Error('进度超出 999 轮范围');
    const rounds=Math.floor(done/m),index=done%m;
    const net=project.cards.map((_,i)=>project.picks.reduce((sum,row)=>sum+(row[i]==='F'?1:-1),0));
    let states=project.cards.map((card,i)=>({twist:rounds*net[i],phase:wrap(card.start-rounds*net[i]),turn:rounds?project.picks.at(-1)[i]:undefined}));
    for(let j=0;j<=index;j++)states=states.map((state,i)=>step(project.cards[i],state,project.picks[j][i]));
    return {round:rounds+1,pick:index+1,states};
  }
  return {step, simulate, labels,atPick};
})();
if (typeof module !== 'undefined') module.exports = LOOM;
