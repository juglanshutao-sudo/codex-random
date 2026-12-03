const assert=require('node:assert/strict');
const {compile,ticks,frac,mirror}=require('../engine.js');
const base={format:'support-score/1',title:'原理检验',meter:4,bars:1,bpm:80,stride:1,initial:'R',events:[]};
const symbol=(id,lane,at,dur,dir='F',kind='move')=>({id,lane,at,dur,dir,kind});
const cases={
  'two-beat-step':[symbol('left','LS',0,2)],
  'same-card-gesture':[symbol('left','LG',0,2)],
  'step-and-hold':[symbol('left','LS',0,1),symbol('stay','LS',1,1,'C','hold')],
  'box-fragment':[symbol('side','LS',0,1,'L'),symbol('close','RS',1,1,'C'),symbol('hold','LS',1,1,'C','hold')]
};
const results={};
for(const [name,events] of Object.entries(cases)){
  const score={...base, events}, c=compile(score);
  assert.equal(c.issues.length,0);
  assert.deepEqual(mirror(mirror(score)),score);
  results[name]=[0,0.5,1,1.5,2].map(t=>{const s=c.at(ticks(t));return {beat:t,phase:s.phase,support:s.support,contact:s.contact,L:s.pos.L,R:s.pos.R}});
}
assert.equal(results['two-beat-step'][4].support,'L');
assert.equal(results['same-card-gesture'][4].support,'R');
assert.notDeepEqual(results['two-beat-step'][2],results['step-and-hold'][2]);
assert.equal(results['two-beat-step'][4].support,results['step-and-hold'][4].support);
assert.deepEqual(results['two-beat-step'][4].L,results['step-and-hold'][4].L);
assert.equal(results['box-fragment'][4].support,'both');
assert.equal(frac(ticks('1/3')+ticks('1/6')),'1/2');
console.log(JSON.stringify(results,null,2));
