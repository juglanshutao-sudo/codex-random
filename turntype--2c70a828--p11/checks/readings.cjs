const assert=require('node:assert/strict');
const m=require('../model.js'),p=require('../proof.js');
let slots=0,files=0;
for(let n=1;n<=12;n++){
  const face='ABCDEFGHIJKL'.slice(0,n),back='ZYXWVUTSRQPO'.slice(0,n);
  const plate=m.project(face,back);
  const perfect=p.make(plate,face.toLowerCase(),back.toLowerCase());
  assert.ok([...p.inspect(perfect,'front'),...p.inspect(perfect,'back')].every(item=>item.match));
  for(let i=0;i<n;i++){
    for(const side of ['front','back']){
      const answers={front:face,back:back},word=answers[side];
      answers[side]=word.slice(0,i)+'?'+word.slice(i+1);
      const session=p.make(plate,answers.front,answers.back);
      const restored=p.read(JSON.parse(JSON.stringify(session)));
      const findings=p.inspect(restored,side).filter(item=>!item.match);
      assert.equal(findings.length,1);assert.equal(findings[0].slot,i);
      assert.equal(findings[0].frontSlot,side==='front'?i:n-1-i);
      assert.equal(findings[0].read,'?');slots++;files++;
    }
  }
}
const original=m.sample('no'),proof=p.make(original,'NO','ON');
m.dot(original,false,1,0,0,true);
assert.equal(proof.project.grids[1][0][0],'0');
for(const v of [null,{}, {...proof,version:2},{...proof,readings:{front:'NO',back:'ß'}},
  {...proof,readings:{front:'**',back:'ON'}},{...proof,readings:{front:'',back:'ON'}},
  {...proof,readings:{front:'N',back:'ON'}},{...proof,project:{...original,grids:[]}}]) assert.throws(()=>p.read(v));
console.log(JSON.stringify({lengths:[1,12],per_direction_mismatch_slots_verified:slots,portable_records_reopened:files,invalid_records_rejected:8,snapshot_isolation:true},null,2));
