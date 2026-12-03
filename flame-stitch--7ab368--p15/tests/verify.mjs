import assert from 'node:assert/strict';
import fs from 'node:fs';
import {presets,compile,ledger,drawing,normalize} from '../pattern.mjs';
let charts=0,stitches=0;
for(const p of presets)for(const width of [4,19,96])for(const height of [4,15,96])for(const origin of [-96,-1,0,1,96])for(const span of [2,7,12]){
  const d=compile({...p,width,height,origin,span}),cells=new Uint8Array(width*height),lines=ledger(d).trim().split('\n').slice(1);
  assert.equal(d.stitches.length,lines.length);assert.equal(d.counts.reduce((a,c)=>a+c.front,0),width*height);
  lines.forEach((line,i)=>{
    const [id,col,band,start,end,color,front,clipped]=line.split(',').map(Number);
    assert.equal(id,i+1);assert.ok(0<=start&&start<end&&end<=height);assert.equal(end-start,front);
    assert.equal(clipped,+(front<span));assert.equal(color,1+((band%p.colors.length+p.colors.length)%p.colors.length));
    for(let row=start;row<end;row++)cells[col*height+row]++;
  });assert.ok(cells.every(v=>v===1));charts++;stitches+=lines.length;
}
for(const invalid of [{steps:[]},{height:3},{origin:1.5},{colors:['red','#254353']},{span:13},{name:' '}]){
  assert.throws(()=>normalize({...presets[0],...invalid}));
}
for(const p of presets){
  const d=compile(p);let svg=drawing(d,{symbol:true,print:true});assert.equal((svg.match(/data-id=/g)||[]).length,d.stitches.length);
  assert.ok(svg.includes('针谱'));
}
assert.ok(!drawing(compile({...presets[0],name:'<tag>'})).includes('<tag>'));
console.log(JSON.stringify({scanned_charts:charts,ledger_stitches:stitches,invalid_cases:6,coverage:'every cell exactly once'}));

const {checkpoint,restore,nextOpen,remap}=await import('../progress.mjs');
let masks=0;
for(let bits=0;bits<256;bits++){
  const done=new Set([...Array(8)].map((_,i)=>i+1).filter(id=>bits & (1<<(id-1))));
  for(let needle=1;needle<=8;needle++){
    const rebuilt=restore(checkpoint(done,needle),8);assert.deepEqual(rebuilt.done,done);assert.equal(rebuilt.needle,needle);
    const wrapped=[1,2,3,4,5,6,7,8].map(i=>1+(needle-1+i)%8).find(id=>!done.has(id));
    assert.equal(nextOpen(done,needle,8),wrapped??null);masks++;
  }
}
for(const runs of [[[0,2]],[[1,3],[3,4]],[[5,4]],[[1,9]],[[1,2.5]]])assert.throws(()=>restore({needle:1,runs},8));
const old=compile(presets[0]), subset=new Set([1,6,45,180]);
const identical=compile({...presets[0],name:'新图名'});assert.deepEqual(remap(subset,old,identical),subset);
const recolored=compile({...presets[0],colors:presets[0].colors.map(()=>'#ffffff')});assert.equal(remap(subset,old,recolored).size,0);
console.log(JSON.stringify({completion_cursor_pairs:masks,invalid_runs:5,remap:'unchanged holes and color only'}));
