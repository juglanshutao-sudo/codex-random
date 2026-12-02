"use strict";
const $ = id => document.getElementById(id);
const canvas=$("canvas"), ctx=canvas.getContext("2d");
let project, original, scores, view="original", material="pigment", radius=3, pending=null;
let cursor=null, busy=true, localChanges=false;
let patch=null, marked=false, visited=new Set();
for(const control of document.querySelectorAll("button, select, input[type=range]"))control.disabled=true;
const colors={pigment:"#ec5b30",paper:"#24b5b5"};
const active=()=>project.plates.find(p=>p.id===project.active);
const source=p=>p.image || "/plates/"+p.id;
const sourceTag=p=>p.id==="museum"?"Collection detail":p.image?"Local raster":"Procedural proof";
const notes={
 original:"Brush examples are shown in rust (pigment) and teal (paper).",
 overlay:"Pigment above the threshold is washed in rust. Brush examples remain visible.",
 mask:"White pixels meet the ink threshold. Black pixels are assigned to paper.",
 score:"Lighter pixels have a higher uncalibrated pigment score.",
 uncertainty:"Warm yellow highlights near-equal class scores. Charcoal marks confident decisions."
};
function message(text="",error=false){$("message").textContent=text;$("message").classList.toggle("error",error)}
async function api(path,data){
 const opts=data?{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)}:{};
 const response=await fetch("/api/"+path,opts);
 const result=await response.json();
 if(!response.ok)throw new Error(result.error || "Request failed.");
 return result;
}
function fitIsCurrent(){
 const m=project.model;
 return m && m.mode===$("mode").value && project.plates.every(p=>{
  const s=m.sources.find(x=>x.id===p.id);
  return JSON.stringify(s?.strokes || [])===JSON.stringify(p.strokes);
 });
}
function sync(){
 if(!project)return;
 const p=active(),m=project.model;
 $("plate-title").textContent=p.name;$("source").textContent=sourceTag(p);
 $("dims").textContent=original?original.width+" × "+original.height+" px":"";
 $("stroke-count").textContent=p.strokes.length+(p.strokes.length===1?" stroke":" strokes");
 $("model-status").textContent=m?"Model v"+m.revision+(fitIsCurrent()?" · fitted":" · edits pending"):"Unfitted";
 $("fitted-count").textContent=m?m.counts.reduce((a,b)=>a+b,0)+" labeled px":"";
 $("radius-value").textContent=radius+" px";$("threshold-value").textContent=project.threshold.toFixed(2);
 $("undo").disabled=busy||!p.strokes.length;
 for(const id of ["fit","open","save","blank","upload","mode","threshold","radius","paper","pigment"])$(id).disabled=busy;
 for(const id of ["mask-export","score-export"])$(id).disabled=busy||!m;
 for(const el of document.querySelectorAll("[data-view]")){
  el.disabled=busy||(!m && el.dataset.view!=="original");
  el.setAttribute("aria-pressed",String(el.dataset.view===view));
 }
 $("inspect").disabled=busy||!m;
 for(const id of ["mark-pigment","mark-paper"])$(id).disabled=busy||!patch||marked;
 $("patch-close").disabled=busy;
 for(const el of document.querySelectorAll(".plate"))el.disabled=busy;
 $("pigment").setAttribute("aria-pressed",String(material==="pigment"));
 $("paper").setAttribute("aria-pressed",String(material==="paper"));
 $("viewnote").textContent=notes[view];
}
async function action(fn){
 if(busy)return;
 busy=true;sync();
 try{await fn()}catch(err){message(err.message,true)}
 finally{busy=false;sync();draw()}
}
function imgLoad(src){
 return new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);
  im.onerror=()=>reject(new Error("Could not open the plate raster."));im.src=src});
}
async function loadPlate(next){
 const p=next.plates.find(q=>q.id===next.active);
 const [img,res]=await Promise.all([imgLoad(source(p)),next.model?api("score",{project:next}):null]);
 let nextScores=null;
 if(res){
  const bytes=Uint8Array.from(atob(res.score),ch=>ch.charCodeAt(0));
  const reader=new DataView(bytes.buffer);
  nextScores=Float64Array.from({length:res.width*res.height},(_,i)=>reader.getFloat64(i*8,true));
 }
 const buffer=document.createElement("canvas");buffer.width=img.width;buffer.height=img.height;
 const bctx=buffer.getContext("2d");bctx.drawImage(img,0,0);
 const pixels=bctx.getImageData(0,0,buffer.width,buffer.height);
 resetInspector();project=next;original=pixels;scores=nextScores;pending=null;cursor=null;
 canvas.width=buffer.width;canvas.height=buffer.height;
 canvas.parentElement.style.setProperty("--ratio",buffer.width/buffer.height);
 $("threshold").value=Math.round(project.threshold*100);
 renderShelf();sync();draw();
}
function renderShelf(){
 const holder=$("plates");holder.replaceChildren();
 for(const p of project.plates){
  const b=document.createElement("button");b.className="plate";b.dataset.plate=p.id;
  b.setAttribute("aria-pressed",String(p.id===project.active));
  const i=document.createElement("img");i.src=source(p);i.alt="";
  const s=document.createElement("span");s.className="plate-info";
  const t=document.createElement("b");t.textContent=p.id==="museum"?"Stencil detail":p.name;
  const sub=document.createElement("small");sub.textContent=p.id==="museum"?"The Met · 20.98.1":sourceTag(p);
  s.append(t,sub);b.append(i,s);holder.append(b);
  b.onclick=()=>action(async()=>{await loadPlate({...project,active:p.id});message("Opened "+p.name+".")});
 }
}
function renderStroke(s){
 const pts=s.points;ctx.strokeStyle=ctx.fillStyle=colors[s.label];ctx.lineWidth=2*s.radius+1;
 ctx.lineCap="round";ctx.lineJoin="round";ctx.beginPath();
 pts.forEach(([x,y],i)=>i?ctx.lineTo(x+.5,y+.5):ctx.moveTo(x+.5,y+.5));ctx.stroke();
 const [x,y]=pts[0];ctx.beginPath();ctx.arc(x+.5,y+.5,s.radius+.5,0,Math.PI*2);ctx.fill();
}
function draw(){
 if(!original)return;
 const out=new ImageData(new Uint8ClampedArray(original.data),original.width,original.height);
 if(scores && view!=="original"){
  for(let i=0;i<scores.length;i++){
   const j=i*4,s=scores[i],hit=s>=project.threshold;
   if(view==="overlay" && hit){
    [169,61,35].forEach((c,k)=>out.data[j+k]=.44*out.data[j+k]+.56*c);
   }else if(view==="mask"||view==="score"){
    out.data[j]=out.data[j+1]=out.data[j+2]=view==="mask"?(hit?255:0):255*s;
   }else if(view==="uncertainty"){
    const u=1-Math.abs(2*s-1);
    [215,176,59].forEach((v,k)=>out.data[j+k]=[34,42,35][k]+u*v);
   }
  }
 }
 ctx.putImageData(out,0,0);
 if(view==="original"||view==="overlay"){
  for(const s of active().strokes)renderStroke(s);
  if(pending)renderStroke(pending);
 }
 if(patch){
  const [l,t,r,b]=patch.bounds;
  ctx.lineWidth=3;ctx.strokeStyle="#20261e";ctx.strokeRect(l+.5,t+.5,r-l-1,b-t-1);
  ctx.lineWidth=1;ctx.strokeStyle="#fff1c7";ctx.strokeRect(l+.5,t+.5,r-l-1,b-t-1);
  const [px,py]=patch.point;ctx.fillStyle="#a9381b";ctx.fillRect(px-2,py,5,1);ctx.fillRect(px,py-2,1,5);
 }
 if(cursor && document.activeElement===canvas){
  const [x,y]=cursor;ctx.lineWidth=2;ctx.strokeStyle="#18211d";ctx.beginPath();
  ctx.arc(x+.5,y+.5,radius+2,0,Math.PI*2);ctx.stroke();ctx.lineWidth=1;ctx.strokeStyle="white";ctx.stroke();
 }
}
function resetInspector(){
 patch=null;marked=false;visited=new Set();$("patch-panel").hidden=true;
 $("inspect").textContent="Inspect uncertain patches";$("patch-summary").textContent="";
}
function showPatch(item){
 patch=item;marked=false;
 const [l,t,r,b]=item.bounds,[x,y]=item.point;
 const loupe=$("loupe"),size=96,scale=Math.min(size/(r-l),size/(b-t));
 const w=(r-l)*scale,h=(b-t)*scale,dx=(size-w)/2,dy=(size-h)/2;
 const lc=loupe.getContext("2d");lc.imageSmoothingEnabled=false;
 const src=document.createElement("canvas");src.width=original.width;src.height=original.height;
 src.getContext("2d").putImageData(original,0,0);lc.fillStyle="#d7d3c2";lc.fillRect(0,0,size,size);
 lc.drawImage(src,l,t,r-l,b-t,dx,dy,w,h);
 const cx=dx+(x-l+.5)*scale,cy=dy+(y-t+.5)*scale;
 for(const [col,line] of [["#222",3],["white",1]]){
  lc.strokeStyle=col;lc.lineWidth=line;lc.beginPath();
  for(const [ax,ay,bx,by] of [[-10,0,-3,0],[3,0,10,0],[0,-10,0,-3],[0,3,0,10]]){
   lc.moveTo(cx+ax,cy+ay);lc.lineTo(cx+bx,cy+by);
  }
  lc.stroke();
 }
 $("patch-coordinate").textContent="Original detail · x "+x+", y "+y;
 $("patch-score").textContent="Pigment score "+item.score.toFixed(3)+" · tile uncertainty "+item.mean_uncertainty.toFixed(3);
 $("patch-panel").hidden=false;$("inspect").textContent="Next uncertain patch →";
}
$("inspect").onclick=()=>action(async()=>{
 const res=await api("patches",{project});
 if(!res.regions.length){resetInspector();$("patch-summary").textContent="No unmarked uncertain patches.";return}
 let next=res.regions.find(p=>!visited.has(p.bounds.join(",")));
 if(!next){visited.clear();next=res.regions[0]}
 visited.add(next.bounds.join(","));showPatch(next);
 $("patch-summary").textContent=res.regions.length+" eligible patches";
});
$("patch-close").onclick=()=>{resetInspector();sync();draw()};
for(const label of ["pigment","paper"]){
 $("mark-"+label).onclick=()=>{
  if(!patch||marked||active().strokes.length>=400){message("No mark added. Check the plate stroke limit.",true);return}
  marked=true;material=label;commit({label,radius,points:[patch.point.slice()]});
  $("patch-summary").textContent="Marked "+label+" · refit when ready";
 };
}
function setView(v){view=v;sync();draw()}
for(const b of document.querySelectorAll("[data-view]"))b.onclick=()=>setView(b.dataset.view);
for(const id of ["paper","pigment"])$(id).onclick=()=>{material=id;sync()};
$("radius").oninput=e=>{radius=+e.target.value;sync();draw()};
$("threshold").oninput=e=>{project.threshold=+e.target.value/100;localChanges=true;sync();draw()};
$("mode").onchange=sync;
function point(e){
 const r=canvas.getBoundingClientRect();
 return [Math.max(0,Math.min(canvas.width-1,Math.floor((e.clientX-r.x)*canvas.width/r.width))),
 Math.max(0,Math.min(canvas.height-1,Math.floor((e.clientY-r.y)*canvas.height/r.height)))];
}
function commit(s){
 if(active().strokes.length>=400){message("A plate holds up to 400 strokes.",true);return}
 active().strokes.push(s);localChanges=true;sync();draw();message("Example added. Fit the classifier to apply this edit.");
}
let pointer=null,frame=0;
function scheduleDraw(){if(!frame)frame=requestAnimationFrame(()=>{frame=0;draw()})}
canvas.onpointerdown=e=>{
 if(busy||pointer!==null||e.button!==0)return;
 if(view!=="original" && view!=="overlay")setView("overlay");
 canvas.focus({preventScroll:true});pointer=e.pointerId;canvas.setPointerCapture(pointer);
 cursor=point(e);pending={label:material,radius,points:[cursor]};scheduleDraw();
};
canvas.onpointermove=e=>{
 if(!pending||e.pointerId!==pointer)return;
 const pt=point(e),last=pending.points.at(-1);cursor=pt;
 if(pending.points.length<4096&&(last[0]!==pt[0]||last[1]!==pt[1]))pending.points.push(pt);
 scheduleDraw();
};
canvas.onpointerup=e=>{
 if(e.pointerId!==pointer)return;
 const s=pending;pending=null;pointer=null;commit(s);
};
canvas.onpointercancel=()=>{pointer=null;pending=null;draw()};
canvas.onblur=()=>{cursor=null;draw()};
canvas.onkeydown=e=>{
 if(busy)return;
 if(!cursor)cursor=[Math.floor(canvas.width/2),Math.floor(canvas.height/2)];
 const shifts={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
 if(e.key in shifts){
  e.preventDefault();const d=shifts[e.key],n=e.shiftKey?10:1;
  cursor=[Math.max(0,Math.min(canvas.width-1,cursor[0]+d[0]*n)),Math.max(0,Math.min(canvas.height-1,cursor[1]+d[1]*n))];draw();
 }else if(e.code==="Space"){
  e.preventDefault();if(!["original","overlay"].includes(view))setView("overlay");
  commit({label:material,radius,points:[cursor.slice()]});
 }
};
$("undo").onclick=()=>{active().strokes.pop();localChanges=true;sync();draw();message("Stroke removed. Fit to update the model.")};
$("fit").onclick=()=>action(async()=>{
 message("Fitting labeled pixels…");const model=await api("fit",{project,mode:$("mode").value});
 await loadPlate({...project,model});localChanges=true;setView("overlay");
 message("Fitted model v"+model.revision+" using "+model.sources.length+" plate(s).");
});
function download(url,name){const a=document.createElement("a");a.href=url;a.download=name;a.click()}
function sessionExport(){
 const u=URL.createObjectURL(new Blob([JSON.stringify(project)],{type:"application/json"}));
 download(u,"pigment-session-v"+(project.model?.revision||0)+".json");setTimeout(()=>URL.revokeObjectURL(u),1000);
 localChanges=false;message("Session file prepared.");
}
$("save").onclick=sessionExport;
for(const kind of ["mask","score"])$(kind+"-export").onclick=()=>action(async()=>{
 const x=await api("export",{project,kind});download(x.image,active().id+"-"+kind+".png");
 message((kind==="mask"?"Binary mask":"16-bit pigment score")+" exported for "+active().name+".");
});
$("blank").onclick=()=>action(async()=>{
 if(localChanges && !confirm("Start a blank session and replace unsaved edits?"))return;
 const plates=project.plates.map(p=>({...p,strokes:[]}));
 const next={...project,plates,threshold:.5,model:null};await loadPlate(next);
 setView("original");localChanges=true;message("Blank session. Paint examples of both classes and fit.");
});
$("open").onclick=()=>$("file-session").click();
$("upload").onclick=()=>$("file-image").click();
function bytes64(buffer){
 const a=new Uint8Array(buffer),parts=[];
 for(let i=0;i<a.length;i+=16384)parts.push(String.fromCharCode(...a.subarray(i,i+16384)));
 return btoa(parts.join(""));
}
$("file-image").onchange=e=>{const f=e.target.files[0];e.target.value="";if(f)action(async()=>{
 if(f.size>12000000)throw new Error("Image exceeds 12 MB.");
 const p=await api("upload",{name:f.name,raw:bytes64(await f.arrayBuffer())});
 if(!project.plates.some(q=>q.id===p.id)&&project.plates.length>=12)throw new Error("A session holds 12 plates.");
 const plates=project.plates.some(q=>q.id===p.id)?project.plates:[...project.plates,p];
 await loadPlate({...project,active:p.id,plates});localChanges=true;
 message("Opened "+p.name+" on a "+p.transform.working.join(" × ")+" working grid.");
})};
$("file-session").onchange=e=>{const f=e.target.files[0];e.target.value="";if(f)action(async()=>{
 if(f.size>32000000)throw new Error("Session exceeds 32 MB.");
 const next=JSON.parse(await f.text());await api("validate",{project:next});
 if(localChanges && !confirm("Open this session and replace unsaved edits?"))return;
 await loadPlate({...next,model:next.model??null});$("mode").value=project.model?.mode||"texture";localChanges=false;
 setView("original");message("Restored "+f.name+".");
})};
(async()=>{
 try{const sample=await api("sample");await loadPlate(sample);busy=false;sync();
 message("Museum detail loaded with six example strokes.");}
 catch(err){message(err.message,true)}
})();
