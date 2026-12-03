import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {locateDrops,atEvent,tryCorrection} from '../rehearsal.mjs';
import {count} from '../engine.mjs';
const r=JSON.parse(readFileSync(new URL('../evidence/sample-run.json',import.meta.url)));
const old=JSON.stringify(r),marks=locateDrops(r);assert.equal(marks.length,3);
for(const m of marks){
  const before=atEvent(r,m.index-1);
  assert.equal(before.fall,null);assert.ok(before.hands[m.event.hand]>0);
  assert.equal(atEvent(r,m.index).fall.reason,m.fall.reason);assert.ok(m.fall.recovered>=m.fall.t);
  const ts=before.last+10;
  const corrected={...m.event,t:ts,off:false,station:0,slot:1};
  assert.ok(tryCorrection(before,corrected,m));
  assert.equal(count(before),12);assert.equal(JSON.stringify(r),old);
}
const tied=structuredClone(r);for(const e of tied.events)e.t=500;
const a=locateDrops(tied)[0];assert.equal(atEvent(tied,a.index-1).fall,null);assert.ok(atEvent(tied,a.index).fall);
console.log('3 recorded fumbles restored at exact event boundary, 3 alternate releases, constant inventory, original input immutable, same-millisecond event ordering pass');
