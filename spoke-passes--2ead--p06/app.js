"use strict";
const $ = id => document.getElementById(id);
const clone = value => JSON.parse(JSON.stringify(value));
const sideName = s=>s==="R"?"右侧":"左侧";
const fmt = x=>x===null?"—":x.toLocaleString("en-US",{useGrouping:false,minimumFractionDigits:0,maximumFractionDigits:2});
const signed=x=>x===null?"—":(x>0?"+":"")+fmt(x);
const pad = x=>String(x).padStart(2,"0");
const key="spoke-passes/work-v1";
let w=clone(trainingOrder), first=0,last=1,pos=4, startupNote="";
try {
  const cached=JSON.parse(localStorage.getItem(key));
  if(cached) { w=Spoke.validate(cached.work); first=Number.isInteger(cached.first)&&w.passes[cached.first]?cached.first:0; last=Number.isInteger(cached.last)&&w.passes[cached.last]?cached.last:w.passes.length-1; pos=Number.isInteger(cached.pos)?cached.pos:1; }
} catch { startupNote="本机缓存无法读取，已打开演练工单"; }
let report, dismissTimer;
function notify(s){$("toast").textContent=s;$("toast").className="visible";clearTimeout(dismissTimer);dismissTimer=setTimeout(()=>$("toast").className="",4800);}
function persist(){
  try{localStorage.setItem(key,JSON.stringify({work:w,first,last,pos}));$("saveState").textContent="已暂存于本机";}
  catch{$("saveState").textContent="暂存失败，请保存工单文件";}
}
function commit(candidate,f=first,l=last,p=pos){
  Spoke.validate(candidate);w=candidate;first=f;last=l;pos=p;draw();persist();
}
function download(name,text,type){
 const url=URL.createObjectURL(new Blob([text],{type})),link=document.createElement("a");link.href=url;link.download=name;document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),3000);
}
function selectPos(value){pos=value;draw();persist();}
function mobileMode(showMap, focusInput=false) {
 document.body.classList.toggle("map-view",showMap);
 $("mapMode").setAttribute("aria-pressed",String(showMap));
 $("enterMode").setAttribute("aria-pressed",String(!showMap));
 if(focusInput) { $("raw").focus(); $("raw").select(); }
}
$("enterMode").onclick=()=>mobileMode(false,true);
$("mapMode").onclick=()=>mobileMode(true);
function wheel(rows,basis){
 const n=rows.length, svg=$("wheel");
 const point=(r,a)=>[Math.sin(a)*r,-Math.cos(a)*r];
 const mode=$("wheelLens").value;
 const direction=basis.direction==="逆时针"?-1:1;
 const ring=(r,stroke,width,fill="none")=>'<circle r="'+r+'" stroke="'+stroke+'" stroke-width="'+width+'" fill="'+fill+'"/>';
 const line=(a,b,stroke,width)=>'<line x1="'+a[0]+'" y1="'+a[1]+'" x2="'+b[0]+'" y2="'+b[1]+'" stroke="'+stroke+'" stroke-width="'+width+'"/>';
 let drawing=ring(117,"#7b8d77",4)+ring(109,"#839580",1)+ring(21,"#8da18a",2,"#2b4136");
 let controls="";
 for(const r of rows){
  const a=direction*(r.pos-0.5)*2*Math.PI/n, rim=point(113,a), hub=point(20,a+(r.side==="L"?0.65:-0.65)), dot=point(114,a), label=point(137,a);
  const chosen=r.pos===pos, flag=Spoke.bandMark(r,mode,w.band);
  const tone=flag.className==="outside"?"#ffb577":flag.className==="unset"?"#88978b":r.side==="L"?"#c5df96":"#b5cbef";
  drawing+=line(hub,rim,chosen?"#e6a56a":"#708776",chosen?2.6:1);
  const half=Math.PI/n;
  const corners=[point(90,a-half),point(153,a-half),point(153,a+half),point(90,a+half)];
  const hit=corners.map(p=>p.join(",")).join(" ");
  const showNumber=chosen||n<=32||r.pos%Math.ceil(n/16)===0;
  const rad=chosen?8:n>40?3.3:5.3;
  controls+='<g data-band="'+flag.className+'" data-pos="'+r.pos+'" aria-label="'+pad(r.pos)+' '+sideName(r.side)+' '+flag.label+'" role="button" tabindex="'+(chosen?0:-1)+'"><polygon points="'+hit+'" fill="transparent"/><circle cx="'+dot[0]+'" cy="'+dot[1]+'" r="'+rad+'" fill="'+(chosen?"#ffbb76":tone)+'" stroke="'+(r.status!=="有效"?"#ffad64":"#24352c")+'" stroke-width="'+(r.status!=="有效"?3:1.2)+'"/>';
  if(showNumber) controls+='<text x="'+label[0]+'" y="'+(label[1]+4)+'" text-anchor="middle" font-family="monospace" font-size="'+(chosen?15:12)+'" font-weight="'+(chosen?800:500)+'" fill="'+(chosen?"#ffbe7a":"#cedacb")+'">'+pad(r.pos)+'</text>';
  if(mode!=="position" && flag.mark && (showNumber||r.status!=="有效")) {
   const symbol=point(95,a);
   controls+='<text x="'+symbol[0]+'" y="'+(symbol[1]+4)+'" text-anchor="middle" font-size="12" fill="#ffce9f">'+flag.mark+'</text>';
  }
  controls+='</g>';
 }
 $("lensNote").textContent=mode==="position"?"":(mode==="target"?"– 未设目标 · ":"")+"↑ 高于 / ↓ 低于 ±"+w.band+"% 参考带 · ! 读数异常";
 svg.innerHTML=drawing+ring(7,"#aabca4",1.2,"#cbd7c3")+line([0,-110],[0,-126],"#f1cc8d",3)+'<text x="0" y="-154" text-anchor="middle" fill="#e2c994" font-size="9">气嘴</text>'+controls;
}
function draw(){
 const p=w.passes[last], b=p.basis;
 pos=Math.min(Math.max(1,pos),b.sides.length);
 report=Spoke.compare(w,first,last);
 $("title").textContent=w.name;$("basis").textContent=[b.wheel,b.view,b.origin,b.direction].join(" · ");
 for(const [id,idx] of [["before",first],["after",last]]){
  $(id).replaceChildren(...w.passes.map((p,i)=>new Option(p.name,i,false,i===idx)));
 }
 $("holes").textContent=b.sides.length+" H";wheel(report.rows,b);
 const r=report.rows[pos-1],cfg=p.setup[r.side],tbl=w.tables.find(t=>t.id===cfg.table);
 $("selected").textContent="孔位 "+pad(pos)+" / "+sideName(r.side);
 $("kgf").textContent=fmt(r.kgf);$("delta").textContent=signed(r.delta);
 $("compareNote").textContent=r.why?"未比较 · "+r.why:"对照轮 "+fmt(r.previous)+" kgf · "+(r.delta===0?"本根张力持平":r.delta>0?"本根张力升高":"本根张力降低");
 $("raw").value=r.raw===null?"":String(r.raw);
 $("cal").textContent=[cfg.instrument,cfg.material,cfg.diameter,tbl?tbl.id+" v"+tbl.version:"标定表缺失"].join(" · ");$("cal").title=tbl?tbl.source:"";
 $("stats").replaceChildren(...["L","R"].map(s=>{
  const x=report.stats[s],el=document.createElement("div"),title=document.createElement("strong"),mean=document.createElement("b"),rest=document.createElement("span");
  title.textContent=sideName(s);mean.textContent=fmt(x.mean);rest.textContent=x.count+"/"+x.total+" 根"+(x.complete?"":" · 部分均值");el.append(title,mean,rest);return el;
 }));
 $("paired").replaceChildren(...["L","R"].map(side=>{
  const pair=report.paired[side], cell=document.createElement("div");
  cell.dataset.side=side;
  const title=document.createElement("strong"),delta=document.createElement("b"),coverage=document.createElement("span"),range=document.createElement("small");
  title.textContent=sideName(side);delta.textContent=signed(pair.meanDelta);
  coverage.textContent=" · "+pair.count+"/"+pair.total+" 根";
  range.textContent=pair.reason || fmt(pair.beforeMean)+" → "+fmt(pair.afterMean)+" kgf";
  cell.append(title,delta,coverage,range);return cell;
 }));
 $("sheetNote").textContent="参考带 ±"+w.band+"% · 目标 kgf  左 "+fmt(w.targets.L)+" / 右 "+fmt(w.targets.R)+" · 缺读与异常排除在均值外。";
 $("rows").replaceChildren(...report.rows.map(r=>{
  const tr=document.createElement("tr");tr.className=r.pos===pos?"chosen":"";
  const fields=[pad(r.pos),sideName(r.side),fmt(r.raw),fmt(r.kgf),signed(r.delta),r.sidePct===null?"—":signed(r.sidePct)+"%",r.targetPct===null?"—":signed(r.targetPct)+"%",r.why?"未比较 · "+r.why:r.status];
  fields.forEach((v,k)=>{const td=document.createElement("td");if(k===0){const btn=document.createElement("button");btn.textContent=v;btn.onclick=()=>{selectPos(r.pos);mobileMode(false,true)};td.append(btn)}else td.textContent=v;
   if(k===5&&r.sidePct!==null&&Math.abs(r.sidePct)>w.band+1e-9 || k===6&&r.targetPct!==null&&Math.abs(r.targetPct)>w.band+1e-9){td.textContent+=(k===5?r.sidePct:r.targetPct)>0?" ↑":" ↓";td.className="bad";}
   tr.append(td);});return tr;
 }));
}
$("wheel").onclick=e=>{const node=e.target.closest("[data-pos]");if(node){selectPos(Number(node.dataset.pos));if(matchMedia("(max-width:760px)").matches) mobileMode(false,true);}};
$("wheel").onkeydown=e=>{
 if(!["ArrowRight","ArrowLeft","ArrowUp","ArrowDown"].includes(e.key))return;
 e.preventDefault();const d=e.key==="ArrowRight"||e.key==="ArrowDown"?1:-1;
 selectPos((pos-1+d+report.rows.length)%report.rows.length+1);
 $("wheel").querySelector('[data-pos="'+pos+'"]').focus();
};
$("wheelLens").onchange=()=>wheel(report.rows,w.passes[last].basis);
$("before").onchange=e=>{first=Number(e.target.value);draw();persist();};
$("after").onchange=e=>{last=Number(e.target.value);draw();persist();};
$("prev").onclick=()=>selectPos((pos+report.rows.length-2)%report.rows.length+1);
$("next").onclick=()=>selectPos(pos%report.rows.length+1);
$("reading").onsubmit=e=>{
 e.preventDefault();const next=clone(w),p=next.passes[last],value=$("raw").value;
 p.readings=p.readings.filter(r=>r.pos!==pos);if(value!=="")p.readings.push({pos,raw:Number(value)});
 try{
  const saved=pos;commit(next);
  const status=report.rows[saved-1].status;
  if($("advance").checked && value!=="" && status==="有效") {
   selectPos(pos%report.rows.length+1);$("raw").focus();$("raw").select();
  }
  notify("已记录 "+pad(saved)+" 号 · "+status);
 }catch(err){notify(err.message);}
};
$("save").onclick=()=>{download(w.name+".json",JSON.stringify({...w,view:{before:w.passes[first].name,after:w.passes[last].name,pos}},null,2),"application/json");notify("工单文件已导出");};
$("open").onclick=()=>$("file").click();
$("file").onchange=async e=>{
 const f=e.target.files[0];if(!f)return;try{const next=Spoke.validate(JSON.parse(await f.text()));const prior=next.passes.findIndex(p=>p.name===next.view?.before),current=next.passes.findIndex(p=>p.name===next.view?.after);
  const selected=Number.isInteger(next.view?.pos)?next.view.pos:1;
  commit(next,prior<0?Math.max(0,next.passes.length-2):prior,current<0?next.passes.length-1:current,selected);notify("已打开 "+next.name);}catch(err){notify("无法打开工单 · "+err.message);}finally{e.target.value="";}
};
$("export").onclick=()=>{
 const num=x=>x===null?"":String(Number(x.toFixed(5)));
 const quote=x=>'"'+String(x).replaceAll('"','""')+'"';
 const fields=["对照轮","当前轮","孔位","侧别","原始值","对照kgf","本轮kgf","变化kgf","偏离侧均值%","偏离目标%","本轮状态","未比较原因","侧覆盖","侧目标kgf","允差%","仪器","材料","线径","标定编号","标定版本","标定来源","配对有效根数","本侧总根数","配对对照均值kgf","配对本轮均值kgf","配对平均变化kgf","配对排除原因"];
 const data=report.rows.map(r=>{const cfg=w.passes[last].setup[r.side],c=w.tables.find(t=>t.id===cfg.table),s=report.stats[r.side],pair=report.paired[r.side];return [w.passes[first].name,w.passes[last].name,r.pos,r.side,num(r.raw),num(r.previous),num(r.kgf),num(r.delta),num(r.sidePct),num(r.targetPct),r.status,r.why,s.count+"/"+s.total,num(w.targets[r.side]),w.band,cfg.instrument,cfg.material,cfg.diameter,cfg.table,c?.version||"",c?.source||"",pair.count,pair.total,num(pair.beforeMean),num(pair.afterMean),num(pair.meanDelta),pair.reason];});
 download(w.name+"-对照.csv","\uFEFF"+[fields,...data].map(row=>row.map(quote).join(",")).join("\r\n"),"text/csv;charset=utf-8");
};
let submitDialog;
function modal(title,html,submit){
 $("dialogTitle").textContent=title;$("dialogBody").innerHTML=html;$("error").textContent="";submitDialog=submit;$("dialog").showModal();
}
$("cancel").onclick=()=>$("dialog").close();
$("dialogForm").onsubmit=e=>{e.preventDefault();try{submitDialog();$("dialog").close();}catch(err){$("error").textContent=err.message;}};
$("add").onclick=()=>{
 modal("新一轮测量",'<label>轮次名称<input id="nameField" required maxlength="80"></label><p class="note">沿用当前轮的清点基准与两侧标定。新一轮从空白读数开始。</p>',()=>{
  const next=clone(w),p=clone(next.passes[last]);p.name=$("nameField").value.trim();p.readings=[];next.passes.push(p);commit(next,last,next.passes.length-1,1);
 });$("nameField").value="复测 "+(w.passes.length+1);
};
$("paste").onclick=()=>{
 modal("导入本轮读数",'<p class="note">以两列 CSV 替换当前轮全部读数。未列出的孔位标为缺读，重复孔位保留并提示。</p><label>选择 CSV 文件<input type="file" id="csvFile" accept=".csv,text/csv"></label><label>或粘贴内容<textarea id="csvText" required placeholder="pos,raw&#10;1,16.5&#10;2,24"></textarea></label>',()=>{
   const next=clone(w);next.passes[last].readings=Spoke.csv($("csvText").value);commit(next);notify("已导入本轮读数");
 });$("csvFile").onchange=async e=>{try{if(e.target.files[0])$("csvText").value=await e.target.files[0].text();}catch(err){$("error").textContent=err.message;}};
};
$("config").onclick=()=>{
 modal("工单设置",'<label>工单名称<input id="nameField" required></label><label>左侧目标 (kgf，可留空)<input type="number" step="any" id="leftTarget"></label><label>右侧目标 (kgf，可留空)<input type="number" step="any" id="rightTarget"></label><label>参考带 (±%)<input type="number" min="0" max="100" step="any" id="band" required></label><details><summary>标定来源、版本与工单结构</summary><p class="note">完整 JSON 可设置每轮的观察面、方向、左右序列及各侧独立标定。编辑此栏后，名称、目标与参考带仍以上方输入为准。</p><textarea id="json" aria-label="工单完整 JSON"></textarea></details>',()=>{
  const next=JSON.parse($("json").value);next.name=$("nameField").value.trim();next.band=Number($("band").value);
  const value=id=>$(id).value===""?null:Number($(id).value);next.targets={L:value("leftTarget"),R:value("rightTarget")};
  Spoke.validate(next);commit(next,Math.min(first,next.passes.length-1),Math.min(last,next.passes.length-1));
 });
 $("nameField").value=w.name;$("band").value=w.band;$("leftTarget").value=w.targets.L??"";$("rightTarget").value=w.targets.R??"";$("json").value=JSON.stringify(w,null,2);
};
$("new").onclick=()=>{
 modal("新建轮组工单",'<label>工单 / 轮组名称<input id="wn" required maxlength="100"></label><label>起始孔<input id="origin" value="气嘴后第一孔" required></label><label>观察面<select id="view"><option>传动侧观察</option><option>非传动侧观察</option></select></label><label>清点方向<select id="direction"><option>顺时针</option><option>逆时针</option></select></label><label>依清点顺序填写各孔侧别（L 左 / R 右）<input id="sideSequence" pattern="[LRlr]{4,72}" required></label><label>标定表 JSON，应用到两侧<textarea id="newTable" required></textarea></label><p class="note">预填表仅供演练。实际测量前替换为与仪表、材料及线径匹配的标定数据。工单设置可分侧修改。</p>',()=>{
  const c=JSON.parse($("newTable").value),name=$("wn").value.trim(),cfg={table:c.id,instrument:c.instrument,material:c.material,diameter:c.diameter};
  const basis={wheel:name,origin:$("origin").value.trim(),view:$("view").value,direction:$("direction").value,sides:$("sideSequence").value.toUpperCase()};
  commit({format:"spoke-passes/1",name,band:10,targets:{L:null,R:null},tables:[c],passes:[{name:"初测",basis,setup:{L:cfg,R:clone(cfg)},readings:[]}]},0,0,1);
 });$("sideSequence").value="LR".repeat(16);$("newTable").value=JSON.stringify(trainingOrder.tables[0],null,2);
};
draw();$("saveState").textContent="离线工单";if(startupNote)notify(startupNote);
