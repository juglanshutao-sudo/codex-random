// Independent forward search; in reversible mode each turn may use either sign.
const assert = require('node:assert/strict');
const E = require('../src/engine.js');
const levels = require('../src/levels.js');

function rotate(s, port, sign) {
  const w = s.length/2;
  const a=port, b=port+1, c=port+w, d=port+w+1, n=[...s];
  const values = sign>0 ? [s[c],s[a],s[d],s[b]] : [s[b],s[d],s[a],s[c]];
  [a,b,c,d].forEach((ix,k)=>n[ix]=values[k]);
  return n.join('');
}
function forward(start,signs,reversible=false) {
  const goal = [...start].sort().join(''), queue=[start];
  const seen = new Map([[start,{depth:0,ways:1}]]);
  for (let i=0;i<queue.length;i++) {
    const state=queue[i], {depth,ways}=seen.get(state);
    if (state===goal) return {distance:depth,count:ways};
    for (const [p,fixed] of signs.entries()) {
      for (const d of reversible ? [-1,1] : [fixed]) {
        const next=rotate(state,p,d), record=seen.get(next);
        if (!record) {
          queue.push(next);seen.set(next,{depth:depth+1,ways});
        } else if (record.depth===depth+1) record.ways+=ways;
      }
    }
  }
  return null;
}
const results=levels.map(l=>{
  const fixed=forward(l.start,l.signs), reversible=forward(l.start,l.signs,true);
  const chart=E.chart(l.start,l.signs);
  assert.equal(chart.count,fixed.count);assert.equal(chart.distance,fixed.distance);
  const choices=chart.options.map(op=>{
    const actual=forward(rotate(l.start,op.port,l.signs[op.port]),l.signs);
    assert.equal(actual.distance,op.distance);assert.equal(actual.count,op.count);
    return {hinge:'ABC'[op.port],remaining:actual.distance,optimal_continuations:actual.count,
      budget_margin:l.limit-1-actual.distance};
  });
  return {berth:l.name,one_way:fixed,two_way:reversible,extra_turns:fixed.distance-reversible.distance,choices};
});
console.log(JSON.stringify(results,null,2));
