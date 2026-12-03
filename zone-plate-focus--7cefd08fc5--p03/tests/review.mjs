import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
import {resolve} from "node:path";
const old = process.argv[2];
const {run} = await import(old ? pathToFileURL(resolve(old)) : "../optics.mjs");
const base = JSON.parse(readFileSync(new URL("../examples/odd16.json",import.meta.url)));
const cases = {
  weakTwo:{mask:"11",startMm:100,endMm:100.00001,points:5},
  weakOne:{mask:"1",startMm:50,endMm:50.000005,points:3},
  equalBright:{mask:"1",focalMm:15,startMm:3,endMm:5,points:2},
  tied:{mask:"1",focalMm:15,startMm:3,endMm:5,points:3},
  dark:{mask:"0000"},
  reference:{mask:"10".repeat(64), designNm:100, probeNm:2000,focalMm:2,
    probeMm:100,startMm:100,endMm:101,points:5}
};
const observations={};
for(const [name,params] of Object.entries(cases)){
  const r=run({...base,...params});
  observations[name]={flat:r.flat, brightestMm:r.brightest.map(p=>p.zMm),
    values:r.samples.length<10 ? r.samples.map(p=>p.intensity) : [r.max],
    edgePhaseErrorRad:r.edgePhaseErrorRad,referenceMm:r.reference.zMm,
    referenceEdgePhaseErrorRad:r.referenceEdgePhaseErrorRad??null};
}
console.log(JSON.stringify(observations,null,2));
if(!old){
  for(const name of ["weakOne","weakTwo"]){
    assert.equal(observations[name].flat,false);
    assert.deepEqual(observations[name].brightestMm,[cases[name].endMm]);
  }
  assert.equal(observations.dark.flat,true);
  assert.equal(observations.equalBright.flat,true);
  assert.deepEqual(observations.tied.brightestMm,[3,5]);
  assert.ok(observations.reference.edgePhaseErrorRad<1e-6);
  assert.ok(observations.reference.referenceEdgePhaseErrorRad>120);
}
