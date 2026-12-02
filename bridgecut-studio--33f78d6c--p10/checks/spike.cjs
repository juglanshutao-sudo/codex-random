const assert=require('node:assert/strict'), g=require('../geometry.js');
const m=new Uint8Array(g.W*g.H);
for(let y=15;y<126;y++)for(let x=40;x<175;x++){
  m[y*g.W+x]=Number(x<48||x>166||y<23||y>117||(x>74&&x<135&&y>45&&y<96&&(x<81||x>128||y<52||y>89)));
}
m[31*g.W+60]=1;m[32*g.W+61]=1;
const bridges=[], history=[];
while(true){
  const mask=g.compose(m,bridges), report=g.analyze(mask);
  history.push(report.islands);
  if(!report.islands)break;
  const span=g.suggestion(report);
  bridges.push({...span,width:2});
  assert(bridges.length<=2);
}
assert.deepEqual(history,[2,1,0]);
const final=g.compose(m,bridges);
assert(g.svg(final).includes('fill-rule="evenodd"'));
assert.equal([...g.contours(final)].filter(c=>c==='M').length,4);
console.log(JSON.stringify({nestedIslandHistory:history,closedContours:4,remainingOpeningCells:final.reduce((a,b)=>a+b,0),bridges},null,2));
