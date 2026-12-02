import assert from 'node:assert/strict';
import {begin,commit,preview,season,sum,tally,WATCHES} from '../model.mjs';
const prescribed = [17,42,1847,6208,99190];
function play(seed, mode) {
  let game = begin(seed);
  while (game.log.length < WATCHES) {
    let best = game.gate, value = -Infinity;
    const turn = game.log.length;
    for (let g=0; g<3; g++) {
      const row = preview(game,g);
      if (!row || (mode === 'hold' && g !== 1)) continue;
      let score = sum(row.sheltered);
      if (mode === 'forecast' && turn+1 < WATCHES) {
        const next = commit(game,g);
        const possible = [0,1,2].map(h=>preview(next,h)).filter(Boolean);
        score += Math.max(...possible.map(r=>sum(r.sheltered)-0.7*r.cost))-0.7*row.cost;
      }
      if (score > value || (score === value && g === game.gate)) {best=g; value=score;}
    }
    game=commit(game,best);
  }
  return tally(game);
}
let gain = 0;
for (const seed of prescribed) {
  const fixed=play(seed,'hold'), greedy=play(seed,'greedy'), forecast=play(seed,'forecast');
  console.log(seed, 'arrivals',fixed.total,'hold',fixed.saved,'greedy',greedy.saved,'forecast',forecast.saved);
  gain += forecast.saved-fixed.saved;
}
assert.ok(gain>0);
