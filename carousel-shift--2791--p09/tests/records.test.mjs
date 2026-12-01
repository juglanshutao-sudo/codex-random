import assert from "node:assert/strict";
import test from "node:test";
import {readFileSync} from "node:fs";
import {records} from "../records.mjs";
const levels=JSON.parse(readFileSync(new URL("../levels.json",import.meta.url)));
function memory(entries){
  const data=new Map(entries);
  return {getItem:key=>data.get(key)??null,setItem:(key,val)=>data.set(key,val)};
}
test("migration validates wins and ignores mismatched score keys",()=>{
  const disk=memory([
    ["carouselShift.v2.score.01.1","OTI"],
    ["carouselShift.v2.score.01.2","OT"],
    ["carouselShift.v2.score.01.4","WOTI"],
    ["carouselShift.v2.current","broken"],
    ["carouselShift.v1",JSON.stringify({current:"CS1/01/O",best:{"01":"OTI","02":"X"}})]
  ]);
  const ledger=records(levels,disk);
  assert.deepEqual(ledger.initial,{index:0,route:"O"});
  assert.deepEqual(ledger.best,{"01":"OTI"});
  assert.equal(disk.getItem("carouselShift.v2.score.01.3"),"OTI");
});
test("unavailable storage permits volatile best replay",()=>{
  const ledger=records(levels,{getItem(){throw Error("denied")},setItem(){throw Error("denied")}});
  ledger.add(levels[0],"OTI");ledger.save(levels[0],"OTI");
  assert.equal(ledger.available,false);
  assert.deepEqual(ledger.best,{"01":"OTI"});
});
