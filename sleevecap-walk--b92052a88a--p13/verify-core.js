'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const g=require('./geometry.js');
const get=name=>JSON.parse(fs.readFileSync('examples/'+name+'.json','utf8'));
const close=(a,b,t=1e-6)=>assert.ok(Math.abs(a-b)<=t, a+' vs '+b);
const p=get('zero-total'), report=g.analyze(p);
for(const [i,expect] of [8,-8].entries())close(report.rows[i].ease,expect);
close(report.total,0); assert.equal(report.outside,2);
const q=get('round-sample'), round=g.analyze(q);
close(round.rows[0].capLength, Math.PI*10);
close(round.rows[0].armLength, Math.PI*10);
const mid=g.walk(round,0,0.5);
close(mid.cap[0],Math.SQRT1_2*20);close(mid.cap[1],Math.SQRT1_2*20);
console.log('two equal totals, two local misses; exact circular midpoint and length pass');
const working=get('tailored');
function reversed(seam){
  const knots=[seam.start,...seam.edges.map(e=>e.to)];
  return {start:knots.at(-1),marks:seam.marks.map(x=>seam.edges.length-x),edges:seam.edges.map((e,i)=>({...e,to:knots[i],...(e.c?{c:[...e.c].reverse()}:{})})).reverse()};
}
for(const sample of [working,q,p]){
  const r=g.analyze(sample),rev=g.analyze({...sample,cap:reversed(sample.cap),arm:reversed(sample.arm)});
  for(const [i,row] of r.rows.entries()){
    close(row.ease,rev.rows[i].ease);
    for(const f of [0,0.03,0.25,.5,1]){
      const a=g.walk(r,i,f),b=g.walk(rev,i,f);
      for(const role of ['arm','cap'])for(const dim of [0,1])close(a[role][dim],b[role][dim],0.003);
    }
  }
}
const sub=structuredClone(p);sub.arm={start:[0,0],edges:[{to:[3,4]},{to:[9,12]},{to:[14,12]}],marks:[0,2,3]};
const rs=g.analyze(sub);close(rs.rows[0].armLength,15);close(g.walk(rs,0,1/3).arm[0],3);
const nonuniform=structuredClone(p);
nonuniform.arm.edges[0]={c:[[0,40],[0,40]],to:[30,0]};
const midNonuniform=g.walk(g.analyze(nonuniform),0,.5);close(midNonuniform.arm[0],15,0.001);
for(const mutate of [
  q=>q.arm.marks=[0,2,1],q=>q.units='cm',q=>q.arm.edges[0].to=q.arm.start,
  q=>q.cap.edges[0].via=[29,0],q=>q.targets[0]=[4,2],q=>q.stations[0]=q.stations[1],
]){
  const bad=structuredClone(p);mutate(bad);assert.throws(()=>g.analyze(bad));
}
console.log('reverse parameterization, arc-length inversion, internal vertices, six invalid inputs pass');
const planned=structuredClone(p); planned.targets[0]=[8,8];
const inserted=g.insertNotch(planned,0,'Ease mark',25,6);
const added=g.analyze(inserted);
assert.deepEqual(added.rows.map(r=>Math.round(r.ease)),[6,2,-8]);
assert.deepEqual(inserted.arm.edges[0].to,[15,20]);
close(inserted.cap.edges[0].to[0],31);close(inserted.cap.edges[0].to[1],0);
assert.deepEqual(inserted.targets,[[6,6],[2,2],[0,0]]);
assert.deepEqual(p.stations,['Front','Shoulder','Back']);
for(const sample of [q,working,{...working,cap:reversed(working.cap),arm:reversed(working.arm)}]){
  const base=g.analyze(sample),r=base.rows[0],d=r.armLength*.37,e=r.ease*.62;
  const next=g.analyze(g.insertNotch(sample,0,'Registration',d,e));
  close(next.rows[0].armLength,d,.002);close(next.rows[0].ease,e,.002);
  close(next.total,base.total,.002);
  for(const role of ['cap','arm']){
    const old=base[role].parts[0], [left,right]=next[role].parts;
    for(const f of [.05,.23,.5,.9]){
      const mm=old.len*f;
      const got=mm<=left.len?left.at(mm/left.len):right.at((mm-left.len)/right.len);
      assert.ok(Math.hypot(...got.map((n,i)=>n-old.at(f)[i]))<.003);
    }
  }
}
const vertexTest=g.insertNotch(sub,0,'Existing vertex',5,1);
assert.equal(vertexTest.arm.edges.length,sub.arm.edges.length);
for(const params of [['Front',25,6],['far',0,6],['far',25,40],['far',25,-26]]){
  assert.throws(()=>g.insertNotch(p,0,...params));
}
console.log('target notch: +8 splits into +6 and +2; preserved reversed cubics and arcs, existing vertices, invalid requests');
