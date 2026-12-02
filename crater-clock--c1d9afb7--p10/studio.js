"use strict";
const T = window.Terrain;
const $ = id => document.getElementById(id);
const print = $("print"), ctx = print.getContext("2d");
const W = print.width, H = print.height, N = 680;
const disc = {x: W * 0.565, y: H * 0.473, r: H * 0.411};
const radii = [0, 0.025, 0.063, 0.118];
const bounds = (v,lo,hi) => Number.isFinite(v) && v >= lo && v <= hi;
const integer = (v,lo,hi) => Number.isInteger(v) && bounds(v,lo,hi);
const number = n => String(n).padStart(2,"0");
const roman = ["I","II","III"];
const key = "lithic-crater-clock-v1";
const cache = {};
let state, ground, field, paper, pending = 0, dirty = true, aim = {x:0.5,y:0.5};
function validate(s) {
  if (!s || s.format !== "crater-clock" || s.version !== 1 ||
    !integer(s.edition,0,2) || !integer(s.seed,0,99999999) || !integer(s.size,1,3) ||
    !integer(s.age,0,100) || !integer(s.azimuth,0,359) ||
    !Array.isArray(s.impacts) || s.impacts.length > 400) throw Error("Invalid plate settings");
  for (const e of s.impacts) {
    if (!e || !bounds(e.x,0,1) || !bounds(e.y,0,1) || Math.hypot(e.x-0.5,e.y-0.5)>0.500001 ||
      !bounds(e.r,0.002,0.14) || !bounds(e.age,0,1) || !integer(e.key,0,99999999))
      throw Error("Invalid impact in plate");
  }
  return {format:s.format,version:s.version,edition:s.edition,seed:s.seed,age:s.age,
    azimuth:s.azimuth,size:s.size,impacts:s.impacts.map(({x,y,r,age,key})=>({x,y,r,age,key}))};
}
function message(content){$("status").textContent = content;}
function persist(){
  cache[state.edition] = state;
  try {localStorage.setItem(key,JSON.stringify({active:state.edition,cache}));}
  catch {message("Local storage unavailable. Save the plate to keep it.");}
}
function rgb(c){return "rgb("+c.join(",")+")";}
function makeCanvas(width,height) {
  const c = document.createElement("canvas"); c.width = width; c.height = height; return c;
}
function makePaper() {
  const c = makeCanvas(W,H), g = c.getContext("2d"), pixels = g.createImageData(W,H);
  const tint = T.editions[state.edition].ground;
  for(let y=0;y<H;y++) for(let x=0;x<W;x++){
    const k=(y*W+x)*4, grain=(T.hash(x,y,state.seed)-0.5)*7;
    for(let ch=0;ch<3;ch++) pixels.data[k+ch]=tint[ch]+grain;
    pixels.data[k+3]=255;
  }
  g.putImageData(pixels,0,0);
  return c;
}
function rasterCanvas(f,s,raw=false){
  const c=makeCanvas(f.n,f.n), g=c.getContext("2d");
  g.putImageData(new ImageData(T.raster(f,s,raw),f.n,f.n),0,0);
  return c;
}
function cross(x,y){
  ctx.beginPath();ctx.moveTo(x-7,y);ctx.lineTo(x+7,y);ctx.moveTo(x,y-7);ctx.lineTo(x,y+7);ctx.stroke();
}
function draw(){
  pending=0;
  if(dirty){field=T.build(ground,state);dirty=false;}
  const e=T.editions[state.edition];
  ctx.drawImage(paper,0,0);
  ctx.drawImage(rasterCanvas(field,state),disc.x-disc.r,disc.y-disc.r,2*disc.r,2*disc.r);
  ctx.fillStyle="#242821";ctx.strokeStyle="#242821";ctx.lineWidth=1.25;
  ctx.font='600 16px "Courier New",monospace';ctx.letterSpacing="2px";
  ctx.fillText("PL. "+number(state.edition+1),W*.045,H*.092);
  ctx.letterSpacing="0px";
  cross(W*.951,H*.084);cross(W*.951,H*.916);
  const baseline=H*.51, x0=W*.046, width=W*.131, row=Math.floor(N/2);
  ctx.globalAlpha=.55;ctx.beginPath();ctx.moveTo(x0,baseline);ctx.lineTo(x0+width,baseline);ctx.stroke();ctx.globalAlpha=1;
  ctx.beginPath();
  for(let i=0;i<width;i++){const px=Math.round(i/(width-1)*(N-1));
    const yy=baseline-field.h[row*N+px]*450;i?ctx.lineTo(x0+i,yy):ctx.moveTo(x0,yy);}
  ctx.stroke();ctx.font='13px "Courier New",monospace';ctx.fillText("A — A′",x0,baseline+25);
  ctx.font='italic 65px Georgia,"Times New Roman",serif';ctx.fillText(e.name,W*.044,H*.913);
  ctx.font='13px "Courier New",monospace';ctx.letterSpacing="1.15px";
  ctx.fillText("IMPACT STUDY "+roman[state.edition]+"   /   SEED "+state.seed,W*.047,H*.952);
  ctx.save();ctx.translate(W*.955,H*.58);ctx.rotate(-Math.PI/2);
  ctx.fillText("AZ "+String(state.azimuth).padStart(3,"0")+"°  /  AGE "+number(state.age),0,0);
  ctx.restore();ctx.letterSpacing="0px";
  print.dataset.render = [state.seed,state.age,state.azimuth,state.impacts.length].join("-");
}
function requestDraw(rebuild=false){
  dirty=dirty||rebuild;
  if(!pending)pending=requestAnimationFrame(draw);
}
function update(){
  $("plateIndex").textContent="PL. "+number(state.edition+1)+"  /  "+state.impacts.length+" impacts";
  $("age").value=state.age;$("ageOut").textContent=state.age+"%";
  $("azimuth").value=state.azimuth;$("lightOut").textContent=String(state.azimuth).padStart(3,"0")+"°";
  $("age").style.setProperty("--fill",state.age+"%");
  $("azimuth").style.setProperty("--fill",state.azimuth/359*100+"%");
  $("dial").style.setProperty("--angle",state.azimuth+"deg");
  $("seed").value=state.seed;$("undo").disabled=!state.impacts.length;
  document.querySelectorAll("[data-size]").forEach(b=>b.setAttribute("aria-pressed",String(+b.dataset.size===state.size)));
  document.querySelectorAll("[data-edition]").forEach(b=>b.setAttribute("aria-pressed",String(+b.dataset.edition===state.edition)));
}
function activate(s) {
  state=s;ground=T.makeGround(N,state.seed);paper=makePaper();$("aim").hidden=true;
  aim={x:.5,y:.5};update();requestDraw(true);persist();
}
function editionButtons(){
  T.editions.forEach((e,index)=>{
    const button=document.createElement("button");button.className="edition";button.dataset.edition=index;
    const swatch=makeCanvas(82,60), g=swatch.getContext("2d"), s=T.makeComposition(index);
    const f=T.build(T.makeGround(80,s.seed),s);g.fillStyle=rgb(e.ground);g.fillRect(0,0,82,60);
    g.drawImage(rasterCanvas(f,s),18,3,53,53);
    button.append(swatch,document.createTextNode(e.name));
    button.addEventListener("click",()=>{if(index===state.edition)return;activate(cache[index]||T.makeComposition(index));message(e.name+" opened");});
    $("editions").append(button);
  });
}
function aimAt(x,y){
  aim={x,y};const px=disc.x-disc.r+x*2*disc.r,py=disc.y-disc.r+y*2*disc.r;
  const ring=$("aim"), diameter=4*disc.r*radii[state.size]/W*100;
  ring.style.left=px/W*100+"%";ring.style.top=py/H*100+"%";ring.style.width=diameter+"%";ring.style.aspectRatio="1";ring.hidden=false;
}
function point(evt){
  const rect=print.getBoundingClientRect();
  const x=((evt.clientX-rect.left)/rect.width*W-disc.x+disc.r)/(2*disc.r);
  const y=((evt.clientY-rect.top)/rect.height*H-disc.y+disc.r)/(2*disc.r);
  return Math.hypot(x-.5,y-.5)<=.5 ? {x,y}:null;
}
function addImpact(x,y){
  if(state.impacts.length>=400){message("Plate holds 400 impacts. Lift an impact to add another.");return;}
  const salt=Math.round(x*10000)+Math.round(y*10000)*17+state.impacts.length;
  const random=T.rng(state.seed+salt);
  state.impacts.push({x,y,r:radii[state.size],age:0,key:Math.floor(random()*100000000)});
  update();requestDraw(true);persist();message("Impact placed · "+state.impacts.length+" in this plate");
}
print.addEventListener("pointermove",e=>{const p=point(e);if(p&&e.pointerType!=="touch")aimAt(p.x,p.y);else $("aim").hidden=true;});
print.addEventListener("pointerleave",()=>{$("aim").hidden=true;});
print.addEventListener("click",e=>{if(!e.detail)return;const p=point(e);if(p)addImpact(p.x,p.y);else message("Place an impact inside the disc.");});
print.addEventListener("keydown",e=>{
  if(e.key==="Enter"||e.key===" "){e.preventDefault();addImpact(aim.x,aim.y);aimAt(aim.x,aim.y);return;}
  const step=e.shiftKey?.06:.02;
  const moves={ArrowUp:[0,-step],ArrowDown:[0,step],ArrowLeft:[-step,0],ArrowRight:[step,0]};
  const d=moves[e.key];if(!d)return;e.preventDefault();
  let x=aim.x+d[0]-.5,y=aim.y+d[1]-.5;
  const radius=Math.hypot(x,y);if(radius>.49){x*=.49/radius;y*=.49/radius;}aimAt(.5+x,.5+y);
});
print.addEventListener("focus",()=>{if(print.matches(":focus-visible"))aimAt(aim.x,aim.y);});
print.addEventListener("blur",()=>{$("aim").hidden=true;});
$("sizes").addEventListener("click",e=>{const b=e.target.closest("[data-size]");if(!b)return;state.size=+b.dataset.size;update();persist();});
for(const id of ["age","azimuth"])$(id).addEventListener("input",()=>{state[id]=+$(id).value;update();requestDraw(id==="age");persist();});
$("undo").addEventListener("click",()=>{if(!state.impacts.length)return;state.impacts.pop();update();requestDraw(true);persist();message("Last impact lifted");});
$("seedForm").addEventListener("submit",e=>{e.preventDefault();const seed=Number($("seed").value);if(!integer(seed,0,99999999))return;
  if(!window.confirm("Rebuild this edition from seed "+seed+"? This replaces its current impacts. Save the current plate first to keep a copy."))return;
  activate(T.makeComposition(state.edition,seed));message("Plate rebuilt from seed "+seed);});
function download(blob,ext){
  const url=URL.createObjectURL(blob),a=document.createElement("a");
  a.href=url;a.download="crater-clock-"+(state.edition+1)+"-"+state.seed+"-"+ext;
  document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),2500);
}
$("save").addEventListener("click",()=>{download(new Blob([JSON.stringify(state,null,2)],{type:"application/json"}),"plate.json");message("Editable plate saved");});
$("open").addEventListener("click",()=>$("file").click());
$("file").addEventListener("change",async e=>{
  const f=e.target.files[0];if(!f)return;
  try{if(f.size>180000)throw Error("File exceeds 180 KB");const s=validate(JSON.parse(await f.text()));activate(s);message("Editable plate opened");}
  catch(err){message("Could not open plate · "+(err instanceof SyntaxError?"invalid JSON":err.message));}
  e.target.value="";
});
$("export").addEventListener("click",()=>{
  if(pending){cancelAnimationFrame(pending);draw();}
  const height=$("exportType").value==="height",image=height?rasterCanvas(field,state,true):print;
  image.toBlob(blob=>{if(!blob){message("PNG export failed");return;}download(blob,height?"height.png":"print.png");message(height?"Height map exported · 680 × 680":"Relief print exported · 1200 × 750");},"image/png");
});
editionButtons();
let active=0;
try {const saved=JSON.parse(localStorage.getItem(key));if(saved && integer(saved.active,0,2)){
  for(const [i,s] of Object.entries(saved.cache)){const v=validate(s);if(String(v.edition)===i)cache[i]=v;}
  active=saved.active;}}catch{/* Inaccessible storage or incompatible drafts fall back to the authored first edition. */}
activate(cache[active]||T.makeComposition(active));
