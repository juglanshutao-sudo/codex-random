const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const D=require("../dsp.js");
const N=require("../score.js");
const {readFileSync}=require("node:fs");
const {join}=require("node:path");
const dir=join(__dirname,"../examples");
const base=D.presets[1];
const delayed={...base,version:2,name:"Afterbeat hinge",timing:[0,3,4,6,8,10,12,14,16]};
const src=D.source();
for(const s of D.presets.slice(0,3)){
  const wav=D.wav(D.render(s,src));
  const file=readFileSync(join(dir,s.name.toLowerCase().replaceAll(" ","-")+".wav"));
  assert.deepEqual(Buffer.from(wav),file);
}
assert.deepEqual(D.times(base),[0,2,4,6,8,10,12,14,16]);
assert.deepEqual(D.times(delayed),delayed.timing);
for(const invalid of [[0,4,4,6,8,10,12,14,16],[0,3.1,4,6,8,10,12,14,16],[1,3,4,6,8,10,12,14,16],[0,3,4,6,8,10,12,14,17]]){
  assert.throws(()=>D.check({...delayed,timing:invalid}));
}
const ramp=Float32Array.from({length:101},(_,i)=>i/100);
const straight=D.render(base,ramp,32000,0), shifted=D.render(delayed,ramp,32000,0);
for(const [n,a,b] of [[10000,.76,.08+.68*2/3],[15000,.42,.76],[20000,.08,.08]]){
  assert(Math.abs(straight[n]-a)<1e-6 && Math.abs(shifted[n]-b)<1e-6);
  console.log("frame",n,"straight",straight[n].toFixed(5),"late",shifted[n].toFixed(5));
}
assert.deepEqual(straight.slice(20000),shifted.slice(20000));
const partial={...delayed,gates:"0010"+"0".repeat(12)};
const cut=D.render(partial,src);
assert(cut.slice(0,10000).every(v=>v===0) && cut.slice(15000).every(v=>v===0));
assert(cut.slice(10100,14899).some(v=>Math.abs(v)>.1));
const stopped=D.render({...delayed,positions:[8,8,42,45,40,45,40,45,40]},src);
assert(stopped.slice(0,15000).every(v=>v===0));
const svg=N.drawing(delayed,800,-1,true);
const expectedX=44+(782-44)*3/16;
assert(svg.includes('cx="'+expectedX+'"'));
console.log("same four-beat length",cut.length,"retimed closed/hold exact zeros, legacy WAV × 3 unchanged; retimed SVG x",expectedX);
console.log("afterbeat hinge WAV sha256",crypto.createHash("sha256").update(D.wav(D.render(delayed,src))).digest("hex"));
