/* One-dimensional feasibility experiment. A..I, first empty after a run. */
import assert from 'node:assert/strict';
const leap = (ball, bridge, direction, size = 9) => {
  let at = ball + direction;
  const cleared = [];
  while (bridge.includes(at)) {
    cleared.push(at);
    at += direction;
  }
  if (at < 0 || at >= size || !cleared.length) return null;
  return {ball: at, bridge: bridge.filter(x => !cleared.includes(x)), cleared};
};
const first = leap(1, [2,3,5,6,7], 1);
const second = leap(first.ball, first.bridge, 1);
assert.deepEqual(first, {ball:4,bridge:[5,6,7],cleared:[2,3]});
assert.equal(leap(first.ball, first.bridge, -1), null);
assert.deepEqual(second,{ball:8,bridge:[],cleared:[5,6,7]});
assert.equal(leap(7,[8],1),null);
console.log(JSON.stringify({initial:{ball:1,bridge:[2,3,5,6,7]},first,second,reusePossible:false,offBoardRejected:true},null,2));
