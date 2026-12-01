const assert=require('node:assert/strict');
const fs=require('node:fs');
const {W,H,N,sample,simulate,decompose,brush,encode,decode,proof}=require('./engine');
const report=[];
for(let k=0;k<4;k++){
  const target=sample(k),{masks,counts}=decompose(target),stages=simulate(masks);
  assert.equal(counts.reduce((a,b)=>a+b,0),N);
  assert.deepEqual(stages[3].shell,target);
  for(let i=0;i<N;i++){
    assert.equal(masks.reduce((a,m)=>a+m[i],0),target[i]<4?1:0);
    for(let pass=0;pass<4;pass++){
      assert.equal(stages[pass].shell[i],Math.min(target[i],pass+1));
      assert.equal(stages[pass].sealed[i],+(target[i]<=pass));
    }
  }
  const round=decode(encode(target,k,360));assert.deepEqual(round.target,target);assert.equal(round.turn,360);
  if(k<3)assert(counts.every(c=>c>0));
  report.push({pattern:k,counts,pixels:N,passes:4});
}
const plate=new Uint8Array(N),cy=H/2;
brush(plate,0,(cy+.5)/H,2.5,3);
assert.equal(plate[cy*W],3);assert.equal(plate[(cy+1)*W-1],3);assert.equal(plate[cy*W+W/2],0);
const polar=new Uint8Array(N);brush(polar,0,0,1.5,1);
assert(polar.slice(0,W).some(x=>x===1));assert(!polar.slice(W*4).some(Boolean));
const single=new Uint8Array(N);single[W+1]=2;assert.deepEqual(simulate(decompose(single).masks)[3].shell,single);
const corrupted=encode(sample(0),0,0);corrupted.pixels='////'+corrupted.pixels.slice(4);assert.throws(()=>decode(corrupted));
const original=sample(0),{masks}=decompose(original);
const xml=proof(masks,0),paths=Array.from(xml.matchAll(/transform="scale\([^"]+\)" fill="[^"]+" d="([^"]*)"/g),m=>m[1]);
assert.equal(paths.length,4);
paths.forEach((path,k)=>{
  const rebuilt=new Uint8Array(N);
  for(const m of path.matchAll(/M(\d+) (\d+)h(\d+)v1h-(\d+)z/g)){
    const [,x,y,len,back]=m.map(Number);assert.equal(len,back);rebuilt.fill(1,y*W+x,y*W+x+len);
  }
  assert.deepEqual(rebuilt,masks[k]);
});
console.log(JSON.stringify({samples:report,checks:['round-trip','mutually-exclusive masks','monotone protection','seam brush','pole clipping','one-pixel motif','empty passes','invalid archive','SVG masks reconstructed']},null,2));
if(process.argv.includes('--proof'))fs.writeFileSync('evidence/solar-proof.svg',xml);
