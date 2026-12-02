import {moves, shade, step, turn, settle} from './engine.mjs';

// The visible board is the only input. Compare each action against the strongest
// immediate reply, including a second consecutive turn when the first player rotates.
function value(s, player) {
  const p = player, q = 1-p;
  const tally = a => a[p]-a[q];
  if (s.finished) return 100*tally(s.scores);
  const prediction = settle(s);
  const future = [0,0], mobility = [0,0];
  for (let i=0;i<25;i++) {
    const t = prediction.board[i];
    if (t) {
      const open = Math.max(0,2-shade(prediction.board,i));
      future[t.player] += open * [0.33,0.54,1.55,.95][t.age];
    } else if (shade(prediction.board,i)<2) {
      for (let side=0;side<2;side++) if (prediction.seeds[i] & (1<<side)) mobility[side]++;
    }
  }
  const last = s.season === 6;
  return 6*tally(s.scores)+ (last?6:4.8)*tally(prediction.lastSeason.gain)
      + (last?0:1.3)*tally(future) + (last?0:.12)*tally(mobility);
}
export function choose(s) {
  const p = turn(s);
  let best=null, bestScore=-Infinity;
  for (const m of moves(s)) {
    const child=step(s,m);
    const replies=moves(child);
    let score=value(child,p);
    if (replies.length) {
      const branches=replies.map(r => value(step(child,r),p));
      score=.12*score+.88*(turn(child)===p?Math.max(...branches):Math.min(...branches));
    }
    if (score > bestScore) { best=m; bestScore=score; }
  }
  return best;
}
