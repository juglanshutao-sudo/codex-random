'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const R=require('../engine'),levels=require('../levels').map(R.diagram);
const out=path.join(__dirname,'..','examples');
for(const l of levels){
  const solution=l.scramble.slice().reverse(), c=R.cert(l,solution);
  assert.equal(R.verify(l,c).restored,true);
  assert.equal(new Set(solution).size,solution.length);
  // XOR boundaries identify the unique odd faces in a finite planar disk.
  const odd=new Set();
  const toggle=e=>odd.has(e)?odd.delete(e):odd.add(e);
  for(const id of solution)for(const e of l.mesh[id].edges)toggle(e);
  for(const e of [...R.edges(c.initial.path),...R.edges(l.target)])toggle(e);
  assert.equal(odd.size,0);
  let s=c.initial, inverses=0, legal=0, reason=new Set();
  const cuts=new Set();let dependent=0;
  for(const [i,id] of solution.entries()){
    for(const face of l.mesh){const m=R.move(l,s,face.id);
      if(!m.ok){reason.add(m.reason);continue}legal++;assert.deepEqual(R.move(l,m.state,face.id).state,s);inverses++;
    }
    if(i===0)for(const face of solution)if(!R.move(l,s,face).ok)cuts.add(face);
    if(cuts.has(id))dependent++;
    const m=R.move(l,s,id);assert(m.ok);assert.deepEqual(c.steps[i],m.witness);R.validate(l,m.state);s=m.state;
  }
  assert(R.same(s,l.goal));assert(dependent>0);
  assert(reason.has('片内有障碍钉，绳段无法扫过'));
  assert(reason.has('第三个角已有绳股，拨动会碰绳'));
  const forged=structuredClone(c);forged.steps[0].added.reverse();assert.throws(()=>R.verify(l,forged));
  const illegal=structuredClone(c);illegal.steps[0].face=-1;assert.throws(()=>R.verify(l,illegal));
  const wrongTarget=structuredClone(c);wrongTarget.restored=false;assert.throws(()=>R.verify(l,wrongTarget));
  assert.equal(R.cert(l,[]).restored,false);
  if(l.crossings.length){const altered=structuredClone(c.initial);altered.over[0]=1-altered.over[0];
    assert.throws(()=>R.validate(l,altered),/上下股/);
    const flipped=structuredClone(c);flipped.initial=altered;assert.throws(()=>R.verify(l,flipped));assert(reason.has('交叉处的进出方向改变'))}
  const example=JSON.parse(fs.readFileSync(path.join(out,l.id+'.json'),'utf8'));
  assert.deepEqual(R.verify(l,example),c);
  console.log(l.id+' shortest='+solution.length+' initially_blocked_solution_faces='+dependent+' legal_neighbor_inverses='+inverses+' rejected_categories='+reason.size+' certificate=PASS');
}
