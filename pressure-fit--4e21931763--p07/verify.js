"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs"),path=require("node:path"),cp=require("node:child_process");
const api=require("./fit.js");
const data=n=>JSON.parse(fs.readFileSync(path.join(__dirname,"data",n),"utf8"));
const near=(a,b,t=1e-9)=>assert.ok(Math.abs(a-b)<=t,`${a} vs ${b}`);
const meta=data("dtu-meta.json"),csv=fs.readFileSync(path.join(__dirname,"data/dtu-readings.csv"),"utf8");
const dtu={...meta,readings:api.readCsv(csv)},f=api.fit(dtu);
near(f.c,15.95,.01);near(f.n,.8234,.00011);near(f.qRef,399.712795,.000001);near(f.ach,3.170227,1e-6);
const raw=fs.readFileSync(path.join(__dirname,"data/dtu-annex-f.csv"),"utf8").trim().split("\n").slice(1);
const err=f.rows.map((r,i)=>Math.abs(r.residPct-Number(raw[i].split(",").at(-1))));
assert.ok(Math.max(...err)<.30);
console.log("DTU",f.rows.length,"points; maximum printed residual gap (percentage points)",Math.max(...err));
const synth=data("retrofit-demo.json"), a=synth.runs[0],b=synth.runs[1];
near(api.fit(a).c,23,1e-8);near(api.fit(a).n,.65);
near(api.compare(synth.runs,50).percent,100*(18/23-1),1e-8);
for(const [unit,factor] of Object.entries(api.factors)){
 const r=api.fit({...a,flowUnit:unit,readings:a.readings.map(x=>({...x,flow:x.flow/factor}))});
 near(r.qRef,api.fit(a).qRef);near(r.ach,api.fit(a).ach);
}
const corrected={...dtu,pressureMode:"corrected",readings:dtu.readings.map(x=>({...x,pressure:x.pressure-f.baseline}))};
near(api.fit(corrected).qRef,f.qRef);near(api.fit({...corrected,direction:"positive",readings:corrected.readings.map(x=>({...x,pressure:-x.pressure}))}).qRef,f.qRef);
const noisy=structuredClone(a);noisy.readings[3].flow*=1.30;
const nfit=api.fit(noisy);
near(nfit.rows[3].dropPct,100*(api.fit(a).qRef/nfit.qRef-1));
assert.ok(api.fit(dtu,80).extrapolated);assert.ok(!api.fit(a,60).extrapolated);
assert.equal(api.fit({...a,readings:a.readings.slice(0,2)}).rows[0].dropPct,null);
assert.equal(api.fit({...a,readings:a.readings.map(x=>({...x,flow:120}))}).r2,null);
for(const bad of [{volumeM3:0},{flowKind:"fan"},{pressureMode:"raw",baselinePrePa:null},{direction:"positive"},{readings:[a.readings[0]]},{flowUnit:"kg/h"},{readings:[a.readings[0],a.readings[0]]},{readings:[a.readings[0],{pressure:-30,flow:-1}]}]) assert.throws(()=>api.fit({...a,...bad}));
assert.throws(()=>api.readCsv("pressure_pa,flow\n,2\n-3,4"));
for(const wrong of [{direction:"positive"},{flowKind:"fan"},{preparation:"open"},{volumeM3:320},{building:"House B"}]) assert.ok(api.compare([a,{...b,...wrong}],50).note);
assert.ok(api.compare(synth.runs,80).note);
const temp=fs.mkdtempSync(path.join(require("node:os").tmpdir(),"pressurefit-check-"));
try {
 const first=path.join(temp,"first"),second=path.join(temp,"second");
 for(const args of [["import",path.join(__dirname,"data/dtu-meta.json"),path.join(__dirname,"data/dtu-readings.csv"),first],["open",path.join(first,"workspace.json"),second]]){
   cp.execFileSync(process.execPath,[path.join(__dirname,"cli.js"),...args]);
 }
 for(const name of ["workspace.json","summary.json","residuals-1.csv"]) assert.deepEqual(fs.readFileSync(path.join(first,name)),fs.readFileSync(path.join(second,name)));
} finally {fs.rmSync(temp,{recursive:true,force:true});}
console.log("Known C,n; unit and sign invariance; corrected pressure; before/after; LOO perturbation; interpolation/extrapolation; invalid data; reopen byte identity: PASS.");
