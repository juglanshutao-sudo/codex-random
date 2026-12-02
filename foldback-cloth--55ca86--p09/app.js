"use strict";
(() => {
const $=id=>document.getElementById(id), key="foldback-cloth-v1";
let doc=Weave.example(), draft, brush="1", history=[], focus="", cursor={x:0,y:0}, keyboardFace="", loadNote="原创织样已就绪。";
try { const stored=localStorage.getItem(key); if(stored){doc=Weave.read(JSON.parse(stored));loadNote="已恢复本机草稿。";} }
catch {loadNote="暂用示例，可从文件打开作品。";}
function status(msg){$("status").textContent=msg;}
function remember(){history.push(JSON.stringify(doc));if(history.length>60)history.shift();}
function commit(msg){render();try{localStorage.setItem(key,JSON.stringify(doc));status(msg);}catch{status(msg+" 浏览器未保存，请下载作品文件。");}}
function rowView(){
  const row=Number($("row").value),picks=draft.picks.slice((row-1)*4,row*4);
  $("rownum").textContent=String(row).padStart(2,"0");
  $("pickrows").innerHTML=picks.map(p=>`<div class="pickrow"><span>纬 ${String(p.pick).padStart(2,"0")}　${"AB"[p.shuttle]} 梭 ${p.dir==="L>R"?"→":"←"}</span>${p.bits.map(b=>`<i class="bit ${b?"up":""}"></i>`).join("")}</div>`).join("");
  $("picklist").innerHTML=`<p>全稿 ${draft.shafts} 综组。正面左起，经纱依 A、B 交替穿入。可直接手挑下列经号。</p>`+picks.map(p=>`<p>纬 ${p.pick} · 提经 ${p.ends.join(" ")}。提综组 ${p.shafts.join(" ")}。</p>`).join("");
}
function faceView(side) {
  $(side).innerHTML=ClothArt.face(doc,side,"ui"+side)+(keyboardFace===side?`<rect x="${cursor.x*16+1}" y="${cursor.y*16+1}" width="14" height="14" fill="none" stroke="#e74422" stroke-width="2"/>`:"");
}
function render(){
  draft=Weave.draft(doc);
  for(const side of ["front","back"]) faceView(side);
  $("worktitle").textContent=doc.title;$("titlebox").value=doc.title;
  doc.colors.forEach((color,i)=>{$("color"+i).value=color;$("dot"+i).style.background=color;});
  document.querySelectorAll("[data-brush]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.brush===brush));
  $("undo").disabled=!history.length;
  const conflicts=Weave.conflicts(doc), box=$("conflictbox");
  const pins=doc.wishes.join("").replaceAll(".","").length;
  box.hidden=!pins;
  box.textContent=`反面已标 ${pins} 格，${conflicts.length} 格冲突。`+(conflicts.length?conflicts.map(c=>`图行 ${c.row}、左起 ${c.x} 列需 ${"AB"[c.expected]} 纱，实际 ${"AB"[c.actual]} 纱`).join("；"):"白点位置均符合期望。");
  rowView();
}
function edit(side,x,y,saveUndo=true){
  const mode=$("mode").value;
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
  function point(e){const r=svg.getBoundingClientRect();return [Math.floor((e.clientX-r.left)/r.width*12),Math.floor((e.clientY-r.top)/r.height*12)];}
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
    faceView(side);status(`当前位置：图行 ${12-cursor.y}、左起 ${cursor.x+1} 列。`);
  });
}
document.querySelectorAll("[data-brush]").forEach(b=>b.onclick=()=>{brush=b.dataset.brush;render();});
$("mode").onchange=()=>{$("hint").textContent=$("mode").value==="paint"?"点按或拖画织样，将所选纱色换到表层。":"在反面点按或拖画。白点符合期望，红叉标出冲突。";if($("mode").value!=="paint"&&focus==="front")setFocus("back");};
function setFocus(which){focus=which;if(focus)$("faces").dataset.focus=focus;else delete $("faces").dataset.focus;$("zoomtools").hidden=!focus;$("zoom").textContent=focus?"并看两面":"放大单面";$("swap").textContent=focus==="front"?"翻到反面 ↶":"翻回正面 ↷";}
$("zoom").onclick=()=>setFocus(focus?"":$("mode").value==="paint"?"front":"back");
$("swap").onclick=()=>setFocus(focus==="front"?"back":"front");
$("row").oninput=rowView;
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
render();status(loadNote);
})();
