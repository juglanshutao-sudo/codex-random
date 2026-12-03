const assert=require('node:assert/strict');
const test=require('node:test');
const {cases}=require('../engine');
const P=require('../proof');

// Independent oracle: no production rule application, masks or DP.
function oracle(file,opened) {
  const eligible=['*','a','i','u','iu'].flatMap(cond=>
    file.onsets.map(onset=>[cond,onset+file.rime]));
  function predict(word,port,cond){
    const [left,right,local]=file.rules[port];
    const when=port===1?cond:local;
    if(word.startsWith(left)&&(when==='*'||when.indexOf(word.charAt(1))>=0))
      return right+word.substring(1);
    return word;
  }
  const checks={};
  file.rows.forEach(([,old,read],i)=>checks['r'+i]=([cond])=>predict(old,1,cond)===read[1]);
  file.seen.forEach((read,i)=>checks['p'+i]=([cond,root])=>predict(root,i,cond)===read);
  opened.forEach(i=>{
    const w=file.witnesses[i];
    checks['w'+i]=([cond,root])=>predict(w.family?root.charAt(0)+'an':root,w.port,cond)===w.observed;
  });
  const ids=Object.keys(checks);
  const survivors=selected=>eligible.filter(h=>selected.every(id=>checks[id](h)));
  const target=survivors(ids);
  // Make the independent minimum and every winning basis explicit.
  let shortest=Infinity;
  const solutions=[];
  const all=[];
  for(let n=0;n<2**ids.length;n++){
    const selected=ids.filter((id,i)=>Math.floor(n/2**i)%2);
    const matches=survivors(selected);
    const ok=matches.length===target.length;
    all.push({selected,ok,extra:matches.length-target.length});
    if(ok && selected.length<shortest){shortest=selected.length;solutions.length=0;}
    if(ok && selected.length===shortest) solutions.push(selected);
  }
  return {shortest,solutions,all,target};
}

for(const [file,opened] of [[cases[0],[]],[cases[1],[1]],[cases[1],[0,1]],
  [cases[1],[2,1]],[cases[1],[2,0,1]],[cases[2],[]]]) {
  test(file.id+' opened '+opened+' agrees with independent exhaustive oracle',()=>{
    const actual=P.build(file,opened), expected=oracle(file,opened);
    assert.equal(actual.minimum,expected.shortest);
    assert.equal(actual.minimum,2);
    for(const {selected,ok,extra} of expected.all) {
      const v=P.assess(actual,selected);
      assert.equal(v.sufficient,ok);
      assert.equal(v.alternatives.length,extra);
      assert.equal(v.optimal,ok && selected.length===expected.shortest);
      if(v.optimal) assert.ok(v.deletions.every(d=>d.alternatives.length>0));
    }
    assert.equal(expected.solutions.length,file.id==='shuttle'?1:3);
    assert.equal(expected.target.length,file.id==='weight'?2:1);
    console.log('oracle',file.id,'opened',opened,'subsets',expected.all.length,
      'survivors',expected.target,'minimum',expected.shortest,'bases',expected.solutions);
  });
}
test('an unopened slip and the withheld seal cannot serve as evidence',()=>{
  const p=P.build(cases[1],[0]);
  assert.ok(!p.cards.some(c=>c.id==='w1'||c.id==='p2'));
  assert.deepEqual(P.assess(p,['w1','p2','bogus']).selected,[]);
});
test('duplicate selected IDs do not count a card twice',()=>{
  const p=P.build(cases[0],[]);
  assert.ok(P.assess(p,['r2','p1','p1']).optimal);
});
test('a deletion-minimal set need not have the fewest cards',()=>{
  const hypotheses=['target','one','two','three'];
  const cards=[['AB',9],['A',13],['B',11],['C',7]].map(([id,mask])=>({id,mask}));
  const result=P.assess({full:15,target:1,hypotheses,cards,minimum:2},['A','B','C']);
  assert.equal(result.sufficient,true);assert.equal(result.optimal,false);
  assert.ok(result.deletions.every(d=>d.alternatives.length===1));
});
