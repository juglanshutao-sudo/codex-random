const $ = id => document.getElementById(id);
const svgNS = "http://www.w3.org/2000/svg";
const defaults = {width:11,angle:-34,ending:"both"};
let doc, active = 0, selected = 0, mode = "view", gesture = null, history = [], timer, revision = 0;
const stroke = () => doc.strokes[active] || defaults;
const clone = obj => JSON.parse(JSON.stringify(obj));
const message = text => { $("status").textContent = text; };
const setChoices = (el, options) => el.replaceChildren(...options.map(([val, name]) => new Option(name, val)));

async function request(endpoint, source) {
  const res = await fetch("/" + endpoint,{method:"POST", headers:{"Content-Type":"application/json"},body:JSON.stringify(source)});
  if (!res.ok) throw Error(await res.text());
  return endpoint === "outline" ? res.json() : res.blob();
}
function remember() {
  history.push({doc:clone(doc),active,selected});
  if (history.length > 35) history.shift();
  $("undo").disabled = false;
}
function saveLocal() {
  try { localStorage.setItem("nib-foundry-v1", JSON.stringify(doc)); }
  catch { message("Browser storage unavailable. Save source to keep your work."); }
}
function svgNode(tag, attributes) {
  const el = document.createElementNS(svgNS,tag);
  Object.entries(attributes).forEach(([k,v]) => el.setAttribute(k,v));
  return el;
}
function nodes() {
  $("nodes").replaceChildren();
  const enabled = mode === "edit" && doc.strokes.length;
  $("pointPanel").hidden = !enabled;
  if (!enabled) return;
  const n = stroke().points.length;
  selected = Math.max(0,Math.min(selected,n-1));
  $("node").max = n; $("node").value = selected+1;
  ["pointX","pointY"].forEach((id,d) => {
    $(id).max = doc.size[d]; $(id).value = stroke().points[selected][d];
  });
  $("drop").disabled = n<2;
  const pts = stroke().points;
  $("nodes").append(svgNode("polyline",{points:pts.map(p=>p.join(",")).join(" "),fill:"none",stroke:"#b2472b","stroke-width":".6"}));
  const radius = Math.min(...doc.size)*.009;
  pts.forEach(([cx,cy],i) => {
    const circle = svgNode("circle",{cx,cy,r:radius*(i===selected?1.45:1),fill:i===selected?"#b2472b":"#f8f4e5",stroke:"#ac4128","stroke-width":1,"data-index":i});
    $("nodes").append(circle);
  });
}
function controls() {
  const s = stroke(), has = doc.strokes.length > 0;
  $("heading").textContent = doc.title;
  $("title").value = doc.title;
  $("color").value = doc.ink;
  $("stage").setAttribute("viewBox","0 0 "+doc.size.join(" "));
  $("ink").setAttribute("fill",doc.ink);
  $("dims").textContent = doc.size.join(" × ");
  $("plate").textContent = doc.strokes.length + (doc.strokes.length === 1 ? " STROKE" : " STROKES");
  setChoices($("stroke"), has ? doc.strokes.map((s,i)=>[i,s.name]) : [[0,"Next stroke"]]);
  $("stroke").value = active;
  $("stroke").disabled = !has;
  $("name").disabled = $("remove").disabled = !has;
  $("name").value = s.name || "";
  for (const p of ["width","angle","ending"]) $(p).value = s[p];
  $("widthOut").textContent = s.width + " u";
  $("angleOut").textContent = s.angle + "°";
  $("tip").setAttribute("transform","rotate("+s.angle+")");
  $("undo").disabled = !history.length;
  $("export").disabled = $("proof").disabled = !has;
  nodes();
}
function refresh() {
  const version = ++revision;
  clearTimeout(timer);
  controls();
  message("Setting ink…");
  timer = setTimeout(async () => {
    try {
      const result = await request("outline",doc);
      if (version !== revision) return;
      $("ink").setAttribute("d",result.path);
      message(result.area.toLocaleString()+" u² ink");
      saveLocal();
    } catch (e) { if (version === revision) message(e.message); }
  },24);
}
function setMode(next) {
  mode = next;
  for (const m of ["view","edit","draw"]) $(m).setAttribute("aria-pressed",String(m===mode));
  $("stage").classList.toggle("interactive",mode !== "view");
  $("help").textContent = {view:"Choose Edit nodes to move a point, or draw a new stroke.",edit:"Drag a node or set its coordinates in the inspector.",draw:"Drag on the sheet to draw. Tap once for a nib impression."}[mode];
  nodes();
}
function changeDoc(next) {
  if (doc) remember();
  doc = next; active = 0; selected = 0;
  setMode(doc.strokes.length ? "view":"draw"); refresh();
}
function undo() {
  if (!history.length) return;
  ({doc,active,selected} = history.pop());
  refresh();
}
$("undo").onclick = undo;
$("new").onclick = () => changeDoc({version:1,title:"Untitled",ink:"#22281f",size:[338,180],strokes:[]});
$("stroke").onchange = e => { active=Number(e.target.value);selected=0;controls(); };
for (const id of ["view","edit","draw"]) $(id).onclick = () => setMode(id);
for (const id of ["width","angle"]) {
  $(id).onpointerdown = () => remember();
  $(id).onkeydown = e => {if (["ArrowLeft","ArrowRight","ArrowUp","ArrowDown","Home","End"].includes(e.key)) remember();};
  $(id).oninput = () => { stroke()[id]=Number($(id).value);refresh(); };
}
$("ending").onchange = () => {remember();stroke().ending=$("ending").value;refresh();};
$("color").onchange = () => {remember();doc.ink=$("color").value;refresh();};
for (const [id,get,key] of [["name",stroke,"name"],["title",()=>doc,"title"]]) {
  $(id).onchange = () => {
    remember();get()[key] = $(id).value.trim() || (id==="title"?"Untitled":"Stroke");refresh();
  };
}
$("remove").onclick = () => {remember();doc.strokes.splice(active,1); active=Math.max(0,active-1);refresh();};
$("node").onchange = e => { selected = Math.round(Number(e.target.value)||1)-1;nodes(); };
for (const [axis,id] of ["pointX","pointY"].entries()) {
  $(id).onchange = () => {
    const value = $(id).valueAsNumber;
    if (!Number.isFinite(value) || value < 0 || value > doc.size[axis]) {
      nodes();message("Coordinate must be on the sheet");return;
    }
    remember();stroke().points[selected][axis] = Math.round(value*1e6)/1e6;refresh();
  };
}
$("insert").onclick = () => {
  if (doc.strokes.reduce((n,s)=>n+s.points.length,0)>=4000) {message("Point limit reached");return;}
  const pts=stroke().points, a=pts[selected], b=pts[selected+1];
  const midpoint = b ? a.map((v,i)=>Math.round((v+b[i])*500000)/1e6)
                     : [a[0]+(a[0]+1<=doc.size[0]?1:-1),a[1]];
  remember();pts.splice(++selected,0,midpoint);refresh();
};
$("drop").onclick = () => {
  if (stroke().points.length < 2) return;
  remember();stroke().points.splice(selected,1);selected=Math.max(0,selected-1);refresh();
};
function position(e) {
  let p = new DOMPoint(e.clientX,e.clientY).matrixTransform($("stage").getScreenCTM().inverse());
  return [p.x,p.y].map((v,i)=>Math.round(100*Math.min(Math.max(0,v),doc.size[i]))/100);
}
$("stage").onpointerdown = e => {
  if (gesture || e.button!==0) return;
  const p=position(e);
  if (mode==="draw") {
    if (doc.strokes.length>=128 || doc.strokes.reduce((n,s)=>n+s.points.length,0)>=4000) {message("Stroke or point limit reached");return;}
    gesture={points:[p],id:e.pointerId};
  } else if (mode==="edit" && e.target.dataset.index !== undefined) {
    selected=Number(e.target.dataset.index);
    gesture={index:selected,id:e.pointerId,start:clone(stroke().points[selected]),moved:false};
    nodes();
  } else return;
  $("stage").setPointerCapture(e.pointerId);
};
$("stage").onpointermove = e => {
  if (!gesture || e.pointerId!==gesture.id) return;
  const p = position(e);
  if (gesture.points) {
    const last = gesture.points.at(-1);
    if (Math.hypot(p[0]-last[0],p[1]-last[1])<Math.min(...doc.size)*.006) return;
    if (gesture.points.length+doc.strokes.reduce((n,s)=>n+s.points.length,0)>=4000) return;
    gesture.points.push(p);
    $("gesture").setAttribute("points",gesture.points.map(v=>v.join(",")).join(" "));
  } else {
    if (!gesture.moved) { remember();gesture.moved=true; }
    stroke().points[gesture.index]=p;refresh();
  }
};
$("stage").onpointerup = e => {
  if (!gesture || e.pointerId!==gesture.id) return;
  if (gesture.points) {
    const {width,angle,ending} = stroke();
    remember();
    doc.strokes.push({name:"Stroke "+(doc.strokes.length+1),width,angle,ending,points:gesture.points});
    active=doc.strokes.length-1;
  } else if (gesture.moved) {
    stroke().points[gesture.index] = position(e);
  }
  gesture=null;$("gesture").removeAttribute("points");refresh();
};
$("stage").onpointercancel = () => {
  if (gesture && !gesture.points) { stroke().points[gesture.index]=gesture.start;refresh(); }
  gesture=null;$("gesture").removeAttribute("points");
};
function download(blob,ext) {
  const a=document.createElement("a");
  a.href=URL.createObjectURL(blob);
  a.download=(doc.title.replace(/[^\p{L}\p{N}._-]+/gu,"-")||"impression")+ext;
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
$("save").onclick = () => download(new Blob([JSON.stringify(doc,null,2)],{type:"application/json"}),".nib.json");
for (const [id,endpoint,suffix] of [["export","artwork",".svg"],["proof","proof","-proof.svg"]]) {
  $(id).onclick=async()=>{try{download(await request(endpoint,doc),suffix);}catch(e){message(e.message);}};
}
$("open").onclick = () => $("file").click();
$("file").onchange = async e => {
  const file = e.target.files[0];
  if (!file) return;
  try {
    if (file.size>300000) throw Error("Source exceeds 300 KB");
    const next=JSON.parse(await file.text());
    await request("outline",next);changeDoc(next);
  } catch(e) {message("Open failed · "+e.message);}
  e.target.value="";
};
async function boot() {
  try {
    const saved=localStorage.getItem("nib-foundry-v1");
    if (saved) {
      const candidate=JSON.parse(saved);await request("outline",candidate);changeDoc(candidate);return;
    }
  } catch {}
  changeDoc(await (await fetch("/folio.json")).json());
}
boot().catch(e=>message(e.message));
