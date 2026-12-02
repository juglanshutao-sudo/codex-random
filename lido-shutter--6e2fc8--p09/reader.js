"use strict";
const plates = [
  {file:"dive",zh:"最后一跃",en:"The last dive",time:"19:42",poem:"跳板仍然温热。\n他把落日留在身后。"},
  {file:"lane",zh:"独自返游",en:"One length home",time:"20:06",poem:"水线浮起又沉下，\n还有一双手在数池砖。"},
  {file:"buoy",zh:"浮圈守夜",en:"The night watch",time:"20:31",poem:"门已经锁好。\n风替值夜人推了浮圈一下。"}
];
const modes={
  proof:"完整原画，供逐相对照；切换「实物栅片」可看纸上效果。",
  reading:"保留四相共有的静景，在活动区域展宽实际露出的窄列。",
  mask:"黑条遮住四分之三，显示纸版与透明栅片的实际叠合。",
  base:"移开栅片后的纸底版。切换观看方式即可继续逐相阅读。"
};
const $=id=>document.getElementById(id);
const art=$("art"), ctx=art.getContext("2d"), stage=$("stage");
const phaseSlots=[0,0,0], cache=new Map();
let selected=0, imageVersion=0, ready=false, drag=null;
const shutter=4, pitch=16;
const romans=["I","II","III"], numerals=["一","二","三"];
function getImage(name){
  if(!cache.has(name)){
    const image=new Image();
    const promise=new Promise((resolve,reject)=>{
      image.onload=()=>resolve(image);
      image.onerror=()=>{cache.delete(name);reject(new Error("图版未能载入。请重新打开页面。"));};
    });
    cache.set(name,promise);
    image.src="media/"+name+".png";
  }
  return cache.get(name);
}
async function paint(){
  const version=++imageVersion;
  const idx=selected, p=phaseSlots[idx], offset=p*shutter, mode=$("mode").value;
  $("phase").value=p;
  const letter="ABCD"[p], distance=(p*.75).toFixed(2);
  $("position").textContent=letter+" · "+distance+" mm";
  for(const id of ["stage","phase"]){
    $(id).setAttribute("aria-valuetext",letter+"，"+distance+" 毫米");
  }
  stage.setAttribute("aria-valuenow",String(p+1));
  $("modehelp").textContent=modes[mode];
  const fixed=mode==="base";
  $("phase").disabled=$("prev").disabled=$("next").disabled=fixed;
  stage.setAttribute("aria-disabled",String(fixed));
  try{
    const name=plates[idx].file;
    const [image, shared]=await Promise.all([
      getImage(name+(mode==="proof"?"-proof":"-weave")),
      mode==="reading"?getImage(name+"-shared"):null
    ]);
    if(version!==imageVersion)return;
    const w=art.width,h=art.height;
    ctx.clearRect(0,0,w,h);
    ctx.imageSmoothingEnabled=false;
    if(mode==="proof")ctx.drawImage(image,0,p*h,w,h,0,0,w,h);
    else if(mode==="base")ctx.drawImage(image,0,0);
    else if(mode==="mask"){
      ctx.fillStyle="#000";ctx.fillRect(0,0,w,h);
      for(let x=offset;x<w;x+=pitch)ctx.drawImage(image,x,0,shutter,h,x,0,shutter,h);
    }else{
      // Pack the exposed samples and interpolate the gaps. Keep sample bands on
      // their physical coordinates; pad ends with the nearest available column.
      const strip=document.createElement("canvas"); strip.width=w/pitch+2;strip.height=h;
      const sc=strip.getContext("2d");sc.imageSmoothingEnabled=true;
      for(let x=offset,k=1;x<w;x+=pitch,k++)sc.drawImage(image,x,0,shutter,h,k,0,1,h);
      sc.drawImage(image,offset,0,shutter,h,0,0,1,h);
      sc.drawImage(image,w-pitch+offset,0,shutter,h,strip.width-1,0,1,h);
      ctx.imageSmoothingEnabled=true;
      ctx.drawImage(strip,offset+shutter/2-pitch*1.5,0,strip.width*pitch,h);
      ctx.drawImage(shared,0,0);
      ctx.imageSmoothingEnabled=false;
      for(let x=offset;x<w;x+=pitch)ctx.drawImage(image,x,0,shutter,h,x,0,shutter,h);
    }
    ready=true;$("loading").hidden=true;art.dataset.rendered=idx+"-"+p+"-"+mode;
  }catch(err){
    if(version!==imageVersion)return;
    ready=false;$("loading").hidden=false;$("loading").textContent=err.message;
  }
}
function openPlate(i){
  selected=i;drag=null;ready=false;
  const item=plates[i];
  $("sidecode").innerHTML="第"+numerals[i]+"幕 <span>/</span> "+item.time;
  $("sceneTitle").textContent=item.zh;$("poem").textContent=item.poem;
  $("caption").textContent=romans[i]+". "+item.en;
  $("platecode").textContent="PLATE 0"+(i+1)+" / 03";$("clock").textContent=item.time;
  $("scenes").querySelectorAll("button").forEach((b,n)=>b.setAttribute("aria-pressed",String(i===n)));
  $("loading").textContent="正在展开图版…";$("loading").hidden=false;
  paint();
}
function setPhase(p){
  if($("mode").value==="base")return;
  phaseSlots[selected]=((p%4)+4)%4;
  paint();
}
plates.forEach((p,i)=>{
  const b=document.createElement("button");
  b.innerHTML='<img alt="" src="media/'+p.file+'-thumb.png"><span><strong>'+p.zh+'</strong><small lang="en">'+p.en+'</small></span>';
  b.addEventListener("click",()=>openPlate(i));$("scenes").append(b);
});
$("prev").onclick=()=>setPhase(phaseSlots[selected]-1);
$("next").onclick=()=>setPhase(phaseSlots[selected]+1);
$("phase").oninput=e=>setPhase(Number(e.target.value));
$("mode").onchange=()=>paint();
stage.onkeydown=e=>{
  const value=phaseSlots[selected];
  const go={ArrowLeft:value-1,ArrowRight:value+1,Home:0,End:3};
  if(Object.hasOwn(go,e.key)){e.preventDefault();setPhase(go[e.key]);}
};
stage.onpointerdown=e=>{
  if(!ready||e.button!==0||$("mode").value==="base"||!e.isPrimary)return;
  drag={id:e.pointerId,x:e.clientX,p:phaseSlots[selected],unit:Math.max(24,stage.clientWidth/10)};
  stage.setPointerCapture(e.pointerId);
};
stage.onpointermove=e=>{
  if(drag&&drag.id===e.pointerId){
    const p=drag.p+Math.round((e.clientX-drag.x)/drag.unit);
    if(((p%4)+4)%4!==phaseSlots[selected])setPhase(p);
  }
};
stage.onpointerup=stage.onpointercancel=stage.onlostpointercapture=()=>{drag=null;};
openPlate(0);
