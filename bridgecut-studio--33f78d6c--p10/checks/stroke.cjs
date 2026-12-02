// Equal endpoints in reverse order must create identical paper. Each isolated
// bridge footprint must give a shared-edge path from A to B at every width.
const assert=require('node:assert/strict');
const {W,H,stroke}=require('../geometry.js');
const a={x:108,y:72};
let segments=0;
for(let dx=-9;dx<=9;dx++)for(let dy=-9;dy<=9;dy++)for(let cells=2;cells<=12;cells++){
  const b={x:a.x+dx,y:a.y+dy}, forward=new Uint8Array(W*H), backward=new Uint8Array(W*H);
  stroke(forward,a,b,cells/2,1);stroke(backward,b,a,cells/2,1);
  assert.deepEqual(forward,backward);
  const start=a.y*W+a.x,end=b.y*W+b.x, queue=[start];
  assert.equal(forward[start],1);assert.equal(forward[end],1);
  forward[start]=2;
  for(let k=0;k<queue.length;k++)for(const step of [-1,1,-W,W]){
    const j=queue[k]+step;
    if(forward[j]===1){forward[j]=2;queue.push(j);}
  }
  assert.equal(forward[end],2);
  segments++;
}
console.log(JSON.stringify({segmentsChecked:segments,endpointOrderMismatches:0,disconnectedEndpoints:0}));
