const assert = require('node:assert/strict'), crypto=require('node:crypto'),C=require('../canon.js');
function combinations(start,n,k){
  if(!k)return [[]];
  const out=[];
  for(let i=start;i<=n-k;i++) for(const tail of combinations(i+1,n,k-1))out.push([i,...tail]);
  return out;
}
function oracle(n,a){
  if(n%a.length)return [];
  return combinations(1,n,n/a.length-1).map(xs=>[0,...xs]).filter(b=>{
    const beats=Array(n).fill(0);for(const x of a)for(const y of b)beats[(x+y)%n]++;
    return beats.every(x=>x===1);
  });
}
let cases=0;
for(let n=2;n<=10;n++)for(let bits=1;bits<(1<<n);bits++){
  const a=Array.from({length:n},(_,i)=>i).filter(i=>(bits>>i)&1);
  const result=C.solve(n,a),want=oracle(n,a);
  assert.deepEqual(result.solutions.map(xs=>xs.join(',')).sort(),want.map(xs=>xs.join(',')).sort());
  const orbitCount = new Set(want.map(xs=>Array.from({length:n},(_,k)=>xs.map(v=>(v+k)%n).sort((a,b)=>a-b).join(',')).sort()[0])).size;
  assert.equal(Object.keys(result.groups).length,orbitCount);cases++;
}
console.log('Exact solutions and rotation counts agree with combinations oracle:',cases,'motifs');
for(const [n,a,num] of [[12,[0,1,5],1],[12,[0,1,4],0],[12,[0,2,4],3],[16,[0,1,4,5],2],[24,[0,12],2048]]){
  const result=C.solve(n,a);assert.equal(result.solutions.length,num);
  console.log(JSON.stringify({n,motif:a,anchored:num,classes:Object.keys(result.groups).length,period:result.period,branches:result.branches}));
}
for(const bad of [[],[0,0],[0,12],[1,-1],[.5,1],['1']])assert.throws(()=>C.solve(12,bad));
const s=C.preset(0),changed={...s,phases:[0,4,6,9]},map=C.sourceMap(changed);
assert.equal(map.filter(x=>x.length>1).length,2);assert.equal(map.filter(x=>!x.length).length,2);
assert.equal(C.certificate(changed).exact,false);
for(const patch of [{format:'x'},{n:25},{bpm:47},{loops:0},{kit:3},{muted:[true]},{phases:[1,1]},{title:' '}])assert.throws(()=>C.project({...s,...patch}));
for(let j=0;j<3;j++){
  const song=C.preset(j),ev=C.events(song),mix=C.synth(song),buf=Buffer.from(C.wav(mix));
  assert(C.certificate(song).exact);assert.deepEqual(C.project(JSON.parse(JSON.stringify(song))),song);
  assert.equal(ev.data.length,song.n*song.loops);assert.equal(ev.frames,Math.round(24000*30/song.bpm*song.n*song.loops));
  ev.data.forEach((e,i)=>assert(Math.abs(e.frame - i*24000*30/song.bpm)<=.5));
  assert.equal(buf.readUInt32LE(24),24000);assert.equal(buf.readUInt16LE(22),2);assert.equal(buf.readUInt32LE(40),ev.frames*4);
  assert.deepEqual(buf,Buffer.from(C.wav(C.synth(C.project(JSON.parse(JSON.stringify(song)))))));
  const quiet=C.synth({...song,muted:song.muted.map(()=>true)});
  assert(quiet.left.every(x=>x===0)&&quiet.right.every(x=>x===0));
  const stems=song.phases.map((_,v)=>C.synth({...song,muted:song.phases.map((_,k)=>v!==k)}));
  let maxDiff=0,energy=0;
  for(let i=0;i<ev.frames;i++){
    const sum=stems.reduce((acc,st)=>acc+st.left[i],0);maxDiff=Math.max(maxDiff,Math.abs(sum-mix.left[i]));energy+=mix.left[i]**2;
  }
  assert(maxDiff<1e-6);assert(energy/ev.frames>0.0001);
  console.log(JSON.stringify({piece:j,frames:ev.frames,seconds:ev.frames/24000,stemError:maxDiff,rms:Math.sqrt(energy/ev.frames),wavSha256:crypto.createHash('sha256').update(buf).digest('hex')}));
}
console.log('OK');

let checked=0;
for(let n=2;n<=8;n+=2){
  const motif=[0,1], solutions=C.solve(n,motif).solutions, exact=oracle(n,motif);
  const allTargets=exact.flatMap(row=>Array.from({length:n},(_,i)=>row.map(x=>(x+i)%n)));
  for(const input of combinations(0,n,n/2))for(let lock=-1;lock<input.length;lock++){
    const proj={...C.preset(0),n,motif,phases:input}, candidates=allTargets.filter(xs=>lock<0||xs.includes(input[lock]));
    const next=C.repair(proj,solutions,lock);
    if(!candidates.length){assert.equal(next,null);continue;}
    const minimum=Math.min(...candidates.map(xs=>input.filter(x=>!xs.includes(x)).length));
    assert.equal(next.moved.length,minimum);
    assert(C.certificate({...proj,phases:next.phases}).exact);
    if(lock>=0)assert.equal(next.phases[lock],input[lock]);
    checked++;
  }
}
const shifted={...C.preset(0),phases:[1,4,7,11]};
const fix=C.repair(shifted,C.solve(12,shifted.motif).solutions,0);
assert.deepEqual(fix,{phases:[1,4,7,10],moved:[3]});
assert.equal(C.repair({...shifted,motif:[0,1,4]},[],0),null);
console.log(JSON.stringify({repairOracleCases:checked,unanchoredBest:fix}));
