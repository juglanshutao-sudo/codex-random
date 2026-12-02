const assert = require('node:assert/strict');
const {simulate} = require('../engine');
for (const [picks, surface, phase, net, peak] of [
  ['FFFF','DCBA',3,4,4], ['FFFFBBBB','DCBAABCD',3,0,4], ['FBF','DDD',2,1,1],
  ['BBBB','ABCD',3,-4,4]
]) {
  for (const thread of ['S','Z']) {
    const r = simulate({cards:[{start:3, holes:[0,1,2,3],thread}], picks: [...picks]});
    assert.equal(r.rows.map(row=>row[0].hole).join(''),surface);
    assert.deepEqual([r.end[0].phase,r.end[0].twist,r.peaks[0]], [phase,net,peak]);
    console.log(thread,picks,surface,phase,net,peak);
  }
}
