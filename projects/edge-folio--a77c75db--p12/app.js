import { canvas, loadImage, target, printDocument, verifyPrint, WIDTH, SCALE, COUNTS, PITCHES, SIDES, rowFor, installedLeaf } from "./folio.js";
import { drawBook } from "./preview.js";

const $=id=>document.getElementById(id);
let state={count:36,pitch:1.25,fit:"cover",fan:100,side:"front",fault:false,slot:17,leaf:17};
let plates={}, masters={}, replacing="front", modelVersion=0, importVersion=0;
const format="edge-folio-project/1";
const status=(label,error=false)=>{ $("status").textContent=label; $("status").dataset.error=String(error); };
const options=(el,values,label)=>el.replaceChildren(...values.map(v=>new Option(label(v),v)));
options($("count"),COUNTS,i=>i+" 叶");
options($("pitch"),PITCHES,i=>i+" mm");

function sync() {
  $("fit").value=state.fit; $("count").value=state.count; $("pitch").value=state.pitch; $("fan").value=state.fan;
  $("fault").checked=state.fault; $("fault-slot").hidden=!state.fault;
  options($("slot"),Array.from({length:state.count-1},(_,i)=>i),i=>(i+1)+" ↔ "+(i+2)); $("slot").value=state.slot;
  options($("leaf"),Array.from({length:state.count},(_,i)=>i),i=>String(i+1).padStart(2,"0")); $("leaf").value=state.leaf;
  for(const side of SIDES){
    $("thumb-"+side).src=plates[side].url;
    $("name-"+side).textContent=plates[side].name;
  }
  update();
}

function rebuild() {
  modelVersion++;
  masters=Object.fromEntries(SIDES.map(side=>[side,target(plates[side].img,state.count,state.pitch,state.fit)]));
  sync();
}

function update() {
  const {count,pitch,fan,side,leaf,fault,slot}=state;
  $("fanval").value=fan+"%";
  document.querySelectorAll("[data-side]").forEach(el=>el.setAttribute("aria-pressed",String(el.dataset.side===side)));
  $("summary").textContent=count+" 叶　/　"+pitch+" mm";
  $("plateName").textContent=(side==="front"?"A　":"B　")+plates[side].name+(fan===0?" · 合拢":"");
  $("visible").textContent="当前露边 "+(pitch*fan/100).toFixed(2)+" mm"+(fault?" · 错装 "+(slot+1)+" ↔ "+(slot+2):"");
  drawBook($("book"),masters[side],state);
  const band=pitch*SCALE;
  const actual=installedLeaf(leaf,state);
  $("leaf").value=leaf;
  $("locators").hidden=!fault;
  if(fault){
    for(const [id,pos] of [["locate-first",slot],["locate-second",slot+1]]){
      $(id).textContent="第 "+(pos+1)+" 位 → 第 "+(installedLeaf(pos,state)+1)+" 叶";
      $(id).setAttribute("aria-pressed",String(leaf===pos));
    }
  }
  for(const s of SIDES){
    const dest=$(s==="front"?"bandA":"bandB");
    if(dest.height!==band) dest.height=band;
    dest.getContext("2d").drawImage(masters[s],0,rowFor(s,actual,count)*band,WIDTH,band,0,0,dest.width,dest.height);
  }
  $("register").textContent="书芯第 "+(leaf+1)+" 位 · 装入第 "+(actual+1)+" 叶 · 正扇第 "+(actual+1)+" 带 / 反扇第 "+(count-actual)+" 带 · 成品长边 124 mm";
  if((count-1)*pitch>76) $("register").textContent+=" · 满扇累计位移超过 76 mm 叶宽，制作时请试扇或减小叶距。";
}

function download(name,body,type){
  const url=URL.createObjectURL(new Blob([body],{type}));
  const a=document.createElement("a"); a.href=url;a.download=name;a.click();
  setTimeout(()=>URL.revokeObjectURL(url),15000);
}

function embedded(image){
  const ratio=Math.min(1,1600/Math.max(image.width,image.height));
  const c=canvas(Math.max(1,Math.round(image.width*ratio)),Math.max(1,Math.round(image.height*ratio)));
  const ctx=c.getContext("2d");ctx.fillStyle="#fff";ctx.fillRect(0,0,c.width,c.height);
  ctx.drawImage(image,0,0,c.width,c.height);
  return c.toDataURL("image/png");
}

function checkState(s){
  const inRange=(v,max)=>Number.isInteger(v)&&v>=0&&v<=max;
  if(!s || !COUNTS.includes(s.count)||!PITCHES.includes(s.pitch)||!inRange(s.fan,100)||!SIDES.includes(s.side)||typeof s.fault!=="boolean"||!inRange(s.slot,s.count-2)||!inRange(s.leaf,s.count-1)) throw Error("工程参数无效");
  const fit=s.fit===undefined?"cover":s.fit;
  if(!["cover","contain"].includes(fit)) throw Error("未知画幅适配模式");
  return {...Object.fromEntries(Object.keys(state).map(k=>[k,s[k]])),fit};
}

async function openProject(file){
  const ticket=++importVersion;
  if(file.size>40*1024*1024) throw Error("工程超过 40 MB");
  const obj=JSON.parse(await file.text());
  if(obj.format!==format) throw Error("工程版本或文件类型不符");
  const next=checkState(obj.state), loaded={};
  for(const side of SIDES){
    const item=obj.plates?.[side];
    if(!item || typeof item.name!=="string" || item.name.length>120 || typeof item.url!=="string" || !/^data:image\/png;base64,[a-z0-9+/=]+$/i.test(item.url)) throw Error("缺少内嵌 PNG 画稿");
    const img=await loadImage(item.url);
    if(Math.max(img.width,img.height)>1600) throw Error("工程画稿超过 1600 像素");
    loaded[side]={name:item.name,url:item.url,img};
  }
  if(ticket!==importVersion) return;
  plates=loaded;state=next;rebuild();status("已重开工程，画稿与装帧参数已恢复。");
}

async function openArt(file){
  const ticket=++importVersion, side=replacing;
  if(file.size>15*1024*1024 || !["image/jpeg","image/png","image/webp"].includes(file.type)) throw Error("请选择 15 MB 内的 PNG、JPEG 或 WebP");
  const ref=URL.createObjectURL(file);
  try{
    const original=await loadImage(ref);
    const url=embedded(original);
    const img=await loadImage(url);
    if(ticket!==importVersion) return;
    plates[side]={name:file.name.replace(/\.[^.]+$/,"").slice(0,120),url,img};
    rebuild();status("已替换画稿，当前使用"+$("fit").selectedOptions[0].text+"。");
  } finally {URL.revokeObjectURL(ref);}
}

function fileAction(id,fn){
  $(id).onchange=async e=>{
    const file=e.target.files[0];
    e.target.value="";
    if(!file) return;
    try{await fn(file);}catch(err){status("读取失败 · "+err.message,true);}
  };
}

function attach() {
  $("count").onchange=e=>{
    state.count=Number(e.target.value);state.slot=Math.min(state.slot,state.count-2);state.leaf=Math.min(state.leaf,state.count-1);rebuild();
    status("已更新叶数与画稿裁取范围。");
  };
  $("fit").onchange=e=>{state.fit=e.target.value;rebuild();status("已更新画幅适配。");};
  $("pitch").onchange=e=>{state.pitch=Number(e.target.value);rebuild();status("已更新满扇叶距与印件带宽。");};
  $("fan").oninput=e=>{state.fan=Number(e.target.value);update();};
  $("fault").onchange=e=>{
    state.fault=e.target.checked;
    $("fault-slot").hidden=!state.fault;
    if(state.fault) state.leaf=state.slot;
    update();
  };
  $("leaf").onchange=e=>{state.leaf=Number(e.target.value);update();};
  $("slot").onchange=e=>{state.slot=Number(e.target.value);state.leaf=state.slot;update();};
  $("locate-first").onclick=()=>{state.leaf=state.slot;update();};
  $("locate-second").onclick=()=>{state.leaf=state.slot+1;update();};
  document.querySelectorAll("[data-side]").forEach(btn=>btn.onclick=()=>{state.side=btn.dataset.side;update();});
  for(const side of SIDES) $("upload-"+side).onclick=()=>{replacing=side;$("imgfile").click();};
  $("open").onclick=()=>$("projfile").click();$("verify").onclick=()=>$("printfile").click();
  $("save").onclick=()=>{
    const project={format,state,plates:Object.fromEntries(SIDES.map(s=>[s,{name:plates[s].name,url:plates[s].url}]))};
    download("book.edge.json",JSON.stringify(project),"application/json");status("已保存工程，含两面画稿。");
  };
  $("export").onclick=()=>{
    download("book.print.html",printDocument(masters,state.count,state.pitch),"text/html");
    status("已导出 "+state.count/2+" 张 A4。打开印件可打印或存为 PDF。");
  };
  fileAction("imgfile",openArt);fileAction("projfile",openProject);
  fileAction("printfile",async file=>{
    if(file.size>45*1024*1024) throw Error("印件超过 45 MB");
    const ver=modelVersion;
    status("正在按实印位置裁取，重组两面画稿…");
    const report=await verifyPrint(await file.text(),masters,state.count,state.pitch);
    if(ver!==modelVersion) throw Error("校验时工程已更改，请重新校验");
    status("标准版式通过 · 双面重组 · "+report.mismatches+" / "+report.total+" 像素有差异。",report.mismatches>0);
  });
}
try {
  const artwork=[["front","海岬灯塔","headland"],["back","月下归帆","moon"]];
  await Promise.all(artwork.map(async ([s,name,file])=>{
    const img=await loadImage("./assets/"+file+".png");
    plates[s]={name,img,url:embedded(img)};
  }));
  rebuild();attach();
} catch(err) {status("书芯加载失败 · "+err.message,true);}
