"use strict";
const {Field,plates,pixels,W,H}=Morphotype;
const el=id=>document.getElementById(id);
const canvas=el("print"),ctx=canvas.getContext("2d");
let field=new Field().start(), tool="reagent", dirty=false, running=false;
let beforeStroke=null;
let last=0, pointer=null, pending=null, point=[W>>1,H>>1];
function say(text){el("message").textContent=text;}
function draw(scale=3){
  if(canvas.width!==W*scale){canvas.width=W*scale;canvas.height=H*scale;}
  ctx.putImageData(new ImageData(pixels(field,scale),W*scale,H*scale),0,0);
  el("age").textContent=field.age.toLocaleString("en-US");
}
function play(value){
  running=value;
  el("run").textContent=value?"Ⅱ  Pause":"▶︎  Run";
  el("motion").textContent=value?"Running":"Paused";
  el("step").disabled=value;
}
function tick(time){
  if(running&&time-last>=52){
    field.grow(5);dirty=true;draw(2);last=time;
  }
  requestAnimationFrame(tick);
}
function update(){
  const p=plates[field.plate];
  el("number").textContent=String(field.plate+1).padStart(2,"0");
  el("title").textContent=p.name;el("inkname").textContent=p.ink;
  el("ink").style.background='linear-gradient(90deg,rgb('+p.colors[3]+') 50%,rgb('+p.colors[5]+') 50%)';
  el("seed").value=field.seed;clearSeedError();
  for(const name of ["feed","kill"]){el(name).value=field[name];el(name+"val").textContent=field[name].toFixed(4);}
  for(const b of el("samples").children)b.setAttribute("aria-pressed",String(+b.dataset.id===field.plate));
  play(false);draw();
}
function ask(action){
  if(!dirty){action();return;}
  play(false); pending=action;el("confirm").showModal();
}
el("confirm").onclose=()=>{
  const action=pending;pending=null;
  if(el("confirm").returnValue==="yes")action();
};
function setPlate(index,seed,feed=plates[index].feed,kill=plates[index].kill){
  clearUndo();field=new Field(index,seed);field.feed=feed;field.kill=kill;field.start();dirty=false;update();say("");
  if(matchMedia("(max-width:650px)").matches){
    el("title").focus({preventScroll:true});
    document.querySelector(".work").scrollIntoView({block:"start"});
  }
}
for(const [i,p] of plates.entries()){
  const button=document.createElement("button");button.dataset.id=i;
  const img=document.createElement("img");img.src="plates/"+i+".png";img.alt="";
  button.append(img,document.createTextNode(p.name));
  button.title="Open "+p.name;button.onclick=()=>ask(()=>setPlate(i,p.seed));el("samples").append(button);
}
function clearSeedError(){el("seederror").textContent="";el("seed").removeAttribute("aria-invalid");}
el("seed").oninput=clearSeedError;
el("restart").onclick=()=>{
  const n=el("seed").valueAsNumber;
  if(!Number.isInteger(n)||n<0||n>4294967295){el("seederror").textContent="Enter a whole seed between 0 and 4294967295.";el("seed").setAttribute("aria-invalid","true");el("seed").focus();return;}
  ask(()=>setPlate(field.plate,n,field.feed,field.kill));
};
el("run").onclick=()=>{play(!running);if(!running)draw();};
el("step").onclick=()=>{field.grow();dirty=true;draw();};
for(const name of ["feed","kill"])el(name).oninput=()=>{
  field[name]=Number(el(name).value);el(name+"val").textContent=field[name].toFixed(4);dirty=true;
};
const tips={reagent:"Drag on the print to add reagent. Run the field to develop the marks.",
  barrier:"Draw a barrier to stop diffusion across it. Erase a gap to let the reaction through.",
  erase:"Drag to clear reagent and open passages in a barrier."};
for(const b of el("tools").children)b.onclick=()=>{
  tool=b.dataset.tool;el("hint").textContent=tips[tool];say("");
  for(const other of el("tools").children)other.setAttribute("aria-pressed",String(other===b));
};
el("size").oninput=()=>{el("sizeval").textContent=el("size").value+" cells";};
function position(event){
  const r=canvas.getBoundingClientRect();
  return [Math.max(0,Math.min(W-1,(event.clientX-r.left)/r.width*W)),
          Math.max(0,Math.min(H-1,(event.clientY-r.top)/r.height*H))];
}
function showCursor(pos){
  const c=el("cursor"),r=Number(el("size").value);
  Object.assign(c.style,{display:"block",left:pos[0]*100/W+"%",top:pos[1]*100/H+"%",
    width:r*200/W+"%",height:r*200/H+"%"});
}
function prepareStroke(){
  beforeStroke={u:field.u.slice(),v:field.v.slice(),wall:field.wall.slice(),
    feed:field.feed,kill:field.kill,age:field.age};
  el("rewind").disabled=false;
}
function clearUndo(){beforeStroke=null;el("rewind").disabled=true;}
el("rewind").onclick=()=>{
  if(!beforeStroke)return;
  const s=beforeStroke;
  field.u.set(s.u);field.v.set(s.v);field.wall.set(s.wall);field.neighbours();
  field.feed=s.feed;field.kill=s.kill;field.age=s.age;dirty=true;
  clearUndo();update();say("Rewound the field and its settings to just before your last stroke.");
};
function paint(start,end){
  const r=Number(el("size").value),dx=end[0]-start[0],dy=end[1]-start[1];
  const count=Math.max(1,Math.ceil(Math.hypot(dx,dy)/Math.max(.75,r*.6)));
  for(let i=1;i<=count;i++)field.brush(start[0]+dx*i/count,start[1]+dy*i/count,r,tool);
  dirty=true;draw(running?2:3);
}
canvas.onpointerdown=e=>{
  if(pointer!==null||e.button!==0)return;
  canvas.focus({preventScroll:true});canvas.setPointerCapture(e.pointerId);
  pointer=e.pointerId;point=position(e);prepareStroke();paint(point,point);showCursor(point);
};
canvas.onpointermove=e=>{
  if(pointer!==null&&e.pointerId!==pointer)return;
  const next=position(e);if(pointer!==null)paint(point,next);point=next;showCursor(point);
};
canvas.onlostpointercapture=()=>{pointer=null;el("cursor").style.display="none";};
canvas.onpointerleave=()=>{if(pointer===null)el("cursor").style.display="none";};
canvas.onblur=()=>{el("cursor").style.display="none";};
canvas.onfocus=()=>showCursor(point);
canvas.onkeydown=e=>{
  const moves={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
  if(e.key===" "){e.preventDefault();prepareStroke();paint(point,point);showCursor(point);}
  else if(moves[e.key]){
    e.preventDefault();const [dx,dy]=moves[e.key],n=e.shiftKey?8:1;
    point=[Math.max(0,Math.min(W-1,point[0]+n*dx)),Math.max(0,Math.min(H-1,point[1]+n*dy))];showCursor(point);
  }
};
function download(blob,name){
  const url=URL.createObjectURL(blob),a=document.createElement("a");
  a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);
}
function filename(){return plates[field.plate].name.toLowerCase().replaceAll(" ","-")+"-"+field.seed+"-"+field.age;}
el("save").onclick=()=>{
  const data=JSON.stringify(field.save());download(new Blob([data],{type:"application/json"}),filename()+".morph.json");
  dirty=false;say("Field saved with its current cells, barriers and settings.");
};
el("export").onclick=()=>{
  const c=document.createElement("canvas"),scale=5;c.width=W*scale;c.height=H*scale;
  c.getContext("2d").putImageData(new ImageData(pixels(field,scale),c.width,c.height),0,0);
  const name=filename()+".png";c.toBlob(blob=>{if(blob){download(blob,name);say("Print exported at 1120 × 720 pixels.");}else say("The browser could not export this print.");});
};
el("open").onclick=()=>el("file").click();
el("file").onchange=async e=>{
  const file=e.target.files[0];e.target.value="";if(!file)return;
  try{
    if(file.size>3000000)throw Error("Field file exceeds 3 MB.");
    const restored=Field.open(JSON.parse(await file.text()));
    ask(()=>{clearUndo();field=restored;dirty=false;update();say("Field opened. Run or step to continue.");});
  }catch(err){say("Could not open field. "+err.message);}
};
update();requestAnimationFrame(tick);
