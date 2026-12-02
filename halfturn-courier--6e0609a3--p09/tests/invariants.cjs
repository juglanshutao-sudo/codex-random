const assert=require('node:assert/strict');
const E=require('../engine.js'), levels=require('../levels.js');
/* Independent orientation double cover: the traveller is always right-handed
   on a cylinder twice as long as the strip. Project only to query paper ink. */
function cover(l) {
  const w=l.map[0].length,h=l.map.length;
  const project=([u,v,d,k])=>{
    const f=Number(u>=w);
    return {x:u%w,y:f?h-1-v:v,dir:f?(4-d)%4:d,face:f,stamp:k};
  };
  const lift=s=>[s.x+w*s.face,s.face?h-1-s.y:s.y,s.face?(4-s.dir)%4:s.dir,s.stamp];
  const same=(a,b)=>a.x===b.x&&a.y===b.y;
  const matches=(a,b)=>(a.face==null||a.face===b.face)&&(a.dir==null||a.dir===b.dir);
  const finished=a=>a.stamp===l.stamps.length&&same(l.goal,a);
  function transition(t,a) {
    const before=project(t);
    if(finished(before))return null;
    let [u,v,d,k]=t;
    if(a==='L')return [u,v,(d+3)%4,k];
    if(a==='R')return [u,v,(d+1)%4,k];
    if(d===0)u++;if(d===2)u--;if(d===1)v++;if(d===3)v--;
    u=(u+2*w)%(2*w);
    if(v<0 || v>=h)return null;
    const dest=project([u,v,d,k]);
    if(l.map[dest.y][dest.x]==='#' || l.gates.some(g=>same(g,dest)&&!matches(g,dest)))return null;
    if(l.stamps[k]&&same(l.stamps[k],dest)&&matches(l.stamps[k],dest))k++;
    return [u,v,d,k];
  }
  function distance(s){
    const init=lift(s),q=[[init,0]],visited=new Set([init.join()]);
    for (let i=0;i<q.length;i++){
      const [t,n]=q[i];
      if(finished(project(t)))return n;
      for(const a of ['R','F','L']){
        const r=transition(t,a); if(!r||visited.has(r.join()))continue;
        q.push([r,n+1]);visited.add(r.join());
      }
    }return null;
  }
  return {project,lift,transition,distance};
}
const witnesses=[];
let trial=0,gateReject=0,order=0,stampsRejected=0;
for(const l of levels){
  const ref=cover(l),w=l.map[0].length,h=l.map.length;
  assert(l.map.every(r=>r.length===w));
  for (const p of [l.start,l.goal,...l.stamps,...l.gates])assert.equal(l.map[p.y][p.x],'.');
  for(let x=0;x<w;x++)for(let y=0;y<h;y++){
    if(l.map[y][x]==='#')continue;
    for(let face=0;face<2;face++)for(let dir=0;dir<4;dir++)for(let stamp=0;stamp<=l.stamps.length;stamp++){
      const s={x,y,face,dir,stamp};
      for (const a of E.actions){
        const t=ref.transition(ref.lift(s),a), r=E.step(l,s,a);
        assert.equal(t===null,Boolean(r.error));
        if(t)assert.deepEqual(ref.project(t),r.state);
        else assert.deepEqual(r.state,s);
        trial++;if(r.error==='gate')gateReject++;if(r.event==='order')order++;if(r.event==='wrongFace')stampsRejected++;
      }
    }
  }
  const s=E.start(l), witness=E.solve(l);
  assert(witness);assert.equal(ref.distance(s),witness.length);
  assert.equal(E.solve(l,s,false),null);
  let curr=s, crossings=0;
  for(const a of witness){const r=E.step(l,curr,a);assert(!r.error);curr=r.state;if(r.seam)crossings++;}
  assert(E.won(l,curr));witnesses.push({name:l.name,steps:witness.length,crossings,actions:witness});
}
const ferry=levels[3],locked={...ferry,map:[...ferry.map]};locked.map[3]='#.#.#.';
assert.equal(E.solve(locked),null,'sealing the westward reverse-face gate must isolate stamp 1');
assert(gateReject>0&&order>0&&stampsRejected>0);
if(process.argv.includes('--json'))console.log(JSON.stringify(witnesses,null,2));
else{
  console.log('Independent double-cover projections agree for '+trial+' individual action attempts.');
  console.log('Rejected gate attempts '+gateReject+'; stamp order refusals '+order+'; wrong face/direction '+stampsRejected+'.');
  for(const w of witnesses)console.log(w.name+' | '+w.steps+' steps | '+w.crossings+' seams | '+w.actions);
  console.log('Individual shortest lengths match independent cover BFS. All five untwisted controls unsolvable.');
  console.log('Ferry challenge without its required asymmetric gate tile: unsolvable.');
}
