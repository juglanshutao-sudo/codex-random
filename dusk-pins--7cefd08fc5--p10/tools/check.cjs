const assert=require('node:assert/strict'), crypto=require('node:crypto');
const P=require('../core.js'), example=require('../examples/the-last-window.json');
const digest=data=>crypto.createHash('sha256').update(data).digest('hex');
const s=P.loadScene(example), revived=P.loadScene(JSON.parse(P.saveScene(s)));
const hashes={};
for(const f of [0,48,72,95,96,143]){
  const a=P.sample(s,f),b=P.sample(revived,f);
  assert.deepEqual(P.render(a.pins,a.tilt),P.render(b.pins,b.tilt));
  hashes[f]=digest(P.render(a.pins,a.tilt));
}
const before=P.sample(s,48),after=P.sample(s,95);
assert.equal(before.pins,after.pins);
let left=P.render(before.pins,before.tilt),right=P.render(after.pins,after.tilt);
let changed=0;for(let i=0;i<left.length;i+=4) if(left[i]!==right[i])changed++;
assert(changed/20736>.05);
const test=Uint8Array.from({length:35},(_,i)=>i%11===0?255:i%6===0?96:0);
for(const rate of [-1.8,0,1.8]){
  const got=P.envelope(test,7,5,rate);
  for(let y=0;y<5;y++)for(let x=0;x<7;x++){
    let expected=0;
    for(let sy=0;sy<5;sy++)for(let sx=0;sx<7;sx++){
      const d=(x-sx)*Math.sign(rate);
      if(d<=0 || (y-sy)!==Math.round(d*.2))continue;
      expected=Math.max(expected,test[sy*7+sx]*8/255-d/Math.abs(rate));
    }
    assert(Math.abs(got[y*7+x]-expected)<1e-5);
  }
}
const p=new Uint8Array(20736);for(let i=0;i<12;i++){P.stroke(p,0,0,3,'raise');}
assert.equal(p[0],255);assert.equal(p[191],0);
for(let i=0;i<12;i++)P.stroke(p,0,0,3,'lower');assert.equal(p[0],0);
const malformed={...example,lights:[{frame:1,tilt:0}]};assert.throws(()=>P.loadScene(malformed));
console.log(JSON.stringify({reopened_frame_sha256:hashes,matched_ray_samples:105,hold_same_relief:true,relit_pixels:changed,total:20736,edge_brush:'bounded',malformed_track:'rejected'},null,2));
