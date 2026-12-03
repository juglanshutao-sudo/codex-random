const assert=require('node:assert/strict');
const g=require('../geometry.js');
const d=g.defaults();
d.profile=[[0,5],[.29,74],[.32,5],[.35,71],[1,6]];
d.pitch=15; d.height=164;
let counter=0;
for(const row of g.rows(d)){
  for(let k=0;k<=80;k++){
    const y=row.y-.4+k/100;
    assert.ok(row.x2<=g.radius(d,y)-1.5+1e-9 && row.x2>row.x1);
    counter++;
  }
}
const ring=g.bonds(d);
ring.forEach((b,i)=>assert.notEqual(b.phase,ring[(i+1)%ring.length].phase));
assert.throws(()=>g.validate({...d,layers:31}),/even/);
console.log(JSON.stringify({fixture:d,samplesTested:counter,ringLast:ring.at(-1),glueRows:g.rows(d),oddRejected:true},null,2));
