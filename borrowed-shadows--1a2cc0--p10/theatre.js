"use strict";
const $ = id => document.getElementById(id);
const {width, height, limit} = Optics;
const clampRound = (v,lo,hi) => limit(Math.round(v),lo,hi);
const actNames = ["第一幕","第二幕","第三幕"];
const lampNames = ["红灯","绿灯","蓝灯"];
const accents = ["#ed9b95","#a6d6ad","#a6bbf3"];
const defaults = [[-48,0,46],[-36,2,34],[-48,5,39]];
const fresh = i => ({...(i===0?{angle:54}:{}),lamps:defaults[i].slice(), shifts:[[0,0],[0,0],[0,0]]});
const rig = Scenery.map((_,i)=>fresh(i));
let act=0, mode="lamps", layer=1, selectedLamp=0, xy=[450,190], pending=false, drag=null;
const stage = Screen.make($("screen"));
const storageKey = "borrowed-shadows.album.v1";
const copy = input => JSON.parse(JSON.stringify(input));
function finiteIn(n,lo,hi) {return Number.isInteger(n)&&n>=lo&&n<=hi;}
function layersFor(i, parameters){
  const scene=Scenery[i];
  return scene.atPose && parameters.angle!==undefined?scene.atPose(parameters.angle):scene.layers;
}
function validShot(s) {
  return s && finiteIn(s.act,0,2) && typeof s.id==="string" &&
    (s.rig?.angle===undefined || (s.act===0 && finiteIn(s.rig.angle,0,72))) &&
    Array.isArray(s.rig?.lamps) && s.rig.lamps.length===3 && s.rig.lamps.every(n=>finiteIn(n,-120,120)) &&
    Array.isArray(s.rig.shifts) && s.rig.shifts.length===3 && s.rig.shifts.every((pair,i)=>
      Array.isArray(pair)&&pair.length===2&&finiteIn(pair[0],i?-58:0,i?58:0)&&finiteIn(pair[1],i?-36:0,i?36:0));
}
// A read/write IndexedDB transaction serializes the read, limit check and write
// across tabs. The V1 localStorage value is imported once on database creation.
let shots=[];
let albumOpen=false;
function note(text){$("notice").textContent=text;}
function readLegacyAlbum(){
  try {
    const raw=localStorage.getItem(storageKey);
    if(raw===null)return [];
    const entries=JSON.parse(raw);
    if(!Array.isArray(entries)||entries.length>12||!entries.every(validShot))throw Error();
    return entries;
  }catch{
    note("旧版留影夹无法读取。仍可留住新构图或下载 PNG。");
    return [];
  }
}
function openAlbum(){
  return new Promise((resolve,reject)=>{
    const request=indexedDB.open("borrowed-shadows.album",1);
    request.onupgradeneeded=()=>{
      const store=request.result.createObjectStore("album");
      store.put(readLegacyAlbum(),"shots");
    };
    request.onerror=()=>reject(request.error);
    request.onsuccess=()=>resolve(request.result);
  });
}
const albumDB=openAlbum();
const changes=typeof BroadcastChannel==="function"?new BroadcastChannel("borrowed-shadows.changes"):null;
function displayShots(entries){
  shots=entries;
  $("count").textContent=shots.length;
  if(albumOpen&&$("box").open)gallery();
}
async function updateAlbum(change){
  try{
    const db=await albumDB;
    const result=await new Promise((resolve,reject)=>{
      const transaction=db.transaction("album",change?"readwrite":"readonly");
      const store=transaction.objectStore("album");
      const request=store.get("shots");
      let result;
      request.onsuccess=()=>{
        const entries=request.result;
        if(!Array.isArray(entries)||entries.length>12||!entries.every(validShot)){
          transaction.abort();
          return;
        }
        result=change?change(entries):{entries};
        if(result.changed)store.put(result.entries,"shots");
      };
      transaction.oncomplete=()=>resolve(result);
      transaction.onabort=()=>reject(transaction.error);
    });
    displayShots(result.entries);
    if(result.message)note(result.message);
    if(result.changed)changes?.postMessage("refresh");
  }catch{
    note("浏览器未允许读取或保存剧照。请在留影夹选择“下载当前构图”。");
  }
}
if(changes)changes.onmessage=()=>updateAlbum();
window.addEventListener("focus",()=>updateAlbum());
function draw(){
  pending=false;
  stage.paint(layersFor(act,rig[act]),rig[act].lamps,rig[act].shifts);
  showProbe();
}
function requestDraw(){
  if(!pending){pending=true;requestAnimationFrame(draw);}
}
function format(n) {return n>0?"+"+n:String(n);}
function slider(host,id,label,min,max,accent,change) {
  const wrap=document.createElement("label");wrap.className="slider";
  const head=document.createElement("span"),dot=document.createElement("i"),out=document.createElement("output");
  dot.className="dot"; dot.style.setProperty("--accent",accent);
  out.id=id+"Value";out.htmlFor=id;
  head.append(dot,document.createTextNode(label),out);
  const input=document.createElement("input");
  Object.assign(input,{id,type:"range",min,max,step:1});input.style.setProperty("--accent",accent);
  input.setAttribute("aria-label",label);
  input.addEventListener("input",()=>{note("");change(Number(input.value));syncValues();requestDraw();});
  wrap.append(head,input);$(host).append(wrap);
  return input;
}
function setSlider(id,n,withSign=true){
  $(id).value=n;$(id+"Value").textContent=withSign?format(n):n;
}
function syncValues(){
  rig[act].lamps.forEach((n,i)=>setSlider("lamp"+i,n));
  rig[act].shifts[layer].forEach((n,i)=>setSlider("paper"+i,n));
  xy.forEach((n,i)=>setSlider("probe"+i,n,false));
}
function showProbe(){
  if (mode!=="probe") return;
  const r=stage.sample(...xy);
  $("cross").style.left=(xy[0]+.5)/width*100+"%";
  $("cross").style.top=(xy[1]+.5)/height*100+"%";
  $("sampleColor").style.background="rgb("+r.rgb.join(",")+")";
  const lights=document.createElement("div");lights.className="probeLights";
  r.blocked.forEach((x,i)=>{
    const item=document.createElement("span");
    item.textContent=lampNames[i]+" "+(x===0?"可见":x===1?"被挡":Math.round((1-x)*100)+"% 可见");
    lights.append(item);
  });
  const code=document.createElement("span");code.className="sampleCode";code.textContent="sRGB  "+r.rgb.join(" / ");
  $("probeResult").replaceChildren(lights,code);
}
function showAngle(){
  $("hinge").hidden=act!==0;
  if(act!==0)return;
  const degrees=rig[0].angle;
  $("angle").value=degrees??54;
  $("angleValue").textContent=degrees===undefined?"旧版分镜":degrees+"°";
}
$("angle").oninput=e=>{
  rig[0].angle=Number(e.target.value);showAngle();note("");requestDraw();
};
function syncUI(){
  showAngle();
  [...$("acts").children].forEach((btn,i)=>btn.setAttribute("aria-pressed",String(i===act)));
  [...$("modes").children].forEach(btn=>btn.setAttribute("aria-pressed",String(btn.dataset.mode===mode)));
  $("lampPanel").hidden=mode!=="lamps";$("paperPanel").hidden=mode!=="paper";$("probePanel").hidden=mode!=="probe";
  $("cross").hidden=mode!=="probe";$("screen").dataset.tool=mode;
  $("screen").setAttribute("aria-label",["舞台，方向键左右挪动最近选择的灯","舞台，用方向键移动已选景片","舞台，用方向键移动取色点"][["lamps","paper","probe"].indexOf(mode)]);
  [...$("layerChoices").children].forEach((btn,i)=>{
    btn.textContent=(i?"前":"后")+" · "+Scenery[act].paper[i];btn.setAttribute("aria-pressed",String(i+1===layer));
  });
  $("sceneTitle").textContent=Scenery[act].title;$("line").textContent=Scenery[act].caption;
  $("time").textContent=actNames[act]+"   /   "+Scenery[act].time;
  syncValues();requestDraw();
}
Scenery.forEach((scene,i)=>{
  const btn=document.createElement("button"),no=document.createElement("span");
  no.className="num";no.textContent=["I","II","III"][i];btn.append(no,document.createTextNode(scene.title));
  btn.onclick=()=>{act=i;note("");syncUI();};$("acts").append(btn);
});
lampNames.forEach((name,i)=>{
  const sl=slider("lampSliders","lamp"+i,name,-120,120,accents[i],v=>{selectedLamp=i;rig[act].lamps[i]=v;});
  sl.onfocus=()=>{selectedLamp=i;};
});
[1,2].forEach(i=>{
  const btn=document.createElement("button");btn.onclick=()=>{layer=i;syncUI();};$("layerChoices").append(btn);
});
["左右","上下"].forEach((label,i)=>slider("paperSliders","paper"+i,label,i?-36:-58,i?36:58,"#e3cba5",v=>{rig[act].shifts[layer][i]=v;}));
["幕面 X","幕面 Y"].forEach((label,i)=>slider("probeSliders","probe"+i,label,0,(i?height:width)-1,"#c0c1e0",v=>{xy[i]=v;}));
function selectTool(target){
  if (target.dataset.mode && mode!==target.dataset.mode){mode=target.dataset.mode;syncUI();}
}
$("modes").onclick=e=>selectTool(e.target);
// Some touch browsers suppress the compatibility click after dragging the canvas.
$("modes").onpointerup=e=>{if(e.pointerType==="touch")selectTool(e.target);};
$("reset").onclick=()=>{rig[act]=fresh(act);note("已恢复「"+Scenery[act].title+"」的初始灯景。");syncUI();};
function coords(e){
  const box=$("screen").getBoundingClientRect();
  return [clampRound((e.clientX-box.left)*width/box.width,0,width-1),
    clampRound((e.clientY-box.top)*height/box.height,0,height-1)];
}
function probeAt(point){xy=point;syncValues();showProbe();}
$("screen").onpointerdown=e=>{
  if(!e.isPrimary || e.button!==0) return;
  const canvas=$("screen");canvas.focus({preventScroll:true});canvas.setPointerCapture(e.pointerId);
  const point=coords(e);note("");
  drag={id:e.pointerId,point,light:rig[act].lamps[selectedLamp],shift:rig[act].shifts[layer].slice()};
  if(mode==="probe") probeAt(point);
};
$("screen").onpointermove=e=>{
  if(!drag||drag.id!==e.pointerId)return;
  const point=coords(e),delta=point.map((v,i)=>v-drag.point[i]);
  if(mode==="probe")return probeAt(point);
  if(mode==="lamps") rig[act].lamps[selectedLamp]=clampRound(drag.light+delta[0],-120,120);
  else {
    const fraction=Scenery[act].layers[layer].z/100;
    rig[act].shifts[layer]=[clampRound(drag.shift[0]+delta[0]*fraction,-58,58),clampRound(drag.shift[1]+delta[1]*fraction,-36,36)];
  }
  syncValues();requestDraw();
};
$("screen").onlostpointercapture=()=>{drag=null;};
$("screen").onpointerup=$("screen").onpointercancel=e=>{if(drag?.id===e.pointerId)drag=null;};
$("screen").onkeydown=e=>{
  const v={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowDown:[0,1],ArrowUp:[0,-1]}[e.key];
  if(!v)return;e.preventDefault();const step=e.shiftKey?10:1;
  if(mode==="probe")xy=[clampRound(xy[0]+v[0]*step,0,width-1),clampRound(xy[1]+v[1]*step,0,height-1)];
  else if(mode==="paper"){
    const pair=rig[act].shifts[layer];
    pair[0]=clampRound(pair[0]+v[0]*step,-58,58);pair[1]=clampRound(pair[1]+v[1]*step,-36,36);
  }else rig[act].lamps[selectedLamp]=clampRound(rig[act].lamps[selectedLamp]+v[0]*step,-120,120);
  syncValues();requestDraw();
};
function frameOf(shot){
  const canvas=document.createElement("canvas");
  Screen.make(canvas).paint(layersFor(shot.act,shot.rig),shot.rig.lamps,shot.rig.shifts);
  return canvas;
}
function download(shot){
  const canvas=document.createElement("canvas");canvas.width=width;canvas.height=height+126;
  const ctx=canvas.getContext("2d"),scene=Scenery[shot.act];
  ctx.fillStyle="#261e2b";ctx.fillRect(0,0,canvas.width,canvas.height);ctx.drawImage(frameOf(shot),0,0);
  ctx.fillStyle="#f2dca6";ctx.font="16px monospace";ctx.fillText("BORROWED SHADOWS  /  "+scene.time,24,height+25);
  ctx.fillStyle="#f7ede4";ctx.font="bold 24px serif";ctx.fillText(actNames[shot.act]+" · "+scene.title,24,height+61);
  ctx.font="17px sans-serif";ctx.fillText(scene.caption,24,height+89);
  ctx.fillStyle="#cbbacc";ctx.font="14px monospace";ctx.fillText("RGB  "+shot.rig.lamps.join(" / ")+((shot.rig.angle!==undefined)?"   门 "+shot.rig.angle+"°":"")+"    后景 "+shot.rig.shifts[1]+"    前景 "+shot.rig.shifts[2],24,height+113);
  canvas.toBlob(blob=>{
    if(!blob){note("剧照导出失败，请重试。");return;}
    const url=URL.createObjectURL(blob),a=document.createElement("a");
    a.download="borrowed-shadows-act-"+(shot.act+1)+".png";a.href=url;a.click();
    setTimeout(()=>URL.revokeObjectURL(url),2000);
  },"image/png");
}
const currentShot=()=>({act,rig:copy(rig[act]),id:Date.now().toString(36)+"-"+Math.random().toString(36).slice(2,7)});
$("capture").onclick=()=>{
  const shot=currentShot();
  note("正在留住「"+Scenery[shot.act].title+"」…");
  updateAlbum(entries=>{
    if(entries.length>=12)return {entries,message:"留影夹已满。打开留影夹移除一张，或直接下载当前构图。"};
    return {entries:[shot,...entries],changed:true,message:"已留住「"+Scenery[shot.act].title+"」。点右上留影夹可回放或下载 PNG。"};
  });
};
function showDialog(title){
  $("dialogTitle").textContent=title;$("dialogBody").replaceChildren();
  if(!$("box").open)$("box").showModal();
  return $("dialogBody");
}
function button(label,actOn){
  const b=document.createElement("button");b.textContent=label;b.onclick=actOn;return b;
}
function gallery(){
  albumOpen=true;
  const body=showDialog("留影夹");
  const direct=button("下载当前构图 PNG",()=>download(currentShot()));direct.className="cream";direct.style.marginTop="14px";body.append(direct);
  if(!shots.length){const p=document.createElement("p");p.className="empty";p.textContent="留影夹还是空的。回到幕前点“留住剧照”，即可保存这一幕的灯位与景片。";body.append(p);}
  shots.forEach(s=>{
    const row=document.createElement("article");row.className="shot";
    const img=document.createElement("img");img.alt=Scenery[s.act].title+"剧照";img.src=frameOf(s).toDataURL();
    const title=document.createElement("strong");title.textContent=actNames[s.act]+" · "+Scenery[s.act].title+"　"+Scenery[s.act].time;
    row.append(img,title,button("回到此幕",()=>{act=s.act;rig[act]=copy(s.rig);$("box").close();syncUI();note("已恢复这张剧照的全部灯景。");}),
      button("下载 PNG",()=>download(s)),button("移除",()=>updateAlbum(entries=>({entries:entries.filter(item=>item.id!==s.id),changed:true,message:"已移除这张剧照。"}))));
    body.append(row);
  });
}
$("box").addEventListener("close",()=>{albumOpen=false;});
$("album").onclick=()=>{gallery();updateAlbum();};$("close").onclick=()=>$("box").close();
$("help").onclick=()=>{
  albumOpen=false;
  const body=showDialog("怎么玩");
  for(const text of ["选一幕，移动红、绿、蓝三条灯轨。光被纸偶挡住，影边会显出另外两盏灯混合的颜色。","在“景片”选前景或后景，再在幕上拖动。用方向键微调，按住 Shift 每次移动十格。","在“取色”点幕面，查看三路光和该点的 sRGB。取色标记仅用于观察。","留住剧照后，可在本机留影夹还原当时的构图，或下载带幕名、灯位和景片位置的 PNG。"]){
    const p=document.createElement("p");p.className="help";p.textContent=text;body.append(p);
  }
};
updateAlbum();syncUI();
