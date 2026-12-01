"use strict";
const $ = id => document.getElementById(id);
const presets = {
  estuary:[["Vermilion","#f76b42"],["Sea glass","#58b7ae"],["Prussian","#314e69"]],
  ochre:[["Yellow ochre","#d3ab58"],["Charcoal","#4b5656"]],
  orchard:[["Citron","#f4ce54"],["Coral","#ec786b"],["Leaf","#65af79"],["Violet","#8b78b0"]]
};
const recipe = set => presets[set].map(([name,color])=>({name,color}));
let source=drawTideline(), name="Tidal heron", inks=recipe("estuary"), paper="#fff5df";
let shifts=inks.map(()=>[0,0]), active=0, view="composite", colors, separation, importSerial=0;
function canvas(w,h){const c=document.createElement("canvas");c.width=w;c.height=h;return c;}
function rgb(color){return "rgb("+color.join(",")+")";}
function message(text){$("status").textContent=text;}
function updateSep(){
  colors=Ink.palette(paper,inks);
  const pixels=source.getContext("2d",{willReadFrequently:true}).getImageData(0,0,source.width,source.height);
  separation=Ink.separate(pixels.data,colors);
}
function relief(index){
  const bit=1<<index;
  return separation.freq.reduce((total,n,id)=>total+((id&bit)?n:0),0);
}
function raw(mode, index, mirror=false, miniature=false){
  const w=source.width,h=source.height,c=canvas(w,h),ctx=c.getContext("2d");
  const data=ctx.createImageData(w,h), ids=mode==="shift"?Ink.shifted(separation.ids,w,h,shifts):separation.ids;
  const bg=miniature?[244,240,222]:[255,255,255],fg=miniature?colors[1<<index].rgb:[15,15,15];
  for(let y=0;y<h;y++) for(let x=0;x<w;x++){
    const id=ids[y*w+(mirror?w-1-x:x)], at=(y*w+x)*4;
    const v=mode==="plate"?(id&(1<<index)?fg:bg):colors[id].rgb;
    data.data[at]=v[0];data.data[at+1]=v[1];data.data[at+2]=v[2];data.data[at+3]=255;
  }
  ctx.putImageData(data,0,0);return c;
}
function makeSheet(mode,index=0,mirror=false){
  const img=raw(mode,index,mirror),w=img.width,h=img.height;
  const scale=Math.max(w,h)/820;
  const pad=Math.ceil(34*scale), bottom=Math.ceil(45*scale);
  const c=canvas(w+pad*2,h+pad+bottom),g=c.getContext("2d");
  g.fillStyle=mode==="plate"?"white":paper;g.fillRect(0,0,c.width,c.height);g.drawImage(img,pad,pad);
  g.strokeStyle="#222";g.lineWidth=Math.max(1,1.3*scale);
  const arm=6*scale, offset=14*scale;
  for(const x of [pad-offset,w+pad+offset])for(const y of [pad-offset,h+pad+offset]){
    g.beginPath();g.moveTo(x-arm,y);g.lineTo(x+arm,y);g.moveTo(x,y-arm);g.lineTo(x,y+arm);g.stroke();
  }
  const baseline=h+pad+bottom*.65;
  g.fillStyle="#323a36";g.font="bold "+Math.max(1,10*scale)+"px monospace"; g.textBaseline="middle";
  const l=mode==="plate"?"PLATE "+String(index+1).padStart(2,"0")+" / "+inks[index].name.toUpperCase():"PULLPROOF / "+(mode==="shift"?"OFFSET PROOF":"COMPOSITE PROOF");
  g.fillText(l,pad,baseline,w*.50);
  g.textAlign="right";g.fillText(mode==="plate"?(mirror?"MIRRORED BLOCK FACE":"PRINT FACE")+" / BLACK = KEEP":name.toUpperCase(),w+pad,baseline,w*.45);
  return c;
}
function preview(){
  const c=makeSheet(view,active),prev=$("preview");
  prev.width=c.width;prev.height=c.height;prev.getContext("2d").drawImage(c,0,0);
  const desc=view==="plate"?"PLATE "+(active+1)+" · BLACK = KEEP":view==="shift"?"OFFSET PROOF":"COMPOSITE PROOF";
  $("proofLabel").textContent=desc;
  $("title").textContent=view==="plate"?inks[active].name:name;
  prev.setAttribute("aria-label",desc+" — "+name);
  $("dimensions").textContent=source.width+" × "+source.height+" px · "+inks.length+" inks";
  $("registration").hidden=view!=="shift";
  document.querySelectorAll("[data-view]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.view===view)));
  document.querySelectorAll(".plateButton").forEach((b,i)=>b.setAttribute("aria-pressed",String(view==="plate"&&i===active)));
}
function opt(value,text){return new Option(text,value);}
function renderRack(){
  $("inkList").replaceChildren();$("swatches").replaceChildren();$("plateList").replaceChildren();
  inks.forEach((ink,i)=>{
    const line=document.createElement("div");line.className="inkLine";
    line.innerHTML='<span class="inkNum"></span><label class="inkColor"><input type="color"><b></b></label><small></small>';
    line.querySelector(".inkNum").textContent=String(i+1).padStart(2,"0");
    line.querySelector("b").textContent=ink.name; const input=line.querySelector("input");
    input.value=ink.color;input.setAttribute("aria-label","Ink "+(i+1)+" transmission colour");
    input.onchange=()=>{ink.color=input.value; ink.name="Custom "+(i+1);$("set").value="custom";refresh();};
    line.querySelector("small").textContent=ink.color.toUpperCase();$("inkList").append(line);
    const b=document.createElement("button");b.className="plateButton";
    const thumb=canvas(118,70), art=raw("plate",i,false,true),tc=thumb.getContext("2d");
    const ratio=Math.min(thumb.width/art.width,thumb.height/art.height);
    tc.drawImage(art,(thumb.width-art.width*ratio)/2,(thumb.height-art.height*ratio)/2,art.width*ratio,art.height*ratio);b.append(thumb);
    const txt=document.createElement("span");txt.className="plateText";txt.innerHTML="<small></small><b></b>";
    txt.firstChild.textContent="PLATE "+String(i+1).padStart(2,"0")+" · "+Math.round(relief(i)/separation.ids.length*100)+"%";
    txt.lastChild.textContent=ink.name;b.append(txt);const arrow=document.createElement("span");arrow.className="arrow";arrow.textContent="↗";b.append(arrow);
    b.onclick=()=>{active=i;setView("plate");$("preview").scrollIntoView({block:"nearest"});};$("plateList").append(b);
  });
  for(const c of colors){
    const b=document.createElement("button");
    const desc=(c.bits?inks.filter((_,i)=>c.bits&(1<<i)).map(i=>i.name).join(" + "):"Bare paper")+" · "+(separation.freq[c.bits]/separation.ids.length*100).toFixed(1)+"% of image";
    b.style.background=rgb(c.rgb);b.title=desc;b.setAttribute("aria-label",desc);
    b.onfocus=b.onpointerenter=()=>{$("mixDescription").textContent=desc;};
    b.onblur=b.onpointerleave=()=>{$("mixDescription").textContent="Includes bare paper and every ink overlap.";};
    b.onclick=()=>{$("mixDescription").textContent=desc;};$("swatches").append(b);
  }
  $("paper").value=paper;$("paperHex").textContent=paper.toUpperCase();
  $("countMix").textContent=colors.length+" mixes";renderShifts();
}
function renderShifts(){
  const area=$("shifts");area.replaceChildren();
  const label=document.createElement("label");label.textContent="Plate";const sel=document.createElement("select");sel.id="shiftPlate";
  inks.forEach((i,n)=>sel.add(opt(n,i.name)));sel.value=active;
  sel.onchange=()=>{active=Number(sel.value);renderShifts();preview();};label.append(sel);area.append(label);
  ["X","Y"].forEach((axis,k)=>{
    const label=document.createElement("label");label.textContent=axis+" (px)";
    const input=document.createElement("input");input.type="number";input.min=-32;input.max=32;input.step=1;input.value=shifts[active][k];
    input.onchange=()=>{shifts[active][k]=Math.max(-32,Math.min(32,Math.round(Number(input.value)||0)));input.value=shifts[active][k];preview();};
    label.append(input);area.append(label);
  });
}
function refresh(){updateSep();renderRack();preview();}
function setView(v){view=v;renderShifts();preview();}
$("set").onchange=()=>{if(presets[$("set").value]){inks=recipe($("set").value);shifts=inks.map(()=>[0,0]);active=0;refresh();}};
$("paper").onchange=()=>{paper=$("paper").value;refresh();};
document.querySelectorAll("[data-view]").forEach(b=>b.onclick=()=>setView(b.dataset.view));
$("resetShifts").onclick=()=>{shifts=inks.map(()=>[0,0]);renderShifts();preview();};
$("import").onclick=()=>$("sourceFile").click();
function loadImage(url){
  return new Promise((resolve,reject)=>{const img=new Image();img.onload=()=>resolve(img);img.onerror=()=>reject(new Error("This image could not be decoded."));img.src=url;});
}
function boundedSource(img){
  const scale=Math.min(1,1000/Math.max(img.width,img.height)),c=canvas(Math.max(1,Math.round(img.width*scale)),Math.max(1,Math.round(img.height*scale)));
  c.getContext("2d",{willReadFrequently:true}).drawImage(img,0,0,c.width,c.height);return c;
}
const validHex=x=>typeof x==="string"&&/^#[a-fA-F0-9]{6}$/.test(x);
async function openProject(file){
  const j=JSON.parse(await file.text());
  if(j.format!=="pullproof"||j.version!==1||typeof j.name!=="string"||!validHex(j.paper)||!Array.isArray(j.inks)||j.inks.length<1||j.inks.length>4||
    !j.inks.every(i=>i&&validHex(i.color)&&typeof i.name==="string"&&i.name.length<=40)||
    !Array.isArray(j.shifts)||j.shifts.length!==j.inks.length||!j.shifts.every(pair=>Array.isArray(pair)&&pair.length===2&&pair.every(n=>Number.isInteger(n)&&Math.abs(n)<=32))||
    typeof j.source!=="string"||!j.source.startsWith("data:image/png;base64,"))throw new Error("The project format or plate settings are invalid.");
  const img=await loadImage(j.source);
  if(Math.max(img.width,img.height)>1000)throw new Error("This project exceeds the 1,000 px working size.");
  return {source:boundedSource(img),name:j.name.slice(0,90),inks:j.inks,paper:j.paper,shifts:j.shifts,
    active:Number.isInteger(j.active)&&j.active>=0&&j.active<j.inks.length?j.active:0,view:["composite","plate","shift"].includes(j.view)?j.view:"composite"};
}
$("sourceFile").onchange=async e=>{
  const file=e.target.files[0];e.target.value="";if(!file)return;
  const serial=++importSerial;message("Opening "+file.name+"…");
  try{
    if(file.size>16*1024*1024)throw new Error("Choose a file under 16 MiB.");
    if(/\.(pullproof|json)$/i.test(file.name)){
      const state=await openProject(file);if(serial!==importSerial)return;
      ({source,name,inks,paper,shifts,active,view}=state);
      $("set").value=Object.keys(presets).find(k=>JSON.stringify(recipe(k))===JSON.stringify(inks))||"custom";
    }else{
      const url=URL.createObjectURL(file);let next;
      try{next=boundedSource(await loadImage(url));}finally{URL.revokeObjectURL(url);}
      if(serial!==importSerial)return;
      source=next;name=file.name.replace(/\.[^.]+$/,"").slice(0,90);active=0;shifts=inks.map(()=>[0,0]);view="composite";
    }
    refresh();message("Opened "+name+".");
  }catch(err){if(serial===importSerial)message("Could not import. "+err.message);}
};
function download(blob,suffix){
  const url=URL.createObjectURL(blob),a=document.createElement("a");
  a.href=url;a.download=(name.replace(/[^\p{L}\p{N}._-]+/gu,"-").slice(0,60)||"proof")+"-"+suffix;a.click();
  setTimeout(()=>URL.revokeObjectURL(url),8000);
}
function png(c){return new Promise((resolve,reject)=>c.toBlob(b=>b?resolve(b):reject(new Error("PNG encoding failed.")),"image/png"));}
function showDialog(title,html){
  $("dialogTitle").textContent=title;$("dialogBody").innerHTML=html;$("dialog").showModal();
}
$("close").onclick=()=>$("dialog").close();
$("guide").onclick=()=>showDialog("Studio guide",'<p><b>1. Choose an image.</b> Start with Tidal heron or import a PNG, JPEG or WebP. The longest working edge is 1,000 pixels.</p><p><b>2. Mix the inks.</b> Change an ink or the paper stock. Each pixel takes the closest available combination in Oklab. Colours are an RGB transparent-ink approximation. Pull a physical test for your stock.</p><p><b>3. Inspect, shift, transfer.</b> Open a plate to see raised areas in black. Offset previews independent shifts in pixels. Print the mirrored black masters at equal scale for direct tracing onto blocks.</p><p>Use Export sheets to save a project. Open the .pullproof file with Import artwork to resume.</p><button class="button secondary" id="restoreDemo">Open Tidal heron sample</button>');
$("guide").addEventListener("click",()=>{$("restoreDemo").onclick=()=>{importSerial++;source=drawTideline();name="Tidal heron";inks=recipe("estuary");paper="#fff5df";shifts=inks.map(()=>[0,0]);active=0;view="composite";$("set").value="estuary";refresh();$("dialog").close();message("Opened Tidal heron sample.");};});
function projectBlob(){
  return new Blob([JSON.stringify({format:"pullproof",version:1,name,source:source.toDataURL("image/png"),inks,paper,shifts,active,view})],{type:"application/json"});
}
async function printPlates(){
  const area=$("printArea");area.replaceChildren();
  for(let i=0;i<inks.length;i++){
    const sheet=makeSheet("plate",i,true),img=new Image();img.src=sheet.toDataURL();
    const sec=document.createElement("section");sec.append(img);area.append(sec);await img.decode();
  }
  $("dialog").close();window.print();
}
$("export").onclick=()=>{
  showDialog("Export sheets",'<div class="exportGrid"><button id="proofPng">Download proof PNG<small>Composite with current registration offsets</small></button><button id="platePng">Download carving master<small></small></button><button id="print">Print all carving masters<small>One mirrored plate per page, with registration crosses</small></button><button id="saveProject">Save editable project<small>Artwork, ink set and registration in a .pullproof file</small></button></div>');
  $("platePng").querySelector("small").textContent="Mirrored PNG · plate "+(active+1)+" / "+inks[active].name;
  $("proofPng").onclick=async()=>download(await png(makeSheet("shift",active)),"proof.png");
  $("platePng").onclick=async()=>download(await png(makeSheet("plate",active,true)),"plate-"+(active+1)+"-mirrored.png");
  $("saveProject").onclick=()=>download(projectBlob(),"studio.pullproof");
  $("print").onclick=printPlates;
};
refresh();
