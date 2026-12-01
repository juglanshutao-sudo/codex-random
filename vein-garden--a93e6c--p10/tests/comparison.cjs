const assert=require('node:assert/strict');
const G=require('../growth');
const invalidForm={...G.initial,form:['undula'],seed:71,frame:87};
assert.throws(()=>G.validate(invalidForm));
assert.equal(G.at(G.validate({...invalidForm,form:'undula'})).nodes.length,1305);
assert.equal(G.validate({...G.initial}).view,'specimen');
assert.throws(()=>G.validate({...G.initial,view:['difference']}));
const recipe={...G.initial,frame:75,events:[{at:37,tool:'add',x:680,y:292}]};
const baseline={...recipe,events:[]};
const samples=[];
for(const frame of [36,37,38,51,75]){
  const current=G.at(recipe,frame), control=G.at(baseline,frame);
  const delta=G.compare(current,control);
  // Independent edge-set oracle using the serialized tenth-unit print coordinates.
  const key=(a,b)=>[a.x,a.y,b.x,b.y].map(n=>Math.round(10*n)).join('/');
  const keys=s=>new Set(s.nodes.slice(1).map(b=>key(s.nodes[b.p],b)));
  const a=keys(current), b=keys(control);
  assert.equal(delta.added.length,[...a].filter(e=>!b.has(e)).length);
  assert.equal(delta.absent.length,[...b].filter(e=>!a.has(e)).length);
  if(frame<=37) assert.equal(delta.added.length+delta.absent.length,0);
  if(frame===75) assert(delta.added.length>80 && delta.absent.length>30);
  samples.push({frame,currentNodes:current.nodes.length,controlNodes:control.nodes.length,addedEdges:delta.added.length,absentEdges:delta.absent.length});
}
const erase={...recipe,events:[{at:22,tool:'erase',x:510,y:265}]};
const removed=G.compare(G.at(erase,78),G.at(baseline,78));
assert(removed.absent.length>0);
console.log(JSON.stringify({seed:recipe.seed,quantization:0.1,event:recipe.events[0],samples,eraseOnly:{addedEdges:removed.added.length,absentEdges:removed.absent.length}},null,2));
