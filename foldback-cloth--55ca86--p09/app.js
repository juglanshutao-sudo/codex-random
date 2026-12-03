"use strict";
(() => {
const $=id=>document.getElementById(id), key="foldback-cloth-v1";
let doc=Weave.example(), draft, brush="1", history=[], focus="", cursor={x:0,y:0}, keyboardFace="", loadNote="原创织样已就绪。";
try { const stored=localStorage.getItem(key); if(stored){doc=Weave.read(JSON.parse(stored));loadNote="已恢复本机草稿。";} }
catch {loadNote="暂用示例，可从文件打开作品。";}
function status(msg){$("status").textContent=msg;}
function remember(){history.push(JSON.stringify(doc));if(history.length>60)history.shift();}
function commit(msg){render();try{localStorage.setItem(key,JSON.stringify(doc));status(msg);}catch{status(msg+" 浏览器未保存，请下载作品文件。");}}
let probeX=0, inspecting=false, lastPoint=null;
function probeRow(){return Number($("row").value);}
function readout(side){
  const x=side==="back"?11-probeX:probeX;
  return {x,y:12-probeRow()};
}
function rowView(){
  const row=Number($("row").value),picks=draft.picks.slice((row-1)*4,row*4);
  $("rownum").textContent=String(row).padStart(2,"0");
  $("pickrows").innerHTML=picks.map(p=>`<div class="pickrow"><span>纬 ${String(p.pick).padStart(2,"0")}　${"AB"[p.shuttle]} 梭 ${p.dir==="L>R"?"→":"←"}</span>${p.bits.map((b,e)=>`<i class="bit ${b?"up":""} ${inspecting&&Math.floor(e/4)===probeX?"probeBit":""}"></i>`).join("")}</div>`).join("");
  $("picklist").innerHTML=`<p>全稿 ${draft.shafts} 综组。正面左起，经纱依 A、B 交替穿入。可直接手挑下列经号。</p>`+picks.map(p=>`<p>纬 ${p.pick} · 提经 ${p.ends.join(" ")}。提综组 ${p.shafts.join(" ")}。</p>`).join("");
}
function probeView(){
  const panel=$("localprobe");
  panel.hidden=!inspecting;
  if(!inspecting)return;
  const row=probeRow(),end=probeX*4+1,top="AB"[doc.front[12-row][probeX]];
  const picks=draft.picks.slice((row-1)*4,row*4);
  panel.innerHTML=`<div class="probehead"><button class="closeprobe" type="button">收起定位</button><strong>图行 ${row} · 正面左起 ${probeX+1} 列</strong>　反面 ${12-probeX} 列<br>正面 ${top} 纱在上 · 经 ${end}–${end+3}</div><div class="probepicks">${picks.map(p=>{
    const ends=p.ends.filter(e=>e>=end&&e<end+4);
    return `<div class="probepick">纬 ${p.pick} · ${"AB"[p.shuttle]} ${p.dir==="L>R"?"→":"←"}<small>提 ${ends.join("、")||"无"} 经</small></div>`;
  }).join("")}</div>`;
}
$("localprobe").onclick=e=>{
  if(e.target.closest(".closeprobe"))modeChange($("mode").value==="inspect"?"paint":$("mode").value);
};
function faceView(side) {
  const crop=focus===side?$("frame").value:"all";
  const cropBox=crop==="all"?"0 0 192 192":`${Number(crop[0])*96} ${Number(crop[1])*96} 96 96`;
  $(side).setAttribute("viewBox",cropBox);
  const {x,y}=readout(side);
  const guide=inspecting?`<g class="probe-guide" pointer-events="none" data-row="${probeRow()}" data-column="${x+1}"><path d="M0 ${y*16+1}h192M0 ${(y+1)*16-1}h192" stroke="white" stroke-width="1.6"/><path d="M0 ${y*16+1}h192M0 ${(y+1)*16-1}h192" stroke="#953623" stroke-width=".8" stroke-dasharray="3 2"/><rect x="${x*16+1}" y="${y*16+1}" width="14" height="14" fill="none" stroke="white" stroke-width="2.4"/><rect x="${x*16+1}" y="${y*16+1}" width="14" height="14" fill="none" stroke="#9d3820" stroke-width="1.3"/></g>`:"";
  $(side).innerHTML=ClothArt.face(doc,side,"ui"+side)+guide+(keyboardFace===side?`<rect x="${cursor.x*16+1}" y="${cursor.y*16+1}" width="14" height="14" fill="none" stroke="#e74422" stroke-width="2"/>`:"");
}
function render(){
  draft=Weave.draft(doc);
  for(const side of ["front","back"]) faceView(side);
  $("worktitle").textContent=doc.title;$("titlebox").value=doc.title;
  doc.colors.forEach((color,i)=>{$("color"+i).value=color;$("dot"+i).style.background=color;});
  document.querySelectorAll("[data-brush]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.brush===brush));
  for(const [i,id] of ["quickA","quickB"].entries()){
    const button=$(id);button.setAttribute("aria-pressed",String(i)===brush);
    button.querySelector(".dot").style.background=doc.colors[i];
  }
  $("undo").disabled=!history.length;
  const conflicts=Weave.conflicts(doc), box=$("conflictbox");
  const pins=doc.wishes.join("").replaceAll(".","").length;
  box.hidden=!pins;
  box.textContent=`反面已标 ${pins} 格，${conflicts.length} 格冲突。`+(conflicts.length?conflicts.map(c=>`图行 ${c.row}、左起 ${c.x} 列需 ${"AB"[c.expected]} 纱，实际 ${"AB"[c.actual]} 纱`).join("；"):"白点位置均符合期望。");
  rowView();probeView();
}
function edit(side,x,y,saveUndo=true){
  const mode=$("mode").value;
  lastPoint={x:side==="back"?11-x:x,row:12-y};
  if(mode==="inspect"){
    selectProbe(12-y,side==="back"?11-x:x);
    return false;
  }
  if(mode!=="paint" && side!=="back"){status("请在反面织样上标记或擦除期望。");return false;}
  const rows=mode==="paint"?doc.front:doc.wishes, pos=mode==="paint"&&side==="back"?11-x:x;
  const value=mode==="erase"?".":mode==="paint"&&side==="back"?String(1-Number(brush)):brush;
  if(rows[y][pos]===value)return false;
  if(saveUndo)remember();
  Weave.setCell(rows,y,pos,value);
  commit(`${side==="back"?"反":"正"}面 · 图行 ${12-y}、左起 ${x+1} 列已更新。`);return true;
}
for(const side of ["front","back"]){
  const svg=$(side);let dragging=null, changed=false, last=null;
  function point(e){
    const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse());
    const box=svg.viewBox.baseVal;
    if(p.x<box.x||p.y<box.y||p.x>=box.x+box.width||p.y>=box.y+box.height)return [-1,-1];
    return [Math.floor(p.x/16),Math.floor(p.y/16)];
  }
  function paint(e){
    const [x,y]=point(e);if(x<0||x>11||y<0||y>11)return;
    const from=last||[x,y],n=Math.max(1,Math.abs(x-from[0]),Math.abs(y-from[1]));
    for(let i=1;i<=n;i++) {const px=Math.round(from[0]+(x-from[0])*i/n),py=Math.round(from[1]+(y-from[1])*i/n);if(edit(side,px,py,!changed))changed=true;}
    last=[x,y];
  }
  svg.addEventListener("pointerdown",e=>{if(!e.isPrimary||e.button!==0)return;keyboardFace="";svg.setPointerCapture(e.pointerId);dragging=e.pointerId;changed=false;last=null;paint(e);});
  svg.addEventListener("pointermove",e=>{if(dragging===e.pointerId) paint(e);});
  svg.addEventListener("lostpointercapture",()=>{dragging=null;last=null;});
  svg.addEventListener("blur",()=>{keyboardFace="";faceView(side);});
  svg.addEventListener("keydown",e=>{
    const moves={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
    if(!moves[e.key] && ![" ","Enter"].includes(e.key))return;
    e.preventDefault();keyboardFace=side;
    if(moves[e.key]){cursor.x=Math.max(0,Math.min(11,cursor.x+moves[e.key][0]));cursor.y=Math.max(0,Math.min(11,cursor.y+moves[e.key][1]));}
    else edit(side,cursor.x,cursor.y);
    if(focus===side && $("frame").value!=="all") $("frame").value=String(Math.floor(cursor.x/6))+Math.floor(cursor.y/6);
    faceView(side);status(`当前位置：图行 ${12-cursor.y}、左起 ${cursor.x+1} 列。`);
  });
}
document.querySelectorAll("[data-brush]").forEach(b=>b.onclick=()=>{brush=b.dataset.brush;render();});
function modeChange(value){
  $("mode").value=value;$("quickmode").value=value;
  const targeting=value==="wish"||value==="erase";
  $("hint").textContent=value==="paint"?"点按或拖画织样，将所选纱色换到表层。":value==="inspect"?"点按织样定位一格，查看两面位置与该格的四次进纬。":"在反面点按或拖画。白点符合期望，红叉标出冲突。";
  if(targeting&&focus==="front")setFocus("back");
  if(value==="inspect"){
    const start=lastPoint||{row:probeRow(),x:probeX};selectProbe(start.row,start.x);
  }
  else{inspecting=false;render();}
}
function selectProbe(row,x){
  probeX=x;inspecting=true;$("row").value=String(row);
  if(focus&&$("frame").value!=="all"){
    const pos=readout(focus);
    $("frame").value=String(Math.floor(pos.x/6))+Math.floor(pos.y/6);
  }
  for(const side of ["front","back"])faceView(side);
  rowView();probeView();
}
$("mode").onchange=()=>modeChange($("mode").value);
$("quickmode").onchange=()=>modeChange($("quickmode").value);
for(const [i,id] of ["quickA","quickB"].entries()) $(id).onclick=()=>{brush=String(i);render();};
$("quicksave").onclick=()=>$("save").click();
function setFocus(which){
  if(focus&&which&&focus!==which&&$("frame").value!=="all"){
    cursor.x=11-cursor.x;
    const old=$("frame").value;
    $("frame").value=String(1-Number(old[0]))+old[1];
  }
  focus=which;
  if(focus)$("faces").dataset.focus=focus;else delete $("faces").dataset.focus;
  $("zoomtools").hidden=!focus;$("quickdock").hidden=!focus;
  $("zoom").textContent=focus?"并看两面":"放大单面";
  $("swap").textContent=focus==="front"?"翻到反面 ↶":"翻回正面 ↷";
  for(const side of ["front","back"])faceView(side);
}
$("frame").onchange=()=>{
  if(focus && $("frame").value!=="all"){
    const code=$("frame").value;
    cursor={x:Number(code[0])*6,y:Number(code[1])*6};
    if(inspecting){
      const pos=readout(focus);
      const x=Math.max(cursor.x,Math.min(cursor.x+5,pos.x)),y=Math.max(cursor.y,Math.min(cursor.y+5,pos.y));
      selectProbe(12-y,focus==="front"?x:11-x);
    }
  }
  if(focus)faceView(focus);
};
$("zoom").onclick=()=>setFocus(focus?"":(["wish","erase"].includes($("mode").value)?"back":"front"));
$("swap").onclick=()=>setFocus(focus==="front"?"back":"front");
$("row").oninput=()=>selectProbe(probeRow(),probeX);
$("titlebox").onchange=()=>{try{const val=Weave.read({...doc,title:$("titlebox").value});if(doc.title!==val.title){remember();doc=val;commit("已更新作品名。");}}catch(e){$("titlebox").value=doc.title;status(e.message);}};
for(let i=0;i<2;i++)$("color"+i).onchange=()=>{const v=$("color"+i).value;if(v.toLowerCase()===doc.colors[1-i].toLowerCase()){$("color"+i).value=doc.colors[i];status("两层需要不同的纱色。");return;}remember();doc.colors[i]=v;commit("已更新两面织样的纱色。");};
$("undo").onclick=()=>{if(history.length){doc=Weave.read(JSON.parse(history.pop()));commit("已撤销一次修改。");}};
$("blank").onclick=()=>{remember();doc={...Weave.example(),title:"未题家书",front:Array(12).fill("000000000000")};commit("已新建空白织样。撤销可恢复上一张。");};
function download(data,type,suffix){const a=document.createElement("a"),url=URL.createObjectURL(new Blob([data],{type}));a.href=url;a.download=doc.title.replace(/[\\/:*?"<>|]/g,"_")+suffix;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1500);}
$("save").onclick=()=>{download(JSON.stringify(doc,null,2)+"\n","application/json",".foldback.json");status("已生成可再次打开的作品文件。");};
$("open").onclick=()=>$("file").click();
$("file").onchange=async e=>{const file=e.target.files[0];if(!file)return;try{if(file.size>65536)throw Error("文件超过 64 KiB。");const loaded=Weave.read(JSON.parse(await file.text()));remember();doc=loaded;commit("已打开作品文件。");}catch(err){status("打开失败："+err.message);}finally{e.target.value="";}};
$("svgout").onclick=()=>download(ClothArt.sheet(doc),"image/svg+xml",".svg");
$("csvout").onclick=()=>download(Weave.csv(doc),"text/csv;charset=utf-8","-提挑.csv");
$("threadout").onclick=()=>download(Weave.shaftsCSV(doc),"text/csv;charset=utf-8","-穿综.csv");
function printPages(){$("pages").innerHTML=Paper.pages(doc);}
window.addEventListener("beforeprint",printPages);
$("print").onclick=()=>{printPages();window.print();};
render();if(matchMedia("(max-width:700px)").matches)setFocus("front");status(loadNote);
})();
