// Check the printable polygons and holes before regenerating the full sheet.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {acts} from '../playbill.mjs';
const cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
const on=(a,b,p)=>cross(a,b,p)===0 && p.every((v,i)=>v>=Math.min(a[i],b[i]) && v<=Math.max(a[i],b[i]));
function touch(a,b,c,d){
 return on(a,b,c)||on(a,b,d)||on(c,d,a)||on(c,d,b)||(cross(a,b,c)*cross(a,b,d)<0&&cross(c,d,a)*cross(c,d,b)<0);
}
const edges=r=>r.map((p,i)=>[p,r[(i+1)%r.length]]);
function inside(r,[x,y]){
 let yes=false;
 for(const [a,b] of edges(r)) if ((a[1]>y)!=(b[1]>y) && x<a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1])) yes=!yes;
 return yes;
}
for(const [i,a] of acts.entries()){
 let holes=0;
 for(const p of a.panels){
  const [outer,...cuts]=p.rings;holes+=cuts.length;
  assert.deepEqual(outer.slice(0,2),[[0,0],[0,6]]);assert.deepEqual(outer.slice(-2),[[p.width,6],[p.width,0]]);
  for(const [k,r] of p.rings.entries()){
    const e=edges(r);
    for(let m=0;m<e.length;m++)for(let n=m+2;n<e.length;n++){
      if(!m&&n===e.length-1) continue;
      assert.ok(!touch(...e[m],...e[n]),p.name+' self-crossing '+[k,m,n]);
    }
  }
  for(const [k,cut] of cuts.entries()){
    assert.ok(cut.every(pt=>inside(outer,pt)),p.name+' hole outside');
    for(const r of [outer,...cuts.slice(0,k)]){
      assert.ok(edges(cut).every(e=>edges(r).every(f=>!touch(...e,...f))),p.name+' intersecting cuts');
    }
  }
 }
 const svg=readFileSync(new URL('../patterns/act-'+(i+1)+'.svg',import.meta.url),'utf8');
 assert.match(svg,/width="297mm" height="210mm"/);
 assert.ok(a.panels.reduce((w,p)=>w+p.width,0)<=267);
 console.log(JSON.stringify({act:i+1,widthMm:a.panels.reduce((w,p)=>w+p.width,0),creases:a.panels.length-1,holes,hingeMm:6}));
}
