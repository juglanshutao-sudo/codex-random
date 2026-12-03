import {run} from "./optics.mjs";

const byId = id => document.getElementById(id);
const numeric = ["designNm","probeNm","focalMm","probeMm","startMm","endMm","points"];
const fmt = n => Math.abs(n)>0 && Math.abs(n)<0.001 ? n.toExponential(2) : String(Number(n.toFixed(3)));
const zLabel = n => String(Number(n.toPrecision(12)));
let result, plot;

function canvasFrame(id) {
  const canvas = byId(id);
  const rect = canvas.getBoundingClientRect();
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.round(rect.width*ratio);
  canvas.height = Math.round(rect.height*ratio);
  const c = canvas.getContext("2d");
  c.setTransform(ratio,0,0,ratio,0,0);
  return {c,w:rect.width,h:rect.height};
}
function drawMask() {
  const {c,w,h} = canvasFrame("aperture");
  const cx=w/2, cy=h/2-2, radius=Math.min(h*.42,w*.40);
  const mask=result.settings.mask;
  c.strokeStyle="#395150";
  c.beginPath(); c.moveTo(14,cy); c.lineTo(w-14,cy); c.moveTo(cx,9); c.lineTo(cx,h-13); c.stroke();
  for (let i=mask.length-1;i>=0;i--) {
    c.beginPath(); c.arc(cx,cy,radius*Math.sqrt((i+1)/mask.length),0,2*Math.PI);
    c.fillStyle=mask[i]==="1" ? "#b9d8d4" : "#162d2e"; c.fill();
  }
  c.strokeStyle="#829a95"; c.beginPath(); c.arc(cx,cy,radius,0,2*Math.PI); c.stroke();
}
function drawCurve() {
  const {c,w,h}=canvasFrame("curve");
  const left=byId("fitScale").checked ? 58 : 43,right=w-14,top=27,bottom=h-34;
  const s=result.settings;
  const localScale=byId("fitScale").checked;
  const ceiling=Math.max(localScale ? 0 : 4*Math.ceil(s.mask.length/2)**2,result.max,
    byId("sphere").checked ? result.spherical.max : 0,
    result.probe.zMm>=s.startMm && result.probe.zMm<=s.endMm ? result.probe.intensity : 0) || 1;
  const x=z=>left+(z-s.startMm)/(s.endMm-s.startMm)*(right-left);
  const y=v=>bottom-v/ceiling*(bottom-top);
  c.font="10px ui-monospace, monospace"; c.lineWidth=1;
  c.fillStyle="#51625b"; c.fillText("I / I₀",9,15);
  for(let i=0;i<=4;i++) {
    const val=ceiling*i/4, yy=y(val);
    c.strokeStyle="#dfe3db"; c.beginPath(); c.moveTo(left,yy); c.lineTo(right,yy); c.stroke();
    c.fillStyle="#43534c"; c.textAlign="right"; c.fillText(fmt(val),left-5,yy+3);
  }
  const shortSpan=s.endMm-s.startMm < 0.01;
  for(let i=0;i<=4;i++) {
    const z=s.startMm+(s.endMm-s.startMm)*i/4;
    c.textAlign="center"; c.fillText(shortSpan ? fmt((z-s.startMm)*1e6) : fmt(z),x(z),bottom+13);
  }
  c.textAlign="right"; c.fillText(shortSpan ? "Δz (nm) from "+zLabel(s.startMm)+" mm" : "z (mm)",right,h-5);
  const ref=result.reference.zMm;
  if(ref>=s.startMm && ref<=s.endMm){
    c.strokeStyle="#657569"; c.setLineDash([3,4]); c.beginPath();
    c.moveTo(x(ref),top-7); c.lineTo(x(ref),bottom); c.stroke(); c.setLineDash([]);
  }
  c.strokeStyle="#246e8f"; c.lineWidth=2.3; c.beginPath();
  result.samples.forEach((p,i)=>i ? c.lineTo(x(p.zMm),y(p.intensity)) : c.moveTo(x(p.zMm),y(p.intensity)));
  c.stroke();
  if(result.samples.length<=50){
    c.fillStyle="#246e8f";
    result.samples.forEach(p=>{c.beginPath();c.arc(x(p.zMm),y(p.intensity),2.5,0,2*Math.PI);c.fill();});
  }
  if(byId("sphere").checked){
    c.strokeStyle="#8a4b80"; c.lineWidth=2.1; c.setLineDash([6,3]); c.beginPath();
    result.spherical.samples.forEach((p,i)=>i ? c.lineTo(x(p.zMm),y(p.intensity)) : c.moveTo(x(p.zMm),y(p.intensity)));
    c.stroke(); c.setLineDash([]);
  }
  const probe=result.probe;
  if(probe.zMm>=s.startMm && probe.zMm<=s.endMm){
    c.strokeStyle="#b85328";c.lineWidth=1;c.beginPath();c.moveTo(x(probe.zMm),top-4);c.lineTo(x(probe.zMm),bottom);c.stroke();
    c.fillStyle="#ad4718";c.beginPath();c.arc(x(probe.zMm),y(probe.intensity),4,0,2*Math.PI);c.fill();
  }
  plot={left,right};
}
function ringControls() {
  const group=byId("rings"), mask=result.settings.mask;
  if(group.children.length!==mask.length){
    group.replaceChildren();
    for(let i=0;i<mask.length;i++){
      const btn=document.createElement("button"); btn.type="button"; btn.textContent=i+1;
      btn.setAttribute("aria-label","Zone "+(i+1)); btn.dataset.index=i; group.append(btn);
    }
  }
  Array.from(group.children).forEach((b,i)=>b.setAttribute("aria-pressed",String(mask[i]==="1")));
}
function render(){
  const s=result.settings, p=result.probe, max=result.brightest;
  byId("irr").textContent=fmt(p.intensity);
  byId("align").textContent=fmt(result.reference.zMm);
  const winner = max[0];
  byId("peak").textContent=result.flat ? "Flat grid" : max.length>1 ? max.length+" tied" : zLabel(winner.zMm);
  if(!result.flat && max.length===1) byId("peak").append(Object.assign(document.createElement("small"),{textContent:" mm"}));
  byId("openCount").textContent=Array.from(s.mask).filter(b=>b==="1").length+" / "+s.mask.length+" OPEN";
  byId("diameter").textContent="Ø "+fmt(2*result.radiusMm)+" mm";
  byId("gridCount").textContent=s.points+" SAMPLES";
  byId("comparison").hidden=!byId("sphere").checked;
  const spherical=result.spherical.probe.intensity;
  byId("rsValue").textContent="Probe I/I₀ = "+fmt(spherical)+" · RS1 − Fresnel = "+fmt(spherical-p.intensity);
  ringControls();drawMask();drawCurve();
  byId("components").replaceChildren(...p.rings.map(r=>{
    const tr=document.createElement("tr");
    [r.zone,fmt(r.outerRadiusMm),r.open?"Open":"Closed",fmt(r.real),fmt(r.imag)].forEach(v=>{
      tr.append(Object.assign(document.createElement("td"),{textContent:v}));
    });return tr;
  }));
  const advice=[];
  if(result.maxStepPhaseRad>Math.PI/2) advice.push("Coarse axial grid: reduce the step to resolve rapid phase change.");
  if(result.edgePhaseErrorRad>Math.PI/8) advice.push("Paraxial edge-phase error exceeds π/8. Interpret this model with care.");
  if(result.referenceEdgePhaseErrorRad>Math.PI/8) advice.push("At the alignment plane, the edge-phase error exceeds π/8.");
  if(p.zMm<s.startMm||p.zMm>s.endMm) advice.push("Probe is outside the plotted scan.");
  if(result.reference.zMm<s.startMm||result.reference.zMm>s.endMm) advice.push("First-order alignment is outside the plotted scan.");
  if(!result.flat && max.some(v=>v.zMm===s.startMm||v.zMm===s.endMm)) advice.push("A brightest sample is at the scan boundary.");
  byId("warning").textContent=advice.join(" ");
  const positions=result.peaks.map(a=>zLabel(a.zMm)).join(", ");
  byId("peakInfo").textContent=result.flat ? "All samples tie within numerical tolerance. No unique sampled peak." :
    "Largest sampled I/I₀ = "+fmt(result.max)+". Interior local maximum positions (mm): "+(positions||"none")+".";
  byId("diag").textContent="Maximum change in edge phase per scan step: "+fmt(result.maxStepPhaseRad)+
    " rad. Maximum geometric edge-phase error across scan and probe: "+fmt(result.edgePhaseErrorRad)+" rad. At the alignment plane: "+fmt(result.referenceEdgePhaseErrorRad)+" rad.";
}
function apply(){
  try{
    const s=Object.fromEntries(numeric.map(k=>[k,byId(k).valueAsNumber]));
    s.mask=byId("mask").value;
    const next=run(s);
    if(result) byId("previous").textContent="Previous "+fmt(result.probe.intensity);
    result=next;byId("error").textContent="";render();return true;
  }catch(e){byId("error").textContent=e.message+" Readouts show the previous valid measurement.";return false;}
}
byId("sphere").addEventListener("change",render);
byId("fieldDemo").addEventListener("click", async ()=>{
  try{
    const response=await fetch("./examples/spherical32.json");
    if(!response.ok) throw new Error("The comparison settings could not be loaded.");
    const s=await response.json();
    for(const key of [...numeric,"mask"]) byId(key).value=s[key];
    byId("sphere").checked=true; apply();
  }catch(error){byId("error").textContent=error.message;}
});
byId("fitScale").addEventListener("change",drawCurve);
byId("measurement").addEventListener("submit",e=>{e.preventDefault();apply();});
byId("measurement").addEventListener("invalid",e=>{
  if(e.target.closest("details"))byId("setup").open=true;
  byId("error").textContent="Correct the marked input. Readouts show the previous valid measurement.";
},true);
byId("rings").addEventListener("click",e=>{
  const btn=e.target.closest("button");if(!btn)return;
  const i=Number(btn.dataset.index), m=result.settings.mask;
  byId("mask").value=m.slice(0,i)+(m[i]==="1"?"0":"1")+m.slice(i+1);apply();
});
document.querySelectorAll("[data-preset]").forEach(btn=>btn.addEventListener("click",()=>{
  const mode=btn.dataset.preset;
  byId("mask").value=Array.from(result.settings.mask,(_,i)=>
    mode==="open" || mode==="odd" && i%2===0 || mode==="even" && i%2===1 ? "1" : "0").join("");
  apply();
}));
byId("curve").addEventListener("click",e=>{
  const fraction=Math.max(0,Math.min(1,(e.offsetX-plot.left)/(plot.right-plot.left)));
  byId("probeMm").value=result.samples[Math.round(fraction*(result.samples.length-1))].zMm;apply();
});
byId("export").addEventListener("click",()=>{
  const text=["z_mm,field_real,field_imag,intensity_over_incident,rs1_real,rs1_imag,rs1_intensity_over_incident",...result.samples.map((p,i)=>{
    const rs=result.spherical.samples[i];
    return [p.zMm,p.real,p.imag,p.intensity,rs.real,rs.imag,rs.intensity].join(",");
  })].join("\n")+"\n";
  const url=URL.createObjectURL(new Blob([text],{type:"text/csv"}));
  const a=Object.assign(document.createElement("a"),{href:url,download:"zone-plate-scan.csv"});
  a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
apply();
new ResizeObserver(()=>{drawMask();drawCurve();}).observe(document.querySelector(".bench"));
