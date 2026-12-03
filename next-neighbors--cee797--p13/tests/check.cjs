const assert=require('node:assert/strict');
const fs=require('node:fs');
const {score,groups,rounds,pose,figure}=require('../dance.js');
const hand={
3:['123','213','231','321','312','132','123'],
4:['1234','2143','2413','4231','4321','3412','3142','1324','1234'],
5:['12345','21435','24153','42513','45231','54321','53412','35142','31524','13254','12345']
};
const header='couples,round,order_head_to_foot,active_couples,waiting_couples,positions_checked';
let log=[header], total=0, returned=0, closest=Infinity;
for(let n=3;n<=12;n++){
 const all=rounds(n);
 const encounters=Array.from({length:n},()=>Array(n).fill(0));
 for(let r=0;r<=2*n;r++){
  const rows=all[r],{active,waiting}=groups(rows);
  if(hand[n]) assert.equal(rows.map(p=>p.id+1).join(''),hand[n][r]);
  for(let id=0;id<n;id++){
    const phase=((id%2?2*n-1-id:id)+r)%(2*n);
    const expectedRow=phase<n?phase:2*n-1-phase;
    assert.deepEqual(rows[expectedRow],{id,dir:phase<n?1:-1});
  }
  if(r===2*n){assert.deepEqual(rows,all[0]);continue}
  for(const [i,j] of active){encounters[rows[i].id][rows[j].id]++;encounters[rows[j].id][rows[i].id]++}
  const next=all[r+1], start=pose(next,0);
  for(const p of pose(rows,64)){
    const s=start.find(q=>p.id===q.id&&p.role===q.role);
    assert.ok(Math.hypot(p.x-s.x,p.y-s.y)<1e-8);
  }
  for(const i of waiting){
    assert.ok([0,n-1].includes(i));assert.equal(next[i].dir,-rows[i].dir);
    assert.ok(groups(next).active.flat().includes(i)); returned++;
  }
  for(let t=0;t<=64;t+=.5){
    const dancers=pose(rows,t);
    for(const [i,p] of dancers.entries()){
      for(const q of dancers.slice(i+1)) closest=Math.min(closest,Math.hypot(p.x-q.x,p.y-q.y));
    }
    total+=dancers.length;
  }
  if(hand[n]) log.push([n,r+1,rows.map(p=>p.id+1).join(' '),active.map(([i,j])=>[rows[i].id+1,rows[j].id+1].join('/')).join(' '),waiting.map(i=>rows[i].id+1).join(' '),129*2*n].join(','));
 }
 for(let i=0;i<n;i++) for(let j=0;j<n;j++) assert.equal(encounters[i][j],i===j?0:2);
}
const startRows=rounds(4)[0];
const landmarks=[[0,-.5,0],[2,-.245,.5],[4,-.5,1],[8,-.5,0],[12,-.5,1],[16,-.5,0],[20,.5,1],[24,-.5,0],[28,-.14,0],[32,-.5,0],[36,.5,1],[40,-.5,0],[44,.5,1],[48,-.5,0],[52,.5,1],[56,-.5,0],[58,-.39,.11],[60,-.5,0],[62,-.38,.5],[64,-.5,1]];
for(const [t,x,y] of landmarks){
 const p=pose(startRows,t)[0];assert.ok(Math.hypot(x-p.x,y-p.y)<1e-7);
}
assert.equal(score.reduce((v,f)=>v+f.len,0),64);assert.ok(closest>.1);
for(let t=0;t<64;t++)assert.equal(figure(t).phrase,['A1','A2','B1','B2'][Math.floor(t/16)]);
fs.writeFileSync('evidence/v0-rounds.csv',log.join('\n')+'\n');
console.log(JSON.stringify({sizes:[3,12],sampledDancerPositions:total,endReentries:returned,minimumSampledSeparation:closest,unit:'row interval',stepBeats:.5},null,2));
