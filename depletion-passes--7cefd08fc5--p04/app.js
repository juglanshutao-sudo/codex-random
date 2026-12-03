"use strict";
const el = id => document.getElementById(id);
const form = el("survey"), counts = el("counts"), cap = el("cap"), sample = el("sample");
const statusText = {
  interior: "Peak and support endpoints lie inside the scanned upper bound.",
  "support-at-cap": "The scanned support reaches the search cap.",
  "peak-at-cap": "The best scanned abundance hits the cap. The scan alone leaves the peak unresolved.",
  unidentified: "Zero catches fit every scanned abundance. At N = 0, any detection probability fits."
};
function formatPercent(p) {
  if (p === 0 || p === 1) return (100*p)+"%";
  const percent = 100*p;
  if (percent < 0.1) return Number(percent.toPrecision(3))+"%";
  if (percent > 99.9) return ">99.9%";
  return percent.toFixed(1)+"%";
}
function chart(result) {
  const svg = el("chart");
  const ns = "http://www.w3.org/2000/svg";
  svg.replaceChildren();
  function add(tag, attrs, content) {
    const item = document.createElementNS(ns, tag);
    for (const [key, value] of Object.entries(attrs)) item.setAttribute(key, value);
    if (content !== undefined) item.textContent = content;
    svg.appendChild(item);
  }
  add("title",{id:"chart-title"},"Relative likelihood versus initial abundance");
  add("desc",{id:"chart-desc"},statusText[result.status]);
  const left=42, right=581, top=20, bottom=155;
  const x = n => left + (right-left)*(n-result.total)/Math.max(1,result.cap-result.total);
  const y = v => bottom-(bottom-top)*v;
  function label(px,py,txt,anchor="start") {
    add("text",{x:px,y:py,fill:"#d2dfd0","text-anchor":anchor,"font-size":15,"font-family":"system-ui"},txt);
  }
  const boundary = Math.exp(-result.cutoff/2);
  for (const level of [0,0.5,1,boundary]) {
    add("line",{x1:left,x2:right,y1:y(level),y2:y(level),stroke:level===boundary?"#e9c27a":"#526d5d","stroke-dasharray":level===boundary?"6 4":"none"});
    if(level!==boundary) label(left-6,y(level)+5,String(level),"end");
  }
  const data=result.profile, indices=new Set([0,data.length-1]);
  for (let j=0;j<data.length;j+=Math.max(1,Math.ceil(data.length/600))) indices.add(j);
  if(result.best) indices.add(result.best.n-result.total);
  const coords=[...indices].sort((a,b)=>a-b).map(i=>[x(data[i].n),y(Math.exp(-data[i].deviance/2))]);
  add("polyline",{points:coords.map(p=>p.join(",")).join(" "),fill:"none",stroke:"#c4e980","stroke-width":3});
  if(result.best) add("circle",{cx:x(result.best.n),cy:top,r:4,fill:"#eaffae",stroke:"#183f32"});
  else if(data.length===1) add("circle",{cx:left,cy:top,r:4,fill:"#c4e980"});
  label(left,bottom+20,String(result.total));
  if(result.cap!==result.total) label(right,bottom+20,String(result.cap),"end");
  label((left+right)/2,bottom+42,"Initial abundance (individuals)","middle");
}
function run() {
  try {
    const tokens=counts.value.trim().split(/\s*,\s*/);
    if(tokens.some(token=>!/^\d+$/.test(token))) throw new Error("Use whole counts separated by commas.");
    const result=removal.fit(tokens.map(Number),cap.valueAsNumber);
    el("results").hidden=false;
    el("total").textContent=result.total+" caught · "+tokens.length+" passes";
    const clipped=result.status==="peak-at-cap";
    el("estimate").textContent=!result.best?"Unidentified":clipped?"Cap "+result.cap:result.best.n;
    el("prob").textContent=result.best?formatPercent(result.best.p)+(clipped?" at cap":""):"Unidentified";
    el("bounds").textContent=result.ranges.map(([a,b])=>a+(a===b?"":"–"+b)).join(", ")+(result.open?" (cap reached)":" individuals");
    el("meaning").textContent=statusText[result.status];
    el("meaning").classList.toggle("warn",result.open);
    el("message").textContent=clipped?"Peak at cap · see tail test":!result.best?"Abundance unidentified":result.open?"Fitted · support reaches cap":"Fitted · initial abundance "+result.best.n;
    el("fitted").textContent="Observed catches: "+tokens.join(", ")+". Scanned N = "+result.total+" through "+result.cap+".";
    const tail = result.tail;
    const tailText = {
      supported: "All sufficiently large abundances remain within likelihood support.",
      excluded: "All sufficiently large abundances fall outside likelihood support.",
      undetermined: "The tail bounds span the cutoff. Increase the cap to refine them.",
      unidentified: "Every abundance fits the zero catches equally well."
    };
    el("tail").textContent=tailText[tail.status];
    el("tail-numbers").textContent="Limiting log likelihood "+tail.logLimit.toFixed(5)+
      ". Limiting deviance relative to the global best lies between "+
      tail.devianceBounds.map(value=>value.toPrecision(5)).join(" and ")+".";
    chart(result);
  } catch(error) {
    el("message").textContent=error.message;
    el("results").hidden=true;
    el("fitted").textContent="";
    el("tail-numbers").textContent="";
  }
}
form.addEventListener("submit",event=>{event.preventDefault();run();});
form.addEventListener("input",event=>{
  if(event.target===counts) sample.value="";
  el("message").textContent="Inputs changed. Fit survey to update.";
  el("results").hidden=true;
  el("fitted").textContent="";
    el("tail-numbers").textContent="";
});
sample.addEventListener("change",()=>{
  if(!sample.value) return;
  counts.value=sample.value.split(",").join(", ");
  cap.value=sample.value==="77,50,37"?"800":"100";
  run();
});
run();
