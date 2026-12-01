const assert=require("node:assert/strict");
const o=require("../optics.js");
const size=[360,240], base=o.initial();
function render(state,density) {
  const start=performance.now();
  const field=o.field(state,...size,density);
  return {field,milliseconds:Math.round(performance.now()-start)};
}
function difference(a,reference) {
  let abs=0,sq=0,max=0,energy=0;
  for(let i=0;i<a.length;i++){
    const e=Math.abs(a[i]-reference[i]);
    abs+=e;sq+=e*e;max=Math.max(max,e);energy+=a[i];
  }
  return {mean_absolute:abs/a.length,rms:Math.sqrt(sq/a.length),peak_absolute:max,mean_flux:energy/a.length};
}
// The dense reference uses equal fixed strata on the identical refracted mesh.
const records=[];
for(const [scenario,state] of [
  ["estuary",base],
  ["blue-four",{...base,seed:811,angle:17,time:13.5,sources:[...base.sources,{x:.525,y:.5}]}],
  ["oblique",{...base,angle:45,strength:1}]
]) {
  const legacy={...state,format:"ripple-lantern/1"};
  const ref=render(legacy,8),fixed=render(legacy,2),adaptive=render(state,2);
  const before=difference(fixed.field,ref.field),after=difference(adaptive.field,ref.field);
  assert.ok(after.mean_absolute < 0.5*before.mean_absolute,scenario);
  assert.ok(after.rms<before.rms && after.peak_absolute<before.peak_absolute,scenario);
  assert.ok(Math.abs(1-after.mean_flux)<1e-6,scenario);
  records.push({scenario,before,after,milliseconds:{reference:ref.milliseconds,fixed:fixed.milliseconds,adaptive:adaptive.milliseconds}});
}
console.log(JSON.stringify({grid:size,densities:{reference_fixed:8,legacy_fixed:2,adaptive:2},records},null,2));
