import {start,step,audit,routes,seasons} from '../engine.mjs';
import {solve} from './solve.mjs';
const runs=seasons.map(level=>{
  let state=start(level);
  const {actions,visited}=solve(level);
  const days=actions.map(([gate,amount])=>{
    const morning=state;
    state=step(state,level,gate,amount);
    return {day:morning.day,order:gate===-1?'蓄水':routes[gate].name,amount,waterAtDawn:morning.water,
      stockAtDawn:morning.stock,arrivals:morning.arrivals,need:level.needs[morning.day-1],
      dawnSpill:morning.dawnSpill,waterAtDusk:morning.water-amount,conservationResidual:audit(state)};
  });
  return {name:level.name,visited,days,result:state.outcome,used:state.used,spill:state.spill};
});
console.log(JSON.stringify(runs,null,2));
