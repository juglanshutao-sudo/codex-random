// A tiny, fixed two-hoop witness. No browser or production reducer.
import assert from 'node:assert/strict';
const distance=(p,q)=>Math.abs(p.charCodeAt(0)-q.charCodeAt(0))+Math.abs(+p[1]-q[1]);
for(const red of ['F5','C2']){
  assert.equal(distance('B5','C5'),1);
  assert.equal(distance('C5',red),3);
  const balls=[red,'H2','I6'];
  const first={blue:'D5',dead:['R'],continuation:1};
  const through={blue:'E5',dead:[],continuation:1};
  const within=balls.filter(p=>distance(through.blue,p)<=2);
  const score=within.includes(red) && distance(red,'F4')===1?2:1;
  assert.equal(score,red==='F5'?2:1);
  console.log(JSON.stringify({red,first,through,reachableAfterHoop:within,score,end:score===2?'clear':'stranded'}));
}
