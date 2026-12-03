const assert = require('node:assert/strict');
const C = require('../engine.js');
const band = (start,end,dir,step,hold,phase) => ({name:'band',start,end,dir,step,hold,phase});
const p={format:'cycle-plates/1',title:'双黑',width:6,height:1,frameMs:100,
  pixels:[0,1,2,3,4,5],palette:['#000000','#000000','#ff0000','#00ff00','#aaaaaa','#ffffff'],
  bands:[band(1,3,-1,1,2,1),band(4,5,1,1,2,0)]};
assert.equal(C.validate(p),p);
assert.deepEqual(C.indices(p,0),[0,2,3,1,4,5]);
assert.deepEqual(C.indices(p,2),[0,1,2,3,5,4]);
assert.equal(C.period(p),12);
let checks=0;
for(let n=2;n<=12;n++) for(let hold=1;hold<=8;hold++) for(let step=0;step<=15;step++){
  const b=band(0,n-1,-1,step,hold,2),a={palette:Array(n).fill('#112233'),bands:[b]};
  const sequence = Array.from({length:n*hold*2},(_,t)=>C.indices(a,t)[0]);
  const brute = Array.from({length:n*hold},(_,i)=>i+1).find(k=>sequence.slice(k).every((v,i)=>v===sequence[i]));
  assert.equal(C.bandPeriod(b),brute); checks++;
}
assert.throws(()=>C.validate({...p,bands:[...p.bands,band(0,1,1,1,1,0)]}),/同一索引/);
console.log('V0 OK: stable duplicate RGB identities, phase, reverse, overlap, composite period 12; '+checks+' periods vs enumeration');
