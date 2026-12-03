"use strict";
const $=id=>document.getElementById(id), Q=window.Quill, examples=window.QuillEditions;
const Press=window.QuillPress;
let passInk="",plates=[];
const key="rolling-quill.plate.v1", deg=a=>a*180/Math.PI;
let doc=Q.validate(examples[0]), m, page, selected=0, phase=.285, proof=true;
let frame=0, lastTime=0, rigFrame, drag=null;
function message(s,bad=false){$("status").textContent=s;$("status").className=bad?"error":"";}
try{
  const draft=localStorage.getItem(key);
  if(draft) doc=Q.validate(JSON.parse(draft));
}catch{message("未能读取上次草稿。可以从 JSON 打开稿件。",true);}
function persist(){
  try{localStorage.setItem(key,JSON.stringify(doc));}
  catch{message("此浏览器无法暂存。请使用「保存稿件」保留 JSON。",true);}
}
function download(s,type,ext){
  const url=URL.createObjectURL(new Blob([s],{type}));
  const a=document.createElement("a");a.href=url;a.download=doc.title.replace(/[\\/:*?"<>|]/g,"_")+ext;
  a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);
}
const coords=p=>Q.fmt(p[0])+","+Q.fmt(-p[1]);
function printing(){return !proof && $("press").open;}
function refreshPasses(){
  $("marks").checked=doc.registrationMarks===true;
  plates=Press.plateSet(m,page,$("marks").checked);
  if(!plates.some(p=>p.ink===passInk))passInk="";
  $("pass").replaceChildren(new Option("全色叠印",""));
  for(const p of plates)$("pass").add(new Option("第 "+p.order+" 版  "+p.ink+"  ·  "+p.pens.length+" 笔",p.ink));
  $("pass").value=passInk;
  $("passCount").textContent=plates.length+" 色";
}
function passControls(){
  const p=plates.find(v=>v.ink===passInk);
  $("earlier").disabled=!p||p.order===1;
  $("later").disabled=!p||p.order===plates.length;
  $("passInfo").textContent=p?"第 "+p.order+" / "+plates.length+" 版　·　绘笔 "+p.pens.join("、"):"按版序叠印。选取单色可调整先后顺序。";
}
function renderStage(){
  const stage=$("stage"), b=page.box;
  let box=b, guides="";
  if(proof){
    const points=page.lines.flatMap(l=>l.pts).concat(doc.vertices.flatMap(at=>Q.trace(m,{at}).pts),[[0,0]]);
    box=Q.bounds(points,5);
    const marks=m.events.map(e=>'<path d="M '+e.x+' -.65 v 1.3" stroke="#8d967f" stroke-width=".28"/>').join("");
    guides='<path d="M '+box[0]+' 0 H '+(box[0]+box[2])+'" stroke="#9c9c83" stroke-width=".24" stroke-dasharray=".9 .7"/>'+marks;
  }else{
    guides='<rect x="'+b[0]+'" y="'+b[1]+'" width="'+b[2]+'" height="'+b[3]+'" fill="#fffaf0" stroke="#a4a58d" vector-effect="non-scaling-stroke" stroke-width="1"/>';
  }
  stage.setAttribute("viewBox",proof?box.map(Q.fmt).join(" "):page.viewBox);
  stage.dataset.mode=proof?"motion":"art";
  stage.setAttribute("aria-label",proof?"绘笔的滚线与当前轮板姿态":"实际输出画幅与绘笔路径");
  const printingNow=printing();
  const inkArt=printingNow?Press.content(plates,passInk):page.layers.join("");
  stage.innerHTML=guides+inkArt+(proof?'<g id="body"></g>':"");
  $("motion").setAttribute("aria-pressed",String(proof));$("art").setAttribute("aria-pressed",String(!proof));
  $("legend").textContent=proof?"● 当前支点　◎ 所选绘笔":"纸边留白 3 mm　·　笔宽 0.35 mm";
  $("press").hidden=proof;
  $("exportLabel").textContent=printingNow?(passInk?"导出本色 SVG":"导出套印 SVG"):"导出 SVG";
  if(printingNow && $("marks").checked)$("legend").textContent="四角对位线 1.3 mm　·　笔宽 0.35 mm";
  passControls();
  $("units").textContent=proof?"1 unit = 1 mm":"实际画幅";
  $("transport").hidden=!proof;$("readings").hidden=!proof;
  const pass=printingNow && plates.find(v=>v.ink===passInk);
  $("plateName").textContent=pass?"第 "+pass.order+" / "+plates.length+" 色版  ·  "+pass.ink+"  ·  "+pass.pens.length+" 笔":doc.vertices.length+" 边轮  /  "+doc.pens.length+" 支绘笔  /  "+doc.cycles+" 圈";
  $("plateMetric").textContent=b[2].toFixed(1)+" × "+b[3].toFixed(1)+" mm";
  paintPose();
}
function paintPose(){
  const {index,e,t}=Q.locate(m,phase);
  if(proof){
    const v=doc.vertices.map(p=>Q.transform(e,p,t));
    const tip=Q.transform(e,doc.pens[selected].at,t);
    $("body").innerHTML='<polygon points="'+v.map(coords).join(" ")+'" fill="#7e9876" fill-opacity=".16" stroke="#2e5040" stroke-width=".45"/>'+
      '<path d="M '+e.x+' 0 L '+coords(tip)+'" stroke="#3e5844" stroke-width=".26" stroke-dasharray="1 .7"/>'+
      '<circle cx="'+e.x+'" cy="0" r="1.15" fill="#b4512e" stroke="#fffaf0" stroke-width=".3"/>'+
      '<circle cx="'+tip[0]+'" cy="'+(-tip[1])+'" r="1.2" fill="'+doc.pens[selected].ink+'" stroke="#fffaf0" stroke-width=".4"/>';
  }
  $("percent").textContent=Math.round(phase*100)+"%";$("scrub").value=Math.round(phase*1000);
  $("pivot").innerHTML="V"+(e.i+1)+' <span>· 圈 '+e.cycle+"/"+doc.cycles+"</span>";
  $("angle").innerHTML=deg(e.angle).toFixed(1)+'<span> °</span>';
  const rows=$("rows").children;
  for(let i=0;i<rows.length;i++)rows[i].classList.toggle("active",proof && i===index);
}
function renderRig(keepScale=false){
  const all=doc.vertices.concat(doc.pens.map(p=>p.at));
  if(!keepScale){
    const b=Q.bounds(all,4),scale=Math.min(244/b[2],140/b[3]);
    rigFrame={scale,ox:148-scale*(b[0]+b[2]/2),oy:87-scale*(b[1]+b[3]/2)};
  }
  const {scale,ox,oy}=rigFrame;
  const local=p=>[ox+p[0]*scale,oy-p[1]*scale];
  const outline=doc.vertices.map(p=>local(p).join(",")).join(" ");
  const vertices=doc.vertices.map((p,i)=>{const [x,y]=local(p);
    return '<circle cx="'+x+'" cy="'+y+'" r="2.6" fill="#3f604a"/><text x="'+(x+5)+'" y="'+(y+11)+'" fill="#425c47" font-family="monospace" font-size="10">V'+(i+1)+'</text>';}).join("");
  const circle=i=>{const [x,y]=local(doc.pens[i].at);
    return '<g data-pen="'+i+'" style="cursor:grab"><circle cx="'+x+'" cy="'+y+'" r="8" fill="transparent"/><circle cx="'+x+'" cy="'+y+'" r="'+(i===selected?5:3.75)+'" fill="'+doc.pens[i].ink+'" stroke="white" stroke-width="1"/>'+
      (i===selected?'<circle cx="'+x+'" cy="'+y+'" r="7.5" fill="none" stroke="#244535" stroke-width="1.3"/>':'')+'</g>';};
  const order=doc.pens.map((_,i)=>i).filter(i=>i!==selected).concat(selected);
  $("rig").innerHTML='<defs><pattern id="dots" width="12" height="12" patternUnits="userSpaceOnUse"><circle cx="6" cy="6" r=".7" fill="#a9b99e"/></pattern></defs><rect width="296" height="174" fill="url(#dots)"/><polygon points="'+outline+'" fill="#cbdabe" stroke="#405f49" stroke-width="1.4"/>'+vertices+order.map(circle).join("");
  const pen=doc.pens[selected];
  $("px").value=pen.at[0];$("py").value=pen.at[1];$("ink").value=pen.ink;
}
function renderNibs(){
  const box=$("nibs");box.replaceChildren();
  doc.pens.forEach((p,i)=>{
    const b=document.createElement("button");b.style.background=p.ink;
    const rgb=[1,3,5].map(n=>parseInt(p.ink.slice(n,n+2),16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);
    b.style.color=(.2126*rgb[0]+.7152*rgb[1]+.0722*rgb[2])>.179?"#000":"#fff";
    b.textContent=i+1;b.setAttribute("aria-label","绘笔 "+(i+1));b.setAttribute("aria-pressed",String(i===selected));
    b.onclick=()=>{selected=i;renderRig();renderNibs();paintPose();box.children[i].focus();};box.append(b);
  });
  $("add").disabled=doc.pens.length>=8;$("remove").disabled=doc.pens.length<=1;
}
function rebuild({sync=false,keepScale=false}={}){
  m=Q.compile(doc);page=Q.layout(m);refreshPasses();
  $("workName").textContent=doc.title;$("perimeter").innerHTML=m.perimeter.toFixed(2)+' <span>mm</span>';
  $("totalEvents").textContent=m.events.length+" 次";$("rows").innerHTML=m.events.map(e=>"<tr>"+[e.cycle,"V"+(e.i+1),e.x.toFixed(3),deg(e.angle).toFixed(2),deg(e.swept).toFixed(2)].map(s=>"<td>"+s+"</td>").join("")+"</tr>").join("");
  renderRig(keepScale);renderNibs();renderStage();
  if(sync){$("verts").value=doc.vertices.map(p=>p.join(", ")).join("\n");$("cycles").value=doc.cycles;$("title").value=doc.title;}
}
function change(fn,options){
  try{const next=structuredClone(doc);fn(next);doc=Q.validate(next);
    selected=Math.min(selected,doc.pens.length-1);rebuild(options);message("稿件已更新。");persist();return true;
  }catch(err){message(err.message,true);return false;}
}
function stop(){cancelAnimationFrame(frame);frame=0;$("play").textContent="▶ 播放";}
function tick(now){phase=Math.min(1,phase+Math.max(0,now-lastTime)/(doc.cycles*6500));lastTime=now;paintPose();
  if(phase===1)stop();else frame=requestAnimationFrame(tick);}
$("play").onclick=()=>{if(frame){stop();return;}if(phase>=1)phase=0;lastTime=performance.now();$("play").textContent="Ⅱ 暂停";frame=requestAnimationFrame(tick);};
$("next").onclick=()=>{stop();const {index}=Q.locate(m,phase);phase=phase>=1?0:index===m.events.length-1?1:m.events[index+1].swept/m.total;paintPose();};
$("scrub").oninput=()=>{stop();phase=Number($("scrub").value)/1000;paintPose();};
for(const id of ["motion","art"])$(id).onclick=()=>{stop();proof=id==="motion";renderStage();};
for(const [id,n] of [["px",0],["py",1]]) $(id).onchange=()=>{
  const value=$(id).valueAsNumber;
  if(!change(d=>d.pens[selected].at[n]=value)) $(id).value=doc.pens[selected].at[n];};
$("ink").oninput=()=>change(d=>d.pens[selected].ink=$("ink").value);
$("add").onclick=()=>{
  const p=doc.pens[selected];selected=doc.pens.length;
  change(d=>d.pens.push({at:[Math.min(100,p.at[0]+2),Math.min(100,p.at[1]+2)],ink:p.ink}));};
$("remove").onclick=()=>change(d=>d.pens.splice(selected,1));
$("apply").onclick=()=>{stop();change(d=>{
  d.vertices=$("verts").value.trim().split(/\r?\n/).map(line=>{
    const pieces=line.trim().split(/[,，\s]+/);if(pieces.length!==2||pieces.some(p=>!p))throw Error("每行应输入一对坐标，如 12, 5。");
    return pieces.map(Number);});d.cycles=$("cycles").valueAsNumber;
},{sync:true});};
$("title").onchange=()=>{if(!change(d=>d.title=$("title").value))$("title").value=doc.title;};
function loadDoc(data){const v=Q.validate(data);stop();doc=v;selected=0;phase=0;proof=true;passInk="";$("press").open=false;$("marks").checked=false;rebuild({sync:true});message("已打开「"+doc.title+"」。");persist();}
examples.forEach((v,i)=>$("preset").add(new Option(v.title,String(i))));
$("preset").onchange=()=>{if($("preset").value!=="")loadDoc(examples[Number($("preset").value)]);$("preset").value="";};
$("open").onclick=()=>$("file").click();
$("file").onchange=async()=>{try{
  const file=$("file").files[0];if(!file)return;if(file.size>100000)throw Error("稿件超过 100 KB。");loadDoc(JSON.parse(await file.text()));
}catch(err){message("未载入："+err.message,true);}finally{$("file").value="";}};
$("export").onclick=()=>{
  const separate=printing();
  const data=separate?Press.serialize(m,page,plates,passInk):Q.svg(m);
  const suffix=separate?(passInk?"-"+passInk.slice(1):"-overprint"):"";
  download(data,"image/svg+xml",suffix+".svg");
  message(separate?"已导出当前套印校样。":"已导出 "+doc.pens.length+" 条分笔路径。");
};
$("press").ontoggle=()=>{if(m)renderStage();};
$("pass").onchange=()=>{passInk=$("pass").value;renderStage();};
$("marks").onchange=()=>{const enabled=$("marks").checked;change(d=>d.registrationMarks=enabled);};
function movePass(step){
  const order=Press.passes(doc),i=order.indexOf(passInk),j=i+step;
  if(i<0||j<0||j>=order.length)return;
  [order[i],order[j]]=[order[j],order[i]];
  change(d=>d.inkOrder=order);
}
$("earlier").onclick=()=>movePass(-1);
$("later").onclick=()=>movePass(1);
$("pack").onclick=()=>{
  download(Press.zip(Press.archiveFiles(m,page,$("marks").checked)),"application/zip","-plates.zip");
  message("已导出 "+plates.length+" 个色版、总样和套印清单。");
};
$("save").onclick=()=>{download(JSON.stringify(doc,null,2)+"\n","application/json",".quill.json");message("已保存可重新打开的稿件。");};
$("csv").onclick=()=>{const records=m.events.map(e=>[e.cycle,e.i+1,Q.fmt(e.x),Q.fmt(deg(e.angle)),Q.fmt(deg(e.swept))].join(","));
  download(["cycle,vertex,pivot_x_mm,turn_deg,start_deg",...records].join("\n")+"\n","text/csv",".csv");};
const rig=$("rig");
rig.onpointerdown=ev=>{const target=ev.target.closest("[data-pen]");if(!target)return;
  selected=Number(target.dataset.pen);drag={id:ev.pointerId,start:[...doc.pens[selected].at]};
  rig.setPointerCapture(ev.pointerId);renderRig(true);renderNibs();paintPose();};
rig.onpointermove=ev=>{if(!drag||drag.id!==ev.pointerId)return;
  const pt=new DOMPoint(ev.clientX,ev.clientY).matrixTransform(rig.getScreenCTM().inverse());
  const {scale,ox,oy}=rigFrame;
  const clamp=v=>Math.max(-100,Math.min(100,Math.round(v*10)/10));
  doc.pens[selected].at=[clamp((pt.x-ox)/scale),clamp((oy-pt.y)/scale)];
  rebuild({keepScale:true});};
rig.onpointerup=ev=>{if(!drag||drag.id!==ev.pointerId)return;drag=null;renderRig();message("笔位已更新。");persist();};
rig.onpointercancel=()=>{if(drag){doc.pens[selected].at=drag.start;drag=null;rebuild();}};
rebuild({sync:true});
