import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const cards=createRequire(import.meta.url)('../../engine.js');
const ded={decks:0,evidencePrefixes:0,eliminationExamples:0,unchangedSteps:0,fullUnique:0};
for(let seed=0;seed<12;seed++)for(let l=0;l<3;l++){
  const {cards:deck,alphabet,pairs}=cards.make('法证回测'+(seed*41+14),l),n=pairs.length;
  let ordering=pairs.map((_,i)=>(i*5+seed*11)%n);
  const masks=deck.map(row=>row.reduce((a,v)=>a|1<<v,0));
  const trials=deck.flatMap((row,c)=>row.flatMap(out=>alphabet.filter(v=>!row.includes(v)).map(into=>{
    const edited=masks.slice();edited[c]^=(1<<out)|(1<<into);
    return {move:{card:c,out,into},edited};
  })));
  const evidence=ordering.map(i=>pairs[i]);
  const trace=cards.deductions(deck,alphabet,evidence),key=m=>[m.card,m.out,m.into].join(':');
  let survivors=trials;
  for(let n=0;n<evidence.length;n++){
    const {a,b}=evidence[n],step=trace.steps[n],before=survivors;
    const qualifies=t=>{const both=t.edited[a]&t.edited[b];return both>0&&(both&(both-1))===0};
    survivors=before.filter(qualifies);
    assert.deepEqual([step.before,step.after],[before.length,survivors.length]);
    assert.deepEqual(new Set(step.possibleCards),new Set(survivors.map(t=>t.move.card)));
    if(step.example){
      const t=before.find(t=>key(t.move)===key(step.example.move));assert.ok(t && !qualifies(t));
      const shared=alphabet.filter(m=>(t.edited[a]&t.edited[b])&(1<<m));
      assert.deepEqual(new Set(step.example.marks),new Set(shared));ded.eliminationExamples++;
    } else {assert.equal(before.length,survivors.length);ded.unchangedSteps++}
    ded.evidencePrefixes++;
  }
  assert.deepEqual(trace.remaining,survivors.map(t=>t.move));assert.equal(survivors.length,1);ded.fullUnique++;ded.decks++;
}
console.log(JSON.stringify(ded, null, 2));
