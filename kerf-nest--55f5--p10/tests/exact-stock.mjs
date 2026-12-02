import assert from 'node:assert/strict';
import {defaults,sheet,exportSVG} from '../sheet.mjs';
import {packStock} from '../stock.mjs';

const results=[];
for(const kerf of [.02,.05,.21,.24,.3]){
  const plan=sheet({...defaults,kerf});
  const width=136+kerf,height=96+kerf;
  const pages=packStock(plan,width,height,false);
  const names=pages.flatMap(p=>p.panels.map(f=>f.name)).sort();
  assert.deepEqual(names,['Back','Base','Front','Left','Lid','Right']);
  const lidPage=pages.find(p=>p.panels.some(f=>f.name==='Lid'));
  const svg=exportSVG(lidPage);
  assert.ok(svg.includes('width="'+width+'mm" height="'+height+'mm"'));
  const points=svg.match(/<path id="lid" d="([^"]+)"/)[1].match(/[ML][^MLZ]+/g)
    .map(p=>p.slice(1).trim().split(' ').map(Number));
  const xs=points.map(([x])=>x),ys=points.map(([,y])=>y);
  const gaps=[Math.min(...xs),Math.min(...ys),width-Math.max(...xs),height-Math.max(...ys)];
  assert.ok(gaps.every(g=>Math.abs(g-5)<1e-12));
  for(const deficit of [0.000001,0.000000001]){
    assert.throws(()=>packStock(plan,width-deficit,height,false),/Lid needs/);
    assert.throws(()=>packStock(plan,width,height-deficit,false),/Lid needs/);
  }
  results.push({kerf,width,height,sheets:pages.length,exportedMargins:gaps});
}
console.log(JSON.stringify({exactFits:results,rejectedUndersize:20},null,2));
