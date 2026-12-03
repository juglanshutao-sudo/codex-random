import {moves,apply,other,rays,solve,mobile,components} from './engine.mjs';

// Deterministically sample the whole ordered list, including both ends.
export function choose(board, side, exact = false) {
  if (exact) return solve(board,side).move;
  const candidates = moves(board,side);
  let best = null, score = -Infinity;
  const count = Math.min(candidates.length, 180);
  for (let k=0; k<count; k++) {
    const m=candidates[Math.round(k*(candidates.length-1)/Math.max(1,count-1))];
    const next=apply(board,m), foe=other(side);
    if (!mobile(next,foe)) return m;
    const freedom = {W:0,B:0};
    for (let i=0; i<next.length; i++)
      if (next[i] === 'W' || next[i] === 'B') freedom[next[i]] += rays(next,i).length;
    const space=components(next).regions.reduce((sum,r)=>sum+(r.owner===side?r.free:r.owner===foe?-r.free:0),0);
    const value=2*space + freedom[side]-freedom[foe];
    if (value>score) { best=m; score=value; }
  }
  return best;
}
