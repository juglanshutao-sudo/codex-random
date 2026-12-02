import assert from 'node:assert/strict';
import {defaults,sheet,exportSVG} from '../sheet.mjs';
import {packStock} from '../stock.mjs';
const plan=sheet(defaults);
let checked=0, rotations=0;
for(const [w,h,rotate,count] of [[300,200,true,2],[160,120,true,6],[105,165,true,5],[500,300,false,1]]){
  const pages=packStock(plan,w,h,rotate);
  assert.deepEqual(pages,packStock(plan,w,h,rotate));
  assert.equal(pages.length,count);
  const names=[];
  for(const page of pages){
    const boxes=[];
    assert.equal(page.width,w);assert.equal(page.height,h);
    const svg=exportSVG(page);
    for(const match of svg.matchAll(/<path id="([^"]+)" d="([^"]+)"/g)){
      const coords=match[2].match(/[ML][^MLZ]+/g).map(s=>s.slice(1).trim().split(' ').map(Number));
      const xs=coords.map(v=>v[0]),ys=coords.map(v=>v[1]);
      const box=[Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)];
      assert.ok(box[0]>=4.999999 && box[1]>=4.999999 && box[2]<=w-4.999999 && box[3]<=h-4.999999);
      for(const b of boxes)assert.ok(box[2]+7.999999<=b[0] || b[2]+7.999999<=box[0] || box[3]+7.999999<=b[1] || b[3]+7.999999<=box[1]);
      boxes.push(box);
      const face=page.panels.find(p=>p.name.toLowerCase()===match[1]);
      const original=plan.panels.find(p=>p.name===face.name);
      assert.equal(coords.length,original.cut.length);
      coords.forEach(([x,y],i)=>{
        // Inverse placement and, where applicable, a right-angle unrotation.
        const u=x-face.dx,v=y-face.dy;
        const [xx,yy]=face.rotated?[v,-u]:[u,v];
        assert.ok(Math.abs(xx-original.cut[i][0])<1e-9 && Math.abs(yy-original.cut[i][1])<1e-9);
      });
      names.push(match[1]); checked++;rotations+=Number(face.rotated);
    }
  }
  assert.deepEqual(names.sort(),['back','base','front','left','lid','right']);
}
assert.throws(()=>packStock(plan,105,165,false),/Lid needs/);
assert.throws(()=>packStock(plan,50,70,true),/Lid needs/);
for(const value of [0,NaN,5001])assert.throws(()=>packStock(plan,value,400,true),/stock width/);
console.log(JSON.stringify({stockFixtures:4,verifiedCutPaths:checked,rotatedPanels:rotations,rejected:5,allPanelsRecoverOriginalCut:true}));
