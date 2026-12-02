const assert=require('node:assert/strict');
const M=require('../model.js'), A=require('../art.js');
const round=s=>M.restore(JSON.stringify(s));
for(let first=0;first<4;first++)for(let second=0;second<4;second++){
  const s=M.fresh();
  for(let i=0;i<3;i++){
    s.panels[i].block=i;
    s.panels[i].seam=[first,second,0][i];
    const v=M.project(s);
    assert.deepEqual(v.incoming,i===0?null:M.SEAMS[[first,second][i-1]]);
    assert(M.seal(s));
    assert.deepEqual(M.project(round(s)),{stage:'closed',index:i});
    assert(M.open(s));
  }
  assert.deepEqual(round(s),s);
  assert.equal((A.print(s).match(/<clipPath /g)||[]).length,3);
}
let badCases=0;
for(const mutate of [
  s=>s.version=2, s=>s.panels[2].block=2,s=>s.panels[2].seam=2,
  s=>s.index=4,s=>s.stage='revealed',s=>s.panels.pop(),
  s=>s.name='\t',s=>s.panels[0].seam=5,s=>s.panels[0].block=3,
  s=>s.panels[0].strokes=[{ink:0,width:0,points:[[361,2]]}],
  s=>s.panels[0].strokes=[{ink:0,width:0,points:[['5',2]]}],
  s=>s.panels[0].strokes=[{ink:0,width:0,points:[]}],
  s=>{s.stage='closed';s.panels[0].block=-1}
]){
  const s=M.fresh();mutate(s);assert.throws(()=>round(s));badCases++;
}
for(let i=0;i<3;i++)assert.deepEqual(round(A.demo(i)),A.demo(i));
const malicious=A.demo(0);malicious.name='<script>hi & bye</script>';
assert(!A.print(malicious).includes('<script>'));
assert(A.print(malicious).includes('&lt;script&gt;'));
console.log('16 seam-pair scenarios across all three folds; 3 source works; '+badCases+' invalid document mutations; SVG title escaping: PASS');
const W=require('../wall.js');
const trio=W.add(W.empty(),[A.demo(2),A.demo(1),A.demo(0)]);
assert.deepEqual(W.read(JSON.stringify(trio)),trio);
assert.deepEqual(W.shift(trio,0,1).editions.map(s=>s.name),[A.demo(1).name,A.demo(2).name,A.demo(0).name]);
assert.deepEqual(W.shift(trio,0,-1),trio);
assert.throws(()=>W.add(W.empty(),[M.fresh()]),/unfold/);
assert.throws(()=>W.add(trio,[A.demo(1)]),/already/);
const extra=A.demo(2);extra.name='Another watch';
assert.throws(()=>W.add(trio,[extra]),/three/);
assert.throws(()=>W.read(JSON.stringify({...trio,editions:[M.fresh()]})),/unfold/);
console.log('Workshop transport, shift bounds, duplicate/capacity/private rejection: PASS');
