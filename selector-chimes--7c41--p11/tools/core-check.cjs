const {compile,defaults,render,wav} = require("../engine.js");
const assert=require("node:assert/strict");
function check(number,trunks,terminal){
  const score=compile({number,trunks,terminal,seed:1898});
  const port = trunks.indexOf("0")+1;
  assert.equal(score.trunk,port);
  assert.deepEqual(score.events.filter(e=>e.kind==="hunt").map(e=>e.port),
    Array.from({length:port||4},(_,i)=>i+1));
  const groups=port?3:1;
  for(let i=0;i<groups;i++){
    const contact=score.events.filter(e=>e.kind==="pulse" && e.group===i);
    const magnets=score.events.filter(e=>["rise","level","rotate"].includes(e.kind)&&e.group===i);
    assert.equal(contact.length, Number(number[i])||10);
    contact.forEach((e,j)=>{
      assert.equal(magnets[j].frame-e.frame,456);
      if(j)assert.equal(e.frame-contact[j-1].frame,2400);
    });
  }
  assert.equal(score.outcome,port?terminal:"congested");
  assert.ok(score.events.every(e=>e.frame+e.length<=score.frames));
  if(!port) assert.ok(score.events.every(e=>!["level","rotate","seize"].includes(e.kind)));
  if(["busy","congested"].includes(score.outcome)) assert.equal(score.events.filter(e=>e.kind==="busy").length,3);
  return score;
}
for(let n=0;n<1000;n++)for(let m=0;m<16;m++)check(String(n).padStart(3,"0"),m.toString(2).padStart(4,"0"),["answer","ring","busy"][n%3]);
const s=compile(defaults), t=compile({...defaults,seed:1899});
assert.deepEqual(s.events,t.events);
assert.ok(Buffer.from(wav(s)).equals(Buffer.from(wav(s))));
assert.ok(!Buffer.from(wav(s)).equals(Buffer.from(wav(t))));
for(const number of ["","40","four","4078"])assert.throws(()=>compile({...defaults,number}));
console.log("PASS 16000 number × trunk maps, exact 100 ms pulse spacing and 19 ms magnet offset, early congestion, 0=10, final states, bounds, seed repeat/change, invalid input.");
