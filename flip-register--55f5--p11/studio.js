"use strict";
const $=id=>document.getElementById(id);
const paths={
  folder:'<path d="M2 6h7l2 2h9v10H2z"/><path d="M2 10h18"/>',
  save:'<path d="M3 3h13l3 3v13H3z"/><path d="M7 3v6h8V3M7 19v-7h8v7"/>',
  export:'<path d="M12 4h7v7m0-7-9 9M8 5H3v14h14v-5"/>',
  rename:'<path d="m5 15 10-10 3 3L8 18l-4 1z"/>',
  board:'<path d="M3 8V3h5m6 0h5v5m0 6v5h-5m-6 0H3v-5"/><path d="M9 9h4v4H9z"/>',
  grid:'<rect x="3" y="3" width="16" height="16" rx="1"/><path d="M8 3v16m6-16v16M3 8h16M3 14h16"/>',
  onion:'<path d="m2 10 9-6 9 6-9 6z"/><path d="m3 14 8 5 8-5"/>',
  pen:'<path d="m4 15 10-10 4 4L8 19H4zM12 7l4 4"/>',
  eraser:'<path d="m3 13 9-10 7 7-8 9H8zM8 8l7 7m-4 4h9"/>',
  timer:'<circle cx="11" cy="13" r="7"/><path d="M9 2h4m-2 4V3m0 6v4l3 2"/>',
  film:'<rect x="2" y="5" width="18" height="13" rx="1"/><path d="M7 5v13m8-13v13M2 9h5m-5 5h5m8-5h5m-5 5h5"/>',
  plus:'<path d="M11 4v14M4 11h14"/>',
  copy:'<rect x="8" y="8" width="11" height="11" rx="1"/><path d="M14 5V3H3v11h2"/>',
  trash:'<path d="M3 6h16M7 6V3h8v3m2 0-1 13H6L5 6m4 4v5m4-5v5"/>',
  play:'<path d="m6 3 13 8-13 8z" fill="currentColor" stroke="none"/>',
  undo:'<path d="M3 9h9c4 0 6 2 6 5s-2 4-5 4M3 9l4-4M3 9l4 4"/>',
  redo:'<path d="M19 9h-9c-4 0-6 2-6 5s2 4 5 4m10-9-4-4m4 4-4 4"/>',
  pause:'<path d="M6 4h3v14H6zm7 0h3v14h-3z" fill="currentColor" stroke="none"/>'
};
function icon(node,name){node.dataset.icon=name;node.innerHTML='<svg viewBox="0 0 22 22" aria-hidden="true">'+paths[name]+'</svg>'}
document.querySelectorAll("[data-icon]").forEach(i=>icon(i,i.dataset.icon));
const {W,H,LIMIT}=Flip;
let project=emberMoth(),selected=0,ink=4,erase=false,showGrid=false,onion=false,dirty=false;
let playing=false,raf=0,clockStart=0,schedule=null,stroke=null;
let cursor=[0,0],showCursor=false;
const undoSteps=[], redoSteps=[];
let savedProject=JSON.stringify(project);
function snapshot(){return {data:JSON.stringify(project), selected}}
function recordEdit(){
  undoSteps.push(snapshot());
  if(undoSteps.length>40) undoSteps.shift();
  redoSteps.length=0;
}
function updateHistory(){
  $("undo").disabled=!undoSteps.length;
  $("redo").disabled=!redoSteps.length;
}
function restoreHistory(source,destination,message){
  stop();
  if(!source.length) return;
  destination.push(snapshot());
  const step=source.pop();project=JSON.parse(step.data);selected=step.selected;
  dirty=step.data!==savedProject;showCursor=false;
  status(message);render();reveal();
}
const board=$("board"),ctx=board.getContext("2d");
const pad=n=>String(n).padStart(2,"0");
const frame=()=>project.frames[selected];
const seconds=ms=>(ms/1000).toFixed(2)+" s";
const status=t=>{$("status").textContent=t};
const safeName=()=>project.name.toLowerCase().replace(/[^\p{L}\p{N}]+/gu,"-").replace(/^-|-$/g,"") || "clip";
function rgb(hex){return [1,3,5].map(i=>parseInt(hex.slice(i,i+2),16))}
function inkInfo(index) {
  if(index === 0) return {name:"Transparent", description:"Transparent", button:"Transparent"};
  const hex=project.palette[index].toUpperCase();
  const stock=Flip.inks.indexOf(hex,1);
  const name=stock>=1 ? Flip.names[stock] : "Ink "+pad(index);
  const description=name+" · "+hex;
  return {name,description,button:stock>=1 ? name+" ink" : description};
}
function raster(pixels, context, ghost=null) {
  const image=context.createImageData(W,H), colors=project.palette.map(rgb);
  for(let i=0;i<pixels.length;i++){
    const k=i*4,v=pixels[i];
    if(v){image.data.set(colors[v],k);image.data[k+3]=255}
    else if(ghost?.[i]){image.data.set([94,77,151,85],k)}
  }
  context.putImageData(image,0,0);
}
function drawBoard(){
  const previous=project.frames[(selected+project.frames.length-1)%project.frames.length];
  raster(frame().pixels,ctx,onion && !playing && project.frames.length>1 ? previous.pixels:null);
  $("paper").classList.toggle("show-grid",showGrid && !playing);
  const description="Pixel drawing board. Arrows move, Enter draws, Delete erases.";
  const cellText="X "+cursor[0]+", Y "+cursor[1]+", "+inkInfo(frame().pixels[cursor[1]*W+cursor[0]]).description;
  board.setAttribute("aria-label",showCursor && !playing ? description+" "+cellText : description);
  $("cursor").hidden=!showCursor || playing;
  $("cursor").style.left=cursor[0]*100/W+"%";$("cursor").style.top=cursor[1]*100/H+"%";
  $("xy").textContent=showCursor?"X "+pad(cursor[0])+" / Y "+pad(cursor[1]):"X — / Y —";
}
function thumb(i){
  const b=$("strip").children[i];
  b.setAttribute("aria-label","Frame "+(i+1)+", "+project.frames[i].ms+" milliseconds");
  b.setAttribute("aria-current",String(i===selected));
  b.querySelector("b").textContent=pad(i+1);
  b.querySelector("em").textContent=project.frames[i].ms+" ms";
  raster(project.frames[i].pixels,b.querySelector("canvas").getContext("2d"));
}
function syncStrip(){
  const strip=$("strip");
  while(strip.children.length>project.frames.length) strip.lastChild.remove();
  while(strip.children.length<project.frames.length){
    const b=document.createElement("button");b.className="frame";
    b.innerHTML='<canvas width="40" height="32" aria-hidden="true"></canvas><span><b></b><em></em></span>';
    b.onclick=()=>{stop();selected=Array.from(strip.children).indexOf(b);render()};
    strip.append(b);
  }
  project.frames.forEach((_,i)=>thumb(i));
}
function selectInk(value){stop();ink=value;erase=false;render()}
function render(){
  const p=project,map=Flip.timing(p);
  updateHistory();$("edit-ink").disabled=erase;
  $("title").textContent=p.name;
  $("nframes").textContent=pad(p.frames.length);
  $("loop").textContent=seconds(map.duration_ms);
  $("transport-time").textContent=map.duration_ms+" ms total";
  $("stage-frame").textContent="FRAME / "+pad(selected+1);
  $("frame-index").textContent=pad(selected+1)+" / "+pad(p.frames.length);
  $("hold").value=frame().ms;
  $("hold").disabled=playing;
  $("less").disabled=playing || frame().ms<=20;
  $("more").disabled=playing || frame().ms>=5000;
  $("drop").disabled=p.frames.length===1 || playing;
  $("add").disabled=$("copy").disabled=p.frames.length===LIMIT || playing;
  $("onion").disabled=p.frames.length===1 || playing;
  $("pencil").setAttribute("aria-pressed",String(!erase));
  $("eraser").setAttribute("aria-pressed",String(erase));
  $("grid").setAttribute("aria-pressed",String(showGrid));
  $("onion").setAttribute("aria-pressed",String(onion));
  $("state").textContent=playing?"Playing":"Edit mode";
  icon($("play").querySelector("i"),playing?"pause":"play");
  $("play").querySelector("span").textContent=playing?"Pause":"Play loop";
  $("ink-name").textContent=inkInfo(erase?0:ink).name;
  $("hex").textContent=erase?"ALPHA 0":p.palette[ink].toUpperCase();
  Array.from($("palette").children).forEach((b,i)=>{
    b.style.setProperty("--color",p.palette[i+1]);
    b.setAttribute("aria-pressed",String(i+1===ink && !erase));
    const info=inkInfo(i+1); b.title=info.description; b.setAttribute("aria-label",info.button);
  });
  syncStrip();drawBoard();
}
function reveal(){
  const strip=$("strip"), b=strip.children[selected];
  const r=strip.getBoundingClientRect(),s=b.getBoundingClientRect();
  if(s.left<r.left) strip.scrollLeft+=s.left-r.left;
  if(s.right>r.right) strip.scrollLeft+=s.right-r.right;
}
function edited(message){dirty=JSON.stringify(project)!==savedProject;status(message);updateHistory()}
for(let i=1;i<Flip.inks.length;i++){
  const b=document.createElement("button");b.className="swatch";
  b.onclick=()=>selectInk(i);$("palette").append(b);
}
function stop(){
  finishStroke();
  if(!playing) return;playing=false;cancelAnimationFrame(raf);render();
}
function tick(now){
  if(!playing) return;
  const next=Flip.frameAt(now-clockStart,schedule);
  if(next!==selected){selected=next;render();reveal()}
  raf=requestAnimationFrame(tick);
}
$("play").onclick=()=>{
  if(playing){stop();return}
  finishStroke();playing=true;showCursor=false;schedule=Flip.timing(project);
  clockStart=performance.now()-schedule.frames[selected].start_ms;
  render();raf=requestAnimationFrame(tick);
};
$("pencil").onclick=()=>{stop();erase=false;render()};
$("eraser").onclick=()=>{stop();erase=true;render()};
$("grid").onclick=()=>{showGrid=!showGrid;render()};
$("onion").onclick=()=>{onion=!onion;render()};
function pointEvent(e){return Flip.cell(e.clientX,e.clientY,board.getBoundingClientRect())}
function paint(x,y,value){
  const i=y*W+x;if(frame().pixels[i]===value) return false;
  if(!stroke || !stroke.changed) recordEdit();
  frame().pixels[i]=value;return true;
}
function finishStroke(){
  if(!stroke) return;
  if(stroke.changed) edited("Frame "+pad(selected+1)+" edited");
  const id=stroke.id;stroke=null;
  if(board.hasPointerCapture(id)) board.releasePointerCapture(id);
}
function strokeTo(p){
  const value=erase?0:ink;
  Flip.line(stroke.last || p,p,(x,y)=>{if(paint(x,y,value)) stroke.changed=true});
  stroke.last=p;cursor=p;showCursor=true;thumb(selected);drawBoard();
}
board.onpointerdown=e=>{
  if(e.button!==0 || stroke) return;
  const p=pointEvent(e);if(!p) return;
  stop();board.focus({preventScroll:true});board.setPointerCapture(e.pointerId);
  stroke={id:e.pointerId,last:null,changed:false};strokeTo(p);e.preventDefault();
};
board.onpointermove=e=>{
  const p=pointEvent(e);
  if(stroke){if(stroke.id!==e.pointerId) return;if(p) strokeTo(p);else stroke.last=null}
  else if(p && e.pointerType!=="touch"){cursor=p;showCursor=true;drawBoard()}
};
board.onpointerup=e=>{if(stroke?.id===e.pointerId) finishStroke()};
board.onpointercancel=board.onlostpointercapture=board.onpointerup;
board.onpointerleave=()=>{if(!stroke){showCursor=false;drawBoard()}};
board.onblur=()=>{showCursor=false;drawBoard()};
board.onkeydown=e=>{
  const delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
  if(!delta && !["Enter"," ","Delete","Backspace"].includes(e.key))return;
  e.preventDefault();stop();showCursor=true;
  if(delta) cursor=[Math.max(0,Math.min(W-1,cursor[0]+delta[0])),Math.max(0,Math.min(H-1,cursor[1]+delta[1]))];
  else{
    if(paint(...cursor,["Delete","Backspace"].includes(e.key)||erase?0:ink)) edited("Frame "+pad(selected+1)+" edited");
    thumb(selected);
  }
  drawBoard();$("cell-speech").textContent=board.getAttribute("aria-label");
};
function changeHold(n){
  if(!Number.isInteger(n) || n<20 || n>5000){status("Enter a whole exposure from 20 to 5000 ms.");render();return}
  if(n!==frame().ms){finishStroke();recordEdit();frame().ms=n;edited("Exposure set to "+n+" ms")}render();
}
$("hold").onchange=e=>changeHold(e.target.valueAsNumber);
$("hold").onkeydown=e=>{if(e.key==="Enter") e.target.blur()};
$("less").onclick=()=>changeHold(Math.max(20,frame().ms-10));
$("more").onclick=()=>changeHold(Math.min(5000,frame().ms+10));
function insert(copy){
  if(project.frames.length>=LIMIT)return;
  finishStroke();recordEdit();
  const f=copy?{ms:frame().ms,pixels:[...frame().pixels]}:Flip.blank(frame().ms);
  project.frames.splice(++selected,0,f);edited(copy?"Frame duplicated":"Blank frame inserted");render();reveal();
}
$("add").onclick=()=>insert(false);$("copy").onclick=()=>insert(true);
$("drop").onclick=()=>{
  if(project.frames.length===1)return;
  finishStroke();recordEdit();
  project.frames.splice(selected,1);selected=Math.min(selected,project.frames.length-1);
  edited("Frame deleted");render();reveal();
};
$("undo").onclick=()=>restoreHistory(undoSteps,redoSteps,"Edit undone");
$("redo").onclick=()=>restoreHistory(redoSteps,undoSteps,"Edit restored");
document.addEventListener("keydown",e=>{
  if(e.altKey || !(e.ctrlKey || e.metaKey) || e.target.closest("input,textarea,dialog")) return;
  const key=e.key.toLowerCase();
  if(key!=="z" && key!=="y") return;
  e.preventDefault();
  if(key==="y" || e.shiftKey) restoreHistory(redoSteps,undoSteps,"Edit restored");
  else restoreHistory(undoSteps,redoSteps,"Edit undone");
});
const inkDialog=$("ink-dialog"), hexInput=$("ink-hex"), picker=$("ink-picker");
$("edit-ink").onclick=()=>{
  stop();
  const counts=project.frames.map(f=>f.pixels.reduce((n,v)=>n+Number(v===ink),0));
  $("ink-title").textContent="Edit ink "+pad(ink);
  $("ink-impact").textContent=counts.reduce((a,b)=>a+b,0)+" cells use this ink across "+counts.filter(n=>n>0).length+" frames.";
  hexInput.value=project.palette[ink].toUpperCase();picker.value=hexInput.value;
  inkDialog.returnValue="";inkDialog.showModal();hexInput.focus();hexInput.select();
};
hexInput.oninput=()=>{if(hexInput.validity.valid)picker.value=hexInput.value};
picker.oninput=()=>{hexInput.value=picker.value.toUpperCase()};
hexInput.onkeydown=e=>{
  if(e.key==="Enter"){e.preventDefault();inkDialog.querySelector("form").requestSubmit($("apply-ink"))}
};
inkDialog.querySelector("form").onsubmit=e=>{
  if(e.submitter?.value!=="apply")return;
  const hex=hexInput.value.toUpperCase();
  if(!/^#[0-9A-F]{6}$/.test(hex) || project.palette[ink].toUpperCase()===hex) return;
  recordEdit();project.palette[ink]=hex;edited("Updated ink "+pad(ink)+" throughout the clip");render();
};
function ask(title,message,value=null,action="Apply"){
  stop();
  const d=$("dialog"),input=$("dialog-input");
  $("dialog-title").textContent=title;$("dialog-message").textContent=message;
  $("dialog-ok").textContent=action;input.hidden=value===null;input.required=value!==null;input.value=value??"";
  d.returnValue="";d.showModal();if(value!==null){input.focus();input.select()}
  return new Promise(resolve=>d.addEventListener("close",()=>resolve(d.returnValue==="ok"?(value===null?true:input.value.trim()):null),{once:true}));
}
async function replace(p,message){
  finishStroke();
  if(dirty && !await ask("Replace this clip?","The current clip has edits. Save a project file to keep them.",null,"Replace"))return;
  stop();project=p;savedProject=JSON.stringify(p);undoSteps.length=0;redoSteps.length=0;selected=0;dirty=false;cursor=[0,0];showCursor=false;status(message);render();$("strip").scrollLeft=0;
}
$("rename").onclick=async()=>{
  const name=await ask("Rename clip","The project file and export use this name.",project.name,"Rename");
  if(name && name!==project.name){recordEdit();project.name=name;edited("Clip renamed");render()}
};
$("new").onclick=()=>replace(Flip.make("Untitled clip",[Flip.blank()]),"Blank clip created");
$("sample").onclick=()=>replace(emberMoth(),"Sample loaded");
$("open").onclick=()=>{$("file").click()};
$("file").onchange=async e=>{
  const file=e.target.files[0];e.target.value="";if(!file) return;
  try{if(file.size>2000000)throw Error("Project exceeds 2 MB.");
    const p=Flip.validate(JSON.parse(await file.text()));await replace(p,"Opened "+file.name);
  }catch(error){status(error instanceof SyntaxError?"Invalid JSON. Choose a Flip Register project.":error.message)}
};
function download(blob,file){
  const a=document.createElement("a"),url=URL.createObjectURL(blob);a.href=url;a.download=file;
  document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
}
$("save").onclick=()=>{
  finishStroke();download(new Blob([JSON.stringify(project)],{type:"application/json"}),safeName()+".flip.json");
  savedProject=JSON.stringify(project);dirty=false;status("Project file saved");
};
$("export").onclick=async()=>{
  const b=$("export");b.disabled=true;finishStroke();
  try{const name=safeName(),snapshot=Flip.validate(project);
    download(await AtlasCodec.bundle(snapshot),name+"-atlas.zip");status("Exported atlas.png and timing.json");
  }catch(error){status("Export failed: "+error.message)}finally{b.disabled=false}
};
render();
