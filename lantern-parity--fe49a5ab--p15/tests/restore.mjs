import assert from 'node:assert/strict';
import {freshGame,restore} from '../state.mjs';
const g=freshGame();
for(const [moves,stored,expected] of [[2,null,2],[2,8,2],[4,2,2],[4,4,4]]){
  g.runs[0]={pattern:129,moves,best:stored,hints:0};
  const loaded=restore(JSON.stringify(g));
  assert.equal(loaded.runs[0].best,expected);
  assert.deepEqual(loaded.runs.slice(1),g.runs.slice(1));
}
g.runs[0]={pattern:129,moves:2,best:-1,hints:0};
assert.throws(()=>restore(JSON.stringify(g)));
console.log('Four inconsistent or valid solved records normalized; negative best rejected.');
