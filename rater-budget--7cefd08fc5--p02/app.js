"use strict";
const el = id => document.getElementById(id);
const presets = {
  published:"9,2,5,8\n6,1,3,2\n8,4,6,8\n7,1,2,6\n10,5,6,9\n6,2,4,7",
  additive:"0,2\n2,4\n4,6",
  checker:"0,2\n2,0"
};
let lastResult, lastMatrix, lastSensitivity, lastTargetInput;
const pretty = x => x === null ? "Undefined" : (x !== 0 && Math.abs(x)<.0001 ? x.toExponential(3) : x.toLocaleString("en-US",{maximumFractionDigits:4}));
function chart(result) {
  const w = window.innerWidth <= 700 ? 360 : 650;
  const h = w===360 ? 205 : 225;
  const left=40, right=w-15, bottom=h-40, top=14;
  const X=k => result.maxPanel===1 ? (left+right)/2 : left+(k-1)*(right-left)/(result.maxPanel-1);
  const Y=v => bottom-v*(bottom-top);
  const parts=[];
  const line=(x1,y1,x2,y2,style) => parts.push('<line x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'" '+style+'/>');
  const label=(x,y,t,anchor="middle") => parts.push('<text x="'+x+'" y="'+y+'" text-anchor="'+anchor+'">'+t+'</text>');
  for (const v of [0,.25,.5,.75,1]) {
    line(left,Y(v),right,Y(v),'stroke="#bbc8b8"');
    label(left-7,Y(v)+4,v.toFixed(2),"end");
  }
  const ticks = new Set([1,result.maxPanel]);
  const step = Math.max(1,Math.ceil(result.maxPanel/(w===360?5:8)));
  for(let k=step;k<=result.maxPanel;k+=step) if(result.maxPanel-k>=step/2 && k-1>=step/2) ticks.add(k);
  for (const k of ticks) label(X(k),bottom+17,k);
  label((left+right)/2,h-3,"Number of raters");
  line(left,Y(result.target),right,Y(result.target),'stroke="#515b55" stroke-dasharray="2 4"');
  for(const [key,color,dash] of [["relative","#076650",""],["absolute","#aa4924","7 4"]]) {
    const rows=result.curve.filter(row=>row[key]!==null);
    const points=rows.map(row=>X(row.k)+","+Y(row[key])).join(" ");
    parts.push('<polyline points="'+points+'" fill="none" stroke="'+color+'" stroke-width="3" stroke-dasharray="'+dash+'"/>');
    if(rows.length===1) parts.push('<circle cx="'+X(rows[0].k)+'" cy="'+Y(rows[0][key])+'" r="4" fill="'+color+'"/>');
  }
  if(!result.curve.some(row => row.relative!==null || row.absolute!==null)) label((left+right)/2,(top+bottom)/2,"Both coefficients are undefined");
  el("chart").innerHTML='<svg viewBox="0 0 '+w+' '+h+'" role="img" aria-label="Reliability curves for the stated panel range. Dotted line marks the target. Values are listed in Panel estimates." fill="#435449" font-family="Arial, sans-serif" font-size="12">'+parts.join("")+'</svg>';
}
function render(result) {
  el("meta").textContent="Target "+result.targetDecimal+" · up to "+result.maxPanel+" raters";
  for(const [key,id] of [["relative","rel"],["absolute","abs"]]) {
    const cross=result.crossings[key];
    el(id).textContent=cross.status==="reached"?cross.k:"—";
    const descriptions={reached:"Minimum panel within budget",undefined:"Undefined · zero total variance",
      unreachable:"Unreachable · zero subject variance","above budget":"Target exceeds panel budget"};
    el(id+"Detail").textContent=descriptions[cross.status];
  }
  const row=values=>"<tr>"+values.map(v=>"<td>"+v+"</td>").join("")+"</tr>";
  el("terms").innerHTML=Object.keys(result.raw).map(key=>{
    const a=result.anova[key];return row([key,a.df,pretty(a.ss),pretty(a.ms),pretty(result.raw[key]),pretty(result.bounded[key])]);
  }).join("");
  el("panels").innerHTML=result.curve.map(x=>row([x.k,pretty(x.relative),pretty(x.absolute),pretty(x.relError),pretty(x.absError)])).join("");
  chart(result);
}
function showSensitivity() {
  if (!el("sensitivity").open || !lastResult) return;
  try {
    lastSensitivity=RaterBudget.sensitivity(lastMatrix,lastResult.maxPanel,lastTargetInput);
    const all=lastSensitivity.rows;
    const visible=all.length<=15 ? all : [...all.slice(0,13),...all.slice(-2)];
    const statuses={undefined:"Undefined",unreachable:"Unreachable","above budget":"Above budget","too few levels":"Too few levels","outside numeric range":"Outside numeric range"};
    const text=c=>c.k===null?statuses[c.status]:c.k;
    el("sensitivityRows").innerHTML=visible.map(r=>"<tr><td>"+r.scenario+(r.reason?"<small>"+r.reason+"</small>":"")+"</td><td>"+text(r.relative)+"</td><td>"+text(r.absolute)+"</td></tr>").join("");
    el("sensInfo").textContent="Target "+lastResult.targetDecimal+" · limit "+lastResult.maxPanel+" · showing "+visible.length+" of "+all.length+" scenarios.";
    el("download").disabled=false;
  } catch(error) {
    lastSensitivity=null;
    el("sensitivityRows").replaceChildren();
    el("sensInfo").textContent=error.message;
    el("download").disabled=true;
  }
}
el("sensitivity").addEventListener("toggle",showSensitivity);
el("download").addEventListener("click",()=>{
  if(!lastSensitivity)return;
  const url=URL.createObjectURL(new Blob([RaterBudget.sensitivityCSV(lastSensitivity)],{type:"text/csv;charset=utf-8"}));
  const a=document.createElement("a");a.href=url;a.download="rater-budget-sensitivity.csv";a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
});
function run() {
  try {
    lastSensitivity=null;
    lastMatrix=RaterBudget.parseMatrix(el("scores").value);
    lastResult=RaterBudget.study(lastMatrix,Number(el("limit").value),el("target").value);
    lastTargetInput=el("target").value;
    el("results").hidden=false;
    render(lastResult);
    showSensitivity();
    el("state").textContent="Calculated · "+lastResult.subjects+" subjects × "+lastResult.raters+" raters."
      +(lastResult.clipped.length ? " Negative estimates clipped: "+lastResult.clipped.join(", ")+".":"");
    el("state").dataset.error=false;
  } catch(error) {
    lastResult=null;
    el("results").hidden=true;
    el("state").textContent=error.message;
    el("state").dataset.error=true;
  }
}
el("form").addEventListener("submit",event=>{event.preventDefault();run();});
el("form").addEventListener("input",()=>{el("state").dataset.error=false;el("state").textContent="Edited · run study to update results.";});
el("preset").addEventListener("change",()=>{el("scores").value=presets[el("preset").value];run();});
window.addEventListener("resize",()=>{if(lastResult)chart(lastResult);});
el("scores").value=presets.published;
run();
