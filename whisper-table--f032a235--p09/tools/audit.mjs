import {arrangements,simulate,distance} from '../engine.mjs';
import {levels} from '../levels.mjs';
for(const level of levels) {
  const all=arrangements();
  const wins=all.filter(s=>simulate(level,s).verdict.win);
  const near=Math.min(...wins.map(s=>distance(level.start,s)));
  const leaky=all.filter(s=>{const v=simulate(level,s).verdict; return v.delivered.every(Boolean) && !v.protectedGuest;}).length;
  console.log(JSON.stringify({level:level.id,examined:all.length,solutions:wins.length,minimumSwaps:near,wouldWinExceptForLeak:leaky,winningSeats:wins}));
}
