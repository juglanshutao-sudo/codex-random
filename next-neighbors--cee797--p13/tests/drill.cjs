const assert = require('node:assert/strict');
const fs = require('node:fs');
const {rounds,endDrill,pose} = require('../dance.js');
const summary = [];
for(let n=3;n<=12;n++){
  const all=rounds(n);
  for(let id=0;id<n;id++) for(const side of ["队首","队尾"]){
    const drill=endDrill(all,id,side), e=drill.event, first=drill.steps[0],last=drill.steps.at(-1);
    const i=side==="队首"?0:n-1, delta=i===0?1:-1;
    assert.equal(all[drill.wait][i].id,id);
    assert.equal(all[drill.wait][i].dir,-delta);
    assert.equal(all[last.r][i].dir,delta);
    assert.equal(all[last.r][i+delta].id,e.neighbor);
    assert.equal(e.facing,delta>0?"队尾":"队首");
    assert.equal(last.repeat,drill.wait===2*n-1);
    if(drill.wait===0) assert.deepEqual([first.r,first.t],[0,0]);
    else assert.deepEqual([first.r,first.t],[drill.wait-1,60]);
    const start=pose(all[last.r],0), end=pose(all[drill.wait],64);
    for(const p of end.filter(p=>p.id===id)){
      const q=start.find(q=>q.id===id&&q.role===p.role);
      const neighbor=start.find(q=>q.id===e.neighbor&&q.role!==p.role);
      assert.equal(p.x,neighbor.x);
      assert.equal(p.x<0?e.left:e.right,p.role===0?"甲":"乙");
      assert.ok(Math.hypot(q.x-p.x,q.y-p.y)<1e-8);
      assert.equal(Math.round(Math.abs(p.heading)),Math.round(Math.abs(q.heading)));
      assert.equal(Math.abs(p.y-neighbor.y),1);
    }
    summary.push([n,id+1,side,drill.wait+1,last.r+1,e.neighbor+1,drill.steps.length,last.repeat]);
  }
}
fs.writeFileSync('evidence/v3/drills.csv',['couples,id,end,waiting_round,next_round,next_neighbor,stations,cycle_wrap',...summary.map(r=>r.join(','))].join('\n')+'\n');
console.log(summary.length+' end drills checked; '+summary.filter(r=>r.at(-1)).length+' cross the cycle boundary.');
