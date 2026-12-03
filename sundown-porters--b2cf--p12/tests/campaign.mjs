import assert from 'node:assert/strict';
import {compile,initial,step,solve,replay} from '../engine.mjs';
import {yards} from '../levels.mjs';
const ledger=[];
for(const [i,raw] of yards.entries()){
  const l=compile(raw), s=initial(l);
  const {path,visited}=solve(l);
  assert.ok(path);
  const {kind,frames}=replay(l,path);
  assert.equal(kind,'won');
  const noPush=solve(l,s,{noPush:true}),noWait=solve(l,s,{noWait:true});
  if(i>=2) assert.equal(noPush.path,null);
  if(i===1 || i>=3) assert.equal(noWait.path,null);
  const transfers=frames.filter(r=>!r.nowShade.includes('roof') && !r.nextShade.includes('roof') && r.nowShade.every(k=>!r.nextShade.includes(k)));
  assert.ok(transfers.length);
  for(const [j,r] of frames.entries()){
    assert.deepEqual(replay(l,path.slice(0,j+1)).state,r.after);
    assert.ok(r.nowShade.length && r.nextShade.length);
  }
  ledger.push({id:raw.id,name:raw.name,path,turns:path.length,pushes:frames.filter(r=>r.pushed>=0).length,transfers:transfers.length,visited,noPush,noWait,
    actions:frames.map((r,j)=>({beat:j+1,action:r.action,position:r.after.p,phase:r.phase,nextPhase:r.after.phase,nowShade:r.nowShade,nextShade:r.nextShade,pushed:r.pushed,kind:r.kind}))});
}
const l=compile(yards[0]), s=initial(l);
assert.equal(step(l,s,'?').kind,'blocked');
assert.deepEqual(s,initial(l));
assert.throws(()=>replay(l,'UUUUUUUUUU'));
console.log(JSON.stringify(ledger,null,2));
