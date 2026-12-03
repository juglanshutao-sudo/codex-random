"use strict";
const $ = id => document.getElementById(id);
const fmt = (n,d=3) => n===null ? "—" : Number(n.toFixed(d)).toString();
const names={C:"圆",R:"矩形",O:"腰圆"};
const flashId = n => "F"+String(n).padStart(3,"0");
const esc = s => String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const xy = f => fmt(f.x,6)+", "+fmt(f.y,6);
let layer, report, filename, seq=0, options={...PasteWindow.DEFAULTS}, activeT=0.1, selected=1;
const scenario = () => report.scenarios.find(s=>s.t===activeT);
const displayed = () => scenario().rows.filter(r=>!$("only").checked || r.reasons.length);
function chooseFirst() {
  const first = displayed()[0] || scenario().rows[0];
  selected=first.n;
}
function loadLayer(text,name) {
  filename=name; $("filename").textContent=name; $("alert").hidden=true;
  try {
    layer=PasteWindow.parseGerber(text); report=PasteWindow.inspect(layer,options);
    activeT=report.scenarios.some(s=>s.t===activeT)?activeT:report.scenarios[0].t;
    chooseFirst(); $("results").hidden=false; $("settings").disabled=false; render();
  } catch(e) { invalidFile(e); }
}
function invalidFile(e) {
  layer=null; report=null; $("results").hidden=true; $("settings").disabled=true;
  $("meta").textContent="未出具检查结果"; $("alert").hidden=false;
  $("alert").textContent="检查已停止。"+e.message;
}
function draw() {
  if(!report) return;
  const svg=$("plot"), W=Math.max(250,svg.clientWidth), H=Math.min(380,Math.max(180,W*.48));
  svg.setAttribute("viewBox","0 0 "+W+" "+H);
  const f=report.flashes, left=W<500?37:48, right=18, top=19, bottom=32;
  const xmin=Math.min(...f.map(p=>p.x-p.w/2)), xmax=Math.max(...f.map(p=>p.x+p.w/2));
  const ymin=Math.min(...f.map(p=>p.y-p.h/2)), ymax=Math.max(...f.map(p=>p.y+p.h/2));
  const k=.89*Math.min((W-left-right)/(xmax-xmin),(H-top-bottom)/(ymax-ymin));
  const mx=left+(W-left-right)/2, my=top+(H-top-bottom)/2;
  const X=x=>mx+(x-(xmin+xmax)/2)*k, Y=y=>my-(y-(ymin+ymax)/2)*k;
  const niceStep=Math.max(50,W/9)/k, power=10**Math.floor(Math.log10(niceStep));
  const step=([1,2,5,10].find(n=>n*power>=niceStep)||10)*power;
  const loX=(xmin+xmax)/2+(left-mx)/k, hiX=(xmin+xmax)/2+(W-right-mx)/k;
  const loY=(ymin+ymax)/2-(H-bottom-my)/k, hiY=(ymin+ymax)/2-(top-my)/k;
  const out=[];
  function line(x1,y1,x2,y2,stroke,dash="") {
    out.push('<line x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'" stroke="'+stroke+'" stroke-width="1" stroke-dasharray="'+dash+'"/>');
  }
  function text(x,y,s,anchor="middle") {out.push('<text x="'+x+'" y="'+y+'" text-anchor="'+anchor+'" font-size="11">'+s+'</text>');}
  for(let i=Math.ceil(loX/step);i<=Math.floor(hiX/step);i++) {
    const x=X(i*step); line(x,top,x,H-bottom,"#356257"); text(x,H-bottom+15,fmt(i*step,6));
  }
  for(let i=Math.ceil(loY/step);i<=Math.floor(hiY/step);i++) {
    const y=Y(i*step); line(left,y,W-right,y,"#356257"); text(left-5,y+3,fmt(i*step,6),"end");
  }
  line(left,top,left,H-bottom,"#68887b"); line(left,H-bottom,W-right,H-bottom,"#68887b");
  const current=f[selected-1], cx=X(current.x),cy=Y(current.y);
  line(left,cy,W-right,cy,"#b5ccbc","3 5");line(cx,top,cx,H-bottom,"#b5ccbc","3 5");
  const rows=scenario().rows;
  for(const p of f) {
    out.push('<rect class="flash" data-n="'+p.n+'" x="'+X(p.x-p.w/2)+'" y="'+Y(p.y+p.h/2)+'" width="'+p.w*k+'" height="'+p.h*k+'" rx="'+p.r*k+'" fill="'+(rows[p.n-1].reasons.length?"#ff9c6b":"#96d6b8")+'"><title>'+flashId(p.n)+' · '+xy(p)+' mm</title></rect>');
  }
  out.push('<rect x="'+(cx-current.w*k/2-3)+'" y="'+(cy-current.h*k/2-3)+'" width="'+(current.w*k+6)+'" height="'+(current.h*k+6)+'" fill="none" stroke="#fff" stroke-width="2" pointer-events="none"/>');
  svg.innerHTML=out.join("");
}
const boundLabel = n => Number(n.toPrecision(7)).toString();
const criterionNames = {area:"面积比", aspect:"宽厚比"};
let inverseReport;
function renderInverse() {
  const limit = report.releaseLimit;
  if (inverseReport !== report) {
    inverseReport = report;
    const choices = limit.state === "indeterminate"
      ? limit.contactIds.map(n => ({n, line:report.flashes[n-1].line, criteria:[]}))
      : limit.limiting;
    $("bound").textContent = limit.state === "bounded" ? "释放厚度上限 ≈ " + boundLabel(limit.maxMm) + " mm"
      : limit.state === "indeterminate" ? "接触开口需核实，全层上限待定" : limit.state === "beyond_numeric_range" ? "上限超过数值表示范围" : "当前释放门槛无有限上限";
    $("limit-label").textContent = (limit.state === "indeterminate" ? "接触开口" : "限制开口") + "（" + choices.length + "）";
    $("limits").innerHTML = choices.map(item => {
      const criteria = item.criteria.map(key => criterionNames[key]).join("、");
      return '<option value="'+item.n+'">'+flashId(item.n)+" · 源行 "+item.line+(criteria?" · "+criteria:"")+'</option>';
    }).join("") || "<option>无</option>";
    $("limits").disabled = $("locate").disabled = !choices.length;
    const thin = report.pairs.filter(p => p.kind === "thin").length;
    $("fixed").textContent = "固定间隙 · "+thin+" 对薄桥，"+(report.pairs.length-thin)+" 对接触。桥宽不随厚度改变。";
    $("web-details").hidden = !report.pairs.length;
    $("web-details").open = false;
    $("fixed-pairs").textContent = "";
  }
  const candidate = limit.thickestCandidateMm;
  $("candidate").textContent = candidate !== null ? "满足释放门槛的最厚候选为 "+candidate+" mm。"
    : limit.state === "indeterminate" ? "请在 CAM 核对合并轮廓，再确定候选厚度。" : "所列候选均超过释放上限。";
  $("use-candidate").hidden = candidate === null;
  $("use-candidate").disabled = activeT === candidate;
}
$("web-details").ontoggle = () => {
  if (!$("web-details").open || !report || $("fixed-pairs").childElementCount) return;
  $("fixed-pairs").innerHTML = report.pairs.map(p => {
    const a = report.flashes[p.a-1], b = report.flashes[p.b-1];
    return "<li>"+flashId(a.n)+"（行 "+a.line+"）↔ "+flashId(b.n)+"（行 "+b.line+"） · "+fmt(p.gap,6)+" mm</li>";
  }).join("");
};
$("locate").onclick = () => {
  select(Number($("limits").value));
  $("selected").focus();
  $("selected").scrollIntoView({block:"center"});
};
$("use-candidate").onclick = () => {
  activeT = report.releaseLimit.thickestCandidateMm;
  chooseFirst(); render();
  $("scenarios").querySelector("[aria-pressed=true]").focus();
};
function render() {
  const s=scenario(), f=report.flashes[selected-1], row=s.rows[selected-1];
  renderInverse();
  $("meta").textContent=report.layer+" · 输入 "+report.unit;
  $("units").textContent="X / Y · mm";
  $("scenarios").innerHTML=report.scenarios.map(sc=>'<button aria-pressed="'+(sc.t===activeT)+'" data-t="'+sc.t+'" title="待复核 '+sc.count+' 个">'+sc.t.toLocaleString("en-US",{minimumFractionDigits:2,maximumFractionDigits:6})+' mm</button>').join("");
  $("count").textContent=s.count; $("total").textContent="/ "+s.rows.length;
  $("selected").textContent=flashId(f.n)+(f.component?" · "+f.component:"");
  const pairs=report.pairs.filter(p=>p.a===f.n || p.b===f.n).sort((a,b)=>a.gap-b.gap);
  const fields=[["生产坐标 (mm)",xy(f)],["孔径", "D"+f.id+" · "+names[f.shape]+" "+fmt(f.w,6)+" × "+fmt(f.h,6)+" mm"],["面积比 / 宽厚比",fmt(row.ar,5)+" / "+fmt(row.wr,5)],["Gerber 源行",f.line]];
  const localBound = report.releaseLimit.byFlash[selected-1];
  if (localBound.maxMm !== null) fields.push(["单孔释放上限", "≈ "+boundLabel(localBound.maxMm)+" mm"]);
  if (pairs.length) fields.push(["邻近开口",pairs.map(p=>flashId(p.a===f.n?p.b:p.a)+" / "+fmt(p.gap,6)+" mm").join("；")]);
  $("detail").innerHTML='<dl>'+fields.map(([k,v])=>"<dt>"+esc(k)+"</dt><dd>"+esc(v)+"</dd>").join("")+'</dl><span class="status '+(row.reasons.length?"":"pass")+'">'+(row.reasons.join("、")||"符合门槛")+'</span>';
  $("description").textContent="面积比 ≥ "+options.area+"　宽厚比 ≥ "+options.aspect+"　桥宽 ≥ "+options.web+" mm";
  const rows=displayed();
  $("prev").disabled = rows.length < 2;
  $("next").disabled = rows.length < 2;
  $("rows").innerHTML=rows.map(r=>{
    const p=report.flashes[r.n-1];
    return '<tr data-active="'+(p.n===selected)+'"><td><button data-n="'+p.n+'">'+flashId(p.n)+'</button> '+esc(p.component)+'</td><td>'+xy(p)+'</td><td>D'+p.id+' · '+names[p.shape]+'</td><td>'+fmt(r.ar,5)+'</td><td>'+fmt(r.wr,5)+'</td><td>'+(r.reasons.join("、")||"符合门槛")+'</td><td>'+p.line+'</td></tr>';
  }).join("")||'<tr><td colspan="7" class="empty">此厚度下没有待复核开口。取消筛选可查看全部坐标。</td></tr>';
  const activeRow = $("rows").querySelector('[data-active="true"]');
  if (activeRow) {
    const viewport = $("rows").closest(".scroll");
    const box = viewport.getBoundingClientRect();
    const rowBox = activeRow.getBoundingClientRect();
    const visibleTop = box.top + viewport.querySelector("thead").getBoundingClientRect().height;
    if (rowBox.top < visibleTop) viewport.scrollTop += rowBox.top - visibleTop;
    else if (rowBox.bottom > box.bottom) viewport.scrollTop += rowBox.bottom - box.bottom;
  }
  draw();
}
function select(n) {
  if (!report || n < 1 || n > report.flashes.length) return;
  if ($("only").checked && !scenario().rows[n-1].reasons.length) {
    $("only").checked = false;
  }
  selected = n;
  render();
}
function move(delta){
  const list=displayed();
  if (!list.length) return;
  const i=list.findIndex(r=>r.n===selected);
  select(list[(i+delta+list.length)%list.length].n);
}
$("prev").onclick=()=>move(-1); $("next").onclick=()=>move(1);
$("scenarios").onclick=e=>{if(e.target.dataset.t){activeT=+e.target.dataset.t;chooseFirst();render();$("scenarios").querySelector('[aria-pressed=true]').focus();}};
$("only").onchange=()=>{chooseFirst();render();};
$("plot").onclick=e=>{if(e.target.dataset.n)select(+e.target.dataset.n);};
$("rows").onclick=e=>{if(e.target.dataset.n){select(+e.target.dataset.n);$("rows").querySelector('[data-n="'+selected+'"]').focus({preventScroll:true});}};
$("open").onclick=()=>$("file").click();
$("file").onchange=async()=>{
  const file=$("file").files[0]; if(!file) return;
  const token=++seq; $("file").value="";
  try {
    if(file.size>4*1024*1024) throw new Error("文件超出 4 MiB 上限");
    const data=await file.text();
    if(token===seq) loadLayer(data,file.name);
  } catch(e) {if(token===seq){$("filename").textContent=file.name;invalidFile(e);}}
};
$("demo").onclick=()=>{seq++;loadLayer(COUPON_GERBER,"coupon-F_Paste.gbr");};
$("settings").onclick=()=>{
  const form=$("form").elements;
  for(const [key,val] of Object.entries(options)) form[key].value=val;
  $("paramerror").textContent="";$("options").showModal();
};
$("cancel").onclick=()=>$("options").close();
$("form").onsubmit=e=>{
  e.preventDefault();
  const form=$("form").elements;
  const newOptions={thicknesses:form.thicknesses.value.split(/[,，]/).map(s=>Number(s.trim())),area:Number(form.area.value),aspect:Number(form.aspect.value),web:Number(form.web.value)};
  try {
    report=PasteWindow.inspect(layer,newOptions);options=newOptions;
    if(!report.scenarios.some(s=>s.t===activeT)) activeT=report.scenarios[0].t;
    chooseFirst();$("options").close(); render();
  } catch(error) { $("paramerror").textContent=error.message; }
};
$("download").onclick=()=>{
  const rows=[["flash","component","source_line","x_mm","y_mm","aperture","shape","width_mm","height_mm","thickness_mm","area_ratio","aspect_ratio","area_min","aspect_min","web_min_mm","reason","web_neighbors_id:gap_mm","area_max_mm","aspect_max_mm","release_max_mm","layer_limit_state","layer_max_mm"]];
  const s=scenario();
  const pairList=report.flashes.map(()=>[]);
  for(const p of report.pairs){pairList[p.a-1].push(flashId(p.b)+":"+p.gap);pairList[p.b-1].push(flashId(p.a)+":"+p.gap);}
  for(const r of s.rows) {
    const p=report.flashes[r.n-1];
    const component=/^[=+\-@\t\r]/.test(p.component)?"'"+p.component:p.component;
    rows.push([flashId(p.n),component,p.line,p.x,p.y,"D"+p.id,p.shape,p.w,p.h,s.t,r.ar,r.wr,options.area,options.aspect,options.web,r.reasons.join("|"),pairList[p.n-1].join("|"),report.releaseLimit.byFlash[p.n-1].areaMaxMm,report.releaseLimit.byFlash[p.n-1].aspectMaxMm,report.releaseLimit.byFlash[p.n-1].maxMm,report.releaseLimit.state,report.releaseLimit.maxMm]);
  }
  const csv=rows.map(row=>row.map(v=>'"'+String(v??"").replace(/"/g,'""')+'"').join(",")).join("\r\n");
  const url=URL.createObjectURL(new Blob(["\uFEFF"+csv+"\r\n"],{type:"text/csv;charset=utf-8"}));
  const a=document.createElement("a");a.href=url;a.download=filename+"-"+activeT+"mm.csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
new ResizeObserver(draw).observe($("plot"));
loadLayer(COUPON_GERBER,"coupon-F_Paste.gbr");
