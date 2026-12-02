"use strict";
const $ = id => document.getElementById(id);
const {analyze,validate,escaped,presets,paper,instruction,schedule}=ThreadChart;
const key="running-thread.document.v1";
let doc={...presets[0]}, axis="rows", view="cloth", route="forward", region=0, pass=0, completed=new Set(), model, edited=null, coordinates;
const setNotice=s=>$("notice").textContent=s;
function bundle(){return {format:"running-thread/1",pattern:doc,route,completed:[...completed]};}
function unpack(data) {
  if (!data || data.format!=="running-thread/1") throw Error("需要 running-thread/1 格式的稿件。");
  const pattern=validate(data.pattern);
  const done=data.completed===undefined ? [] : data.completed;
  if (!Array.isArray(done) || done.some(n=>!Number.isInteger(n)||n<0||n>=pattern.rows.length+pattern.cols.length))
    throw Error("稿件中的施工进度超出范围。");
  const route=data.route===undefined ? "forward" : data.route;
  if (!["forward","alternate"].includes(route)) throw Error("稿件的施工路线无效。");
  return {pattern,done,route};
}
try {
  const raw=localStorage.getItem(key);
  if(raw){const state=unpack(JSON.parse(raw));doc=state.pattern;route=state.route;completed=new Set(state.done);}
} catch {setNotice("本地稿件无法读取。已打开阶菱小样，可重新导入备份。");}
function persist(){
  try{localStorage.setItem(key,JSON.stringify(bundle()));}
  catch{setNotice("浏览器未能保存当前修改，请使用“保存稿件”下载备份。");}
}
function apply(pattern,done=[],nextRoute=route,changed=null) {
  doc=validate(pattern);edited=changed;route=nextRoute;completed=new Set(done);region=0;pass=0;
  persist();render();
}
function download(contents,type,extension){
  const url=URL.createObjectURL(new Blob([contents],{type})), a=document.createElement("a");
  a.href=url;a.download=doc.name+"."+extension;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
}
function pitchSize(n){return Number((doc.pitch*n).toFixed(1));}
function draw() {
  const {w,h,labels,stitches}=model;
  const step=Math.min(565/w,338/h,66), x0=(700-w*step)/2,y0=(435-h*step)/2;
  coordinates={step,x0,y0};
  const x=v=>+(x0+v*step).toFixed(3),y=v=>+(y0+v*step).toFixed(3);
  const selected=model.passes[pass], pieces=[];
  const colors=["#8b6e56","#55717b","#a77a56","#79816a","#626e91"];
  if(view==="regions"){
    for(let i=0;i<labels.length;i++){
      const id=labels[i];
      if(!id) continue;
      pieces.push(`<rect data-region="${id}" x="${x(i%w)}" y="${y(Math.floor(i/w))}" width="${step+.05}" height="${step+.05}" fill="${region===id?"#ce814f":colors[(id-1)%colors.length]}" opacity="${region && region!==id?.3:.96}"/>`);
    }
  }
  if(view==="cloth" && edited) {
    const horizontal=edited.axis==="rows", n=edited.line;
    const mark=horizontal ? `M${x(0)} ${y(n)}H${x(w)}` : `M${x(n)} ${y(0)}V${y(h)}`;
    pieces.push(`<path d="${mark}" fill="none" stroke="#f0ad72" stroke-width="${Math.min(11,step*.55)}" opacity=".32"/>`);
  }
  const ticks=[];
  for(let i=0;i<=w;i++) {
    ticks.push(`<path d="M${x(i)} ${y0-11}v${i%4===0?-5:-2}" />`);
    if(i%4===0 || i===w && w%4>=2) pieces.push(`<text class="ruler" x="${x(i)}" y="${y0-20}" text-anchor="middle">${i}</text>`);
  }
  for(let i=0;i<=h;i++) {
    ticks.push(`<path d="M${x0-10} ${y(i)}h${i%4===0?-5:-2}" />`);
    if(i%4===0 || i===h && h%4>=2)pieces.push(`<text class="ruler" x="${x0-20}" y="${y(i)+4}" text-anchor="end">${i}</text>`);
  }
  pieces.push(`<g stroke="#97aaa9" stroke-width="1">${ticks.join("")}</g>`);
  const dots=[];
  for(let j=0;j<=h;j++) for(let i=0;i<=w;i++) dots.push(`M${x(i)} ${y(j)}h.1`);
  pieces.push(`<path d="${dots.join(" ")}" stroke="#96a6a0" stroke-width="1.7" stroke-linecap="round"/>`);
  for (const [a,b,c,d] of stitches) {
    const active=(selected.axis==="H" && b===d && b===selected.line)||(selected.axis==="V" && a===c && a===selected.line);
    const justEdited=view==="cloth" && edited && (edited.axis==="rows" ? b===d && b===edited.line : a===c && a===edited.line);
    const color=view==="guide" ? (active?"#ffb87e":"#6f858d") : (justEdited?"#ffc998":"#f3e7ce");
    const inset=.085, dx=(c-a)*inset,dy=(d-b)*inset;
    pieces.push(`<path d="M${x(a+dx)} ${y(b+dy)}L${x(c-dx)} ${y(d-dy)}" stroke="${color}" stroke-width="${Math.max(2,Math.min(4.1,step*.15))}" stroke-linecap="round"/>`);
  }
  if(view==="regions" && region) {
    const cells=labels.map((id,i)=>id===region?i:-1).filter(i=>i!==-1);
    const outline=[];
    for (const n of cells) {
      const cx=n%w, cy=Math.floor(n/w);
      if(cx===0 || labels[n-1]!==region) outline.push(`M${x(cx)} ${y(cy)}V${y(cy+1)}`);
      if(cx===w-1 || labels[n+1]!==region) outline.push(`M${x(cx+1)} ${y(cy)}V${y(cy+1)}`);
      if(cy===0 || labels[n-w]!==region) outline.push(`M${x(cx)} ${y(cy)}H${x(cx+1)}`);
      if(cy===h-1 || labels[n+w]!==region) outline.push(`M${x(cx)} ${y(cy+1)}H${x(cx+1)}`);
    }
    pieces.push(`<path id="region-outline" d="${outline.join(" ")}" fill="none" stroke="#ffd38d" stroke-width="2.4"/>`);
    const mx=cells.reduce((sum,n)=>sum+n%w,0)/cells.length;
    const my=cells.reduce((sum,n)=>sum+Math.floor(n/w),0)/cells.length;
    const distance=n=>(n%w-mx)**2+(Math.floor(n/w)-my)**2;
    const center=cells.reduce((best,n)=>distance(n)<distance(best)?n:best);
    const radius=Math.min(12,.47*step), cx=x(center%w+.5), cy=y(Math.floor(center/w)+.5);
    pieces.push(`<circle id="region-id" cx="${cx}" cy="${cy}" r="${radius}" fill="#1d3038" stroke="#ffdf9a" stroke-width="1.2"/><text x="${cx}" y="${cy}" fill="white" text-anchor="middle" dominant-baseline="central" font-size="${Math.max(5,radius*1.12)}">${region}</text>`);
  }
  if (view==="guide") {
    const {pairs,reverse}=instruction(selected,route);
    if(pairs.length) {
      const start=pairs[0][0], horizontal=selected.axis==="H";
      const sx=x(horizontal?start:selected.line), sy=y(horizontal?selected.line:start);
      const angle=horizontal?(reverse?180:0):(reverse?270:90);
      pieces.push(`<g transform="translate(${sx} ${sy}) rotate(${angle})"><path d="M-7 0l-8 -5v10z" fill="#ffb87e"/></g>`);
    }
  }
  $("drawing").innerHTML=`<title>${escaped(doc.name)}，${w} × ${h} 格</title><g fill="#b6c4bf" font-family="monospace" font-size="12">${pieces.join("")}</g>`;
}
function updateView(){
  document.querySelectorAll("[data-view]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.view===view));
  const info=$("view-info");
  if(view==="cloth" && edited) info.textContent=editLabel()+"。暖色标出刚修改的针道。";
  else if(view==="cloth") info.innerHTML='<span class="linekey"></span>正面针迹　·　每一段线占一格';
  else if(view==="regions"){
    info.innerHTML='<label>检查区域 <select id="region-select"><option value="0">全部封闭区</option>'+model.closed.map(r=>`<option value="${r.id}">#${r.id} · ${r.area} 格</option>`).join("")+'</select></label> <span id="areas"></span>';
    $("region-select").value=region;
    $("areas").textContent=region?"面积 "+Number((model.closed[region-1].area*doc.pitch**2).toFixed(2))+" mm²":"　点选色块可查面积；未着色格连通外部";
    $("region-select").onchange=e=>{region=Number(e.target.value);updateView();};
  } else {
    const a=model.passes[pass], walk=instruction(a,route);
    const name=k=>(k.axis==="H"?"横行 H":"纵列 V")+String(k.line).padStart(2,"0");
    info.innerHTML='<div class="guide"><label>路线 <select id="route"><option value="forward">各道同向</option><option value="alternate">逐道往返</option></select></label><label>施工道 <select id="pass-select">'+model.passes.map((k,i)=>`<option value="${i}">${completed.has(i)?"✓ ":""}${name(k)}</option>`).join("")+'</select></label><button id="mark"></button><span id="done"></span></div><p id="spans"></p>';
    $("route").value=route;
    $("route").onchange=e=>{route=e.target.value;persist();updateView();};
    $("pass-select").value=pass;
    $("pass-select").onchange=e=>{pass=Number(e.target.value);updateView();};
    $("mark").textContent=completed.has(pass)?"撤销完成":"标记完成";
    $("mark").onclick=()=>{if(completed.has(pass))completed.delete(pass);else completed.add(pass);persist();updateView();};
    $("done").textContent=`已完成 ${completed.size} / ${model.passes.length} 道`;
    $("spans").textContent=walk.direction+"，出针孔 → 入针孔："+(walk.pairs.map(([a,b])=>a+"→"+b).join("、")||"本道无正面针");
  }
  draw();
}
function editLabel() {
  const name=edited.axis==="rows"?"横行 H":"纵列 V";
  return "已修改"+name+String(edited.line).padStart(2,"0")+" · 相位 "+doc[edited.axis][edited.line];
}
$("drawing").onclick=e=>{
  if(view!=="regions") return;
  const svg=$("drawing"), point=svg.createSVGPoint();
  point.x=e.clientX;point.y=e.clientY;
  const pos=point.matrixTransform(svg.getScreenCTM().inverse());
  const {x0,y0,step}=coordinates, cx=Math.floor((pos.x-x0)/step), cy=Math.floor((pos.y-y0)/step);
  if(cx>=0 && cx<model.w && cy>=0 && cy<model.h){
    region=model.labels[cy*model.w+cx]; updateView();
  }
};
function render(){
  model=analyze(doc);
  $("name").textContent=doc.name;
  const pre=presets.findIndex(p=>["name","rows","cols","pitch"].every(k=>p[k]===doc[k]));
  $("preset").value=pre===-1?"":String(pre);
  $("dimensions").textContent=model.w+" × "+model.h+" 格";
  $("total").textContent=model.stitches.length;$("regions").textContent=model.closed.length;
  $("size").textContent=pitchSize(model.w)+" × "+pitchSize(model.h);
  document.querySelectorAll("[data-axis]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.axis===axis));
  const direction=axis==="rows"?"横行":"纵列";
  $("axis-caption").textContent=edited && edited.axis===axis ? editLabel() : direction+"起针 · "+doc[axis].length+" 道";
  $("bits").innerHTML=[...doc[axis]].map((v,i)=>`<button data-bit="${i}" class="${edited && edited.axis===axis && edited.line===i?"edited":""}" aria-label="${direction} ${i}，相位 ${v}" aria-pressed="${v==="1"}"><small>${String(i).padStart(2,"0")}</small>${v}</button>`).join("");
  for(const k of ["name","rows","cols","pitch"]) $("set-"+k).value=doc[k];
  $("form-error").textContent="";
  updateView();
}
$("bits").onclick=e=>{
  const btn=e.target.closest("[data-bit]");if(!btn)return;
  const i=Number(btn.dataset.bit), bits=[...doc[axis]];
  bits[i]=bits[i]==="0"?"1":"0";
  const affected=axis==="rows"?i:doc.rows.length+i;
  const saved=[...completed].filter(n=>n!==affected);
  apply({...doc,[axis]:bits.join("")},saved,route,{axis,line:i});
  $("bits").querySelector(`[data-bit="${i}"]`).focus({preventScroll:true});
};
document.querySelectorAll("[data-axis]").forEach(b=>b.onclick=()=>{axis=b.dataset.axis;edited=null;render();});
document.querySelectorAll("[data-view]").forEach(b=>b.onclick=()=>{view=b.dataset.view;updateView();});
$("preset").onchange=e=>{if(e.target.value!==""){apply(presets[Number(e.target.value)],[],"forward");setNotice("已打开小样。");}};
$("settings").onsubmit=e=>{
  e.preventDefault();
  try{
    const p=validate({name:$("set-name").value,rows:$("set-rows").value.trim(),cols:$("set-cols").value.trim(),pitch:$("set-pitch").valueAsNumber});
    const unchanged=["rows","cols","pitch"].every(k=>p[k]===doc[k]);
    apply(p,unchanged?[...completed]:[]);$("details").open=false;setNotice(unchanged?"设置已保存。":"设置已保存，施工进度已重置。");
  }catch(err){$("form-error").textContent=err.message;}
};
$("open").onclick=()=>$("file").click();
$("file").onchange=async e=>{
  const file=e.target.files[0]; if(!file)return;
  try{if(file.size>65536)throw Error("稿件超过 64 KiB。");const state=unpack(JSON.parse(await file.text()));apply(state.pattern,state.done,state.route);setNotice("稿件已打开。");}
  catch(err){setNotice("无法打开，当前稿件仍保留。"+(err instanceof SyntaxError?"JSON 格式无效。":err.message));}
  e.target.value="";
};
$("save").onclick=()=>download(JSON.stringify(bundle(),null,2)+"\n","application/json","json");
$("paper").onclick=()=>download(paper(model),"image/svg+xml","svg");
$("score").onclick=()=>download(schedule(model,route),"text/plain;charset=utf-8","txt");
render();
