const assert=require('node:assert/strict'),h=require('../engine.js'),s=require('../studies.js');
const fs=require('node:fs'), path=require('node:path');
for(const study of s){
  const {board,turn,end}=h.replay(study.base);
  assert.equal(end,null);
  const branches=h.tree(board,turn);
  const saved=JSON.parse(fs.readFileSync(path.join(__dirname,'../examples',study.id+'.json')));
  assert.deepEqual(branches,saved.branches);
}
const outcome=(name,id)=>h.replay(s.find(x=>x.id===name).base.concat(id)).end;
assert.deepEqual(outcome('cross','C2').lines.map(x=>x.length).sort(),[3,4]);
assert.equal(outcome('cross','C2').winner,1);
assert.equal(outcome('forcing','C2').reason,'three');
assert.throws(()=>h.replay(['A3','A3']));
assert.throws(()=>h.replay(['B1']));
assert.throws(()=>h.replay(s[3].base.concat(['C2','A3'])));
assert.throws(()=>h.tree(h.empty(),1));
const results=s.map(study=>{const {board,turn}=h.replay(study.base);return h.preferred(h.tree(board,turn))});
assert.deepEqual(results.map(n=>[n.move,n.score,n.plies]),[['C4',1,3],['D3',1,6],['D2',0,6],['C2',1,1]]);
console.log('Four certificates match. Cross-axis priority, illegal histories, turn ownership, twin mutation, draw and proof bound passed.');
const lesson=require('../lesson.js');
assert.equal(lesson.assess(s[3],'D3').passed,false);
assert.equal(lesson.assess(s[3],'C2').passed,true);
assert.equal(lesson.assess(s[0],'B4').passed,false);
assert.deepEqual(lesson.principal(lesson.assess(s[0],'B4').node),['B4','C4','D1','C2']);
assert.equal(lesson.assess(s[2],'D2').passed,true);
console.log('Same-game-result/opposite-objective verdicts and an actual refutation passed.');
