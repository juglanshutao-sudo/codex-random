import assert from 'node:assert/strict';
import {levels} from '../levels.mjs';
import {amount, transfer, same, shortest, status, sum, trace} from '../engine.mjs';
import {explore} from './explore.mjs';

const distances = [2,3,5,5,7,8,11,12];
const results = [];
levels.forEach((level,i) => {
  const paths = explore(level);
  const solution = shortest(level);
  assert.equal(solution.length, distances[i]);
  assert.equal(paths.get(level.goal.join(',')).length, distances[i]);
  assert.deepEqual(trace(level,solution).at(-1),level.goal);
  assert.equal(sum(level.start),sum(level.goal));
  for (const key of paths.keys()) {
    const state = key.split(',').map(Number);
    level.gates.forEach(([from,to,kind],g) => {
      const next = transfer(level,state,g);
      // Recompute by moving one unit at a time until the physical rule stops.
      const simulated = [...state];
      while(simulated[from]>0 && simulated[to]<level.cap[to] && (kind==='泄' || simulated[from]-simulated[to]>=2)) {
        simulated[from]--; simulated[to]++;
      }
      assert.deepEqual(next ?? state,simulated);
      if (!next) return;
      assert.ok(amount(level,state,g)>0);
      assert.equal(sum(state),sum(next));
      assert.ok(next.every((v,k)=>v>=0 && v<=level.cap[k]));
      assert.ok(paths.has(next.join(',')));
    });
  }
  results.push({庭:i+1,名称:level.name,可达局面:paths.size,最优步数:solution.length,最短闸序:solution.map(n=>n+1)});
  assert.equal(status(level,level.goal,solution.length,solution.length),'won');
  assert.equal(status(level,level.start,solution.length,solution.length),'spent');
  assert.ok(same(trace(level,[-1]).at(-1),level.start));
});
assert.equal(status({goal:[0,2],cap:[2,2],gates:[[1,0,'平']]},[1,1],0,2),'stuck');
assert.equal(shortest({goal:[0,2],cap:[2,2],gates:[[1,0,'平']]},[1,1]),null);
console.log(JSON.stringify(results,null,2));
