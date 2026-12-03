const assert = require('node:assert/strict');
const n = 24;
const free = i => i >= 2 && i <= 23 && !(i >= 6 && i <= 9) && !(i >= 15 && i <= 18);
for (const method of ['M1','kfb','k2tog']) {
  const valid = Array.from({length:n}, (_,i)=>i+1).filter(i=>free(i) && (method==='kfb' || free(i+1)));
  let best;
  for(const a of valid) for(const b of valid) for(const c of valid) {
    const separation=method==='k2tog'?2:1;
    if (b-a<separation || c-b<separation) continue;
    const score=[a,b,c].reduce((total,i,j)=>total+(i-(method==='kfb'?0.5:0)-(j+0.5)*n/3)**2,0);
    if (!best || score<best.score) best={anchors:[a,b,c],score};
  }
  const used={M1:0,kfb:1,k2tog:2}[method]*3, made={M1:1,kfb:2,k2tog:1}[method]*3;
  assert.equal(n-used+made,method==='k2tog'?21:27);
  console.log(JSON.stringify({method,...best,ordinary:n-used,actionUsed:used,actionMade:made,consumed:n,produced:n-used+made}));
}
const isolated=[2,4,6]; assert.equal(isolated.filter(i=>isolated.includes(i+1)).length,0);
console.log('Isolated free stitches 2,4,6: 0 adjacent pairs, 0 usable gaps, 3 kfb sites.');
