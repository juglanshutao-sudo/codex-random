const assert=require('node:assert/strict');
const {make,deductions,replace,intersection,solutions}=require('../engine');
const same=(x,y)=>x.card===y.card&&x.out===y.out&&x.into===y.into;
let prefixes=0, rejectedExamples=0, unchanged=0;
for(let level=0;level<3;level++) for(let i=0;i<17;i++){
  const puzzle=make('复盘-'+i,level), {cards,alphabet}=puzzle;
  const evidence=puzzle.pairs.filter((_,j)=>(j+i)%4===0);
  const {steps,remaining}=deductions(cards,alphabet,evidence);
  let prior=solutions(cards,alphabet,[]);
  const observed=[];
  for(const [i,step] of steps.entries()){
    const pair=evidence[i];
    observed.push(pair);
    const fit=solutions(cards,alphabet,observed);
    assert.equal(prior.length,step.before);
    assert.equal(fit.length,step.after);
    assert.deepEqual(step.possibleCards,[...new Set(fit.map(m=>m.card))]);
    if(step.example){
      const {move,marks}=step.example;
      assert(prior.some(m=>same(m,move)));
      assert(!fit.some(m=>same(m,move)));
      const trial=replace(cards,move,alphabet);
      assert.deepEqual(marks,intersection(trial[pair.a],trial[pair.b]));
      assert.notEqual(marks.length,1);
      rejectedExamples++;
    }else{assert.deepEqual(fit,prior);unchanged++;}
    prior=fit;prefixes++;
  }
  assert.deepEqual(remaining,prior);
}
const p=make('潮汐-27');
const e=[0,2,3].map(a=>p.pairs.find(x=>x.a===a&&x.b===6));
const stage=deductions(p.cards,p.alphabet,e);
assert.deepEqual(stage.steps.map(s=>s.after),[12,2,1]);
assert.deepEqual(stage.steps[1].possibleCards,[6]);
assert.equal(stage.remaining.length,1);
console.log(JSON.stringify({seededCases:51,prefixes,rejectedExamples,unchanged,defaultCase:stage},null,2));
