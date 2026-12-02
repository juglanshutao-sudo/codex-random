"use strict";
const $=id=>document.getElementById(id);
const presets={lantern:Taper.example,drum:{version:1,name:"Studio drum",stations:[[0,80],[118,80]],tab:8}};
let state, selected=0, view="silhouette", dirty=false;
const msg=s=>{$("status").textContent=s;};
function saveFile(name, data, type) {
  const a=document.createElement("a"), url=URL.createObjectURL(new Blob([data],{type}));
  a.href=url; a.download=name; a.click(); setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function profileDrawing() {
  const {stations}=state.profile, total=stations.at(-1)[0], largest=Math.max(...stations.map(r=>r[1]));
  const scale=Math.min(215/largest,208/total), center=350, top=49+(208-total*scale)/2;
  const yz=z=>top+z*scale, rad=r=>r*scale, ry=r=>Math.min(rad(r)*.22,26);
  const colors=["#ddc7a8","#ceb797","#e6d4bb","#cab29b"];
  let shapes="",labels="";
  stations.slice(1).forEach(([z1,r1],i)=>{
    const [z0,r0]=stations[i], y0=yz(z0), y1=yz(z1), w0=rad(r0),w1=rad(r1);
    const edge='M '+(center-w0)+' '+y0+' A '+w0+' '+ry(r0)+' 0 0 0 '+(center+w0)+' '+y0+
      ' L '+(center+w1)+' '+y1+' A '+w1+' '+ry(r1)+' 0 0 1 '+(center-w1)+' '+y1+' Z';
    shapes+='<path d="'+edge+'" fill="'+colors[i%colors.length]+'" stroke="#51483d" stroke-width="1.45"/>';
    for(let j=1;j<40;j++) {
      const theta=j*Math.PI/40, x=Math.cos(theta), y=Math.sin(theta);
      shapes+='<path d="M '+(center+w0*x)+' '+(y0+ry(r0)*y)+' L '+(center+w1*x)+' '+(y1+ry(r1)*y)+'" stroke="#725b43" opacity="'+(.12+.28*Math.abs(x))+'" stroke-width=".8"/>';
    }
    if (i===selected) {
      const x=center+(w0+w1)/2, y=(y0+y1)/2;
      labels+='<path d="M '+(x-2)+' '+y+' H 598" fill="none" stroke="#843a42" stroke-dasharray="3 3"/><circle cx="'+x+'" cy="'+y+'" r="3" fill="#843a42"/><text x="603" y="'+(y+4)+'">B'+String(i+1).padStart(2,"0")+'</text>';
    }
  });
  const r=stations[0][1], w=rad(r);
  shapes+='<ellipse cx="'+center+'" cy="'+top+'" rx="'+w+'" ry="'+ry(r)+'" fill="#8d7861" stroke="#51483d" stroke-width="1.5"/>';
  labels+='<path d="M 94 '+top+' V '+yz(total)+' M 89 '+top+' h 10 M 89 '+yz(total)+' h 10" fill="none" stroke="#843a42"/><text x="84" y="'+((top+yz(total))/2+4)+'" text-anchor="end">'+total+' mm</text>';
  return '<svg class="sil" viewBox="0 0 700 320" role="img" aria-label="Assembled shade with highlighted band '+(selected+1)+'"><g>'+shapes+'</g><g font-family="monospace" font-size="13" fill="#73333d">'+labels+'</g></svg>';
}
function draw() {
  $("silhouette").setAttribute("aria-pressed",view==="silhouette");$("pattern").setAttribute("aria-pressed",view==="pattern");
  $("drawing").innerHTML=view==="silhouette"?profileDrawing():Taper.sheet(state,selected).replace("<svg ","<svg class=\"proof\" ");
  const b=state.bands[selected]; $("details").textContent=b.kind+" · "+b.copies+" copies";
}
function render(result) {
  state=result;selected=Math.min(selected,state.bands.length-1);const p=state.profile;
  $("title").textContent=p.name;
  $("band").replaceChildren(...state.bands.map((_,i)=>new Option("B"+String(i+1).padStart(2,"0"),i)));
  $("band").value=selected;
  $("rows").innerHTML=state.bands.map((b,i)=>'<tr><td>B'+String(i+1).padStart(2,"0")+'</td><td>'+b.kind+'</td><td>'+b.r0+' mm</td><td>'+b.r1+' mm</td><td>'+b.slant.toFixed(1)+' mm</td><td>× '+b.copies+'</td></tr>').join("");
  $("notes").replaceChildren(...Taper.schedule(state).split("\n").filter(l=>/^\d\. /.test(l)).map(l=>{const e=document.createElement("li");e.textContent=l.slice(3);return e;}));
  draw();
}
function setDirty(value) {
  dirty=value;
  ["save","svg","print","gauges","download-notes"].forEach(id=>$(id).disabled=value);
}
function install(input) {
  const result=Taper.develop(input),p=result.profile;
  $("name").value=p.name;$("stations").value=p.stations.map(([h,r])=>String(h).padEnd(10)+r).join("\n");$("tab").value=p.tab;
  selected=0;render(result);setDirty(false);
}
function persist() {
  try {localStorage.setItem("taper-atelier-v1",JSON.stringify(state.profile));}
  catch {msg("Pattern developed. Save a profile to keep a copy.");}
}
$("editor").oninput=()=>{setDirty(true);msg("Develop the edited profile to update the drawing and exports.");};
$("editor").onsubmit=e=>{
  e.preventDefault();
  try {
    const stations=$("stations").value.trim().split(/\n/).map(line=>{
      const cells=line.includes(",") ? line.split(",").map(s=>s.trim()) : line.trim().split(/\s+/);
      return cells.map(cell=>cell.length ? Number(cell) : NaN);
    });
    render(Taper.develop({version:1,name:$("name").value,stations,tab:$("tab").valueAsNumber}));setDirty(false);
    msg("Pattern developed · "+state.bands.length*state.copies+" sheets in the print set.");persist();
  }catch(err){msg(err.message);}
};
$("preset").onchange=e=>{if(e.target.value){install(presets[e.target.value]);msg("Example loaded.");persist();}e.target.value="";};
$("band").onchange=e=>{selected=Number(e.target.value);draw();};
for (const id of ["silhouette","pattern"]) $(id).onclick=()=>{view=id;draw();};
$("open").onclick=()=>$("file").click();
$("file").onchange=async e=>{try{const file=e.target.files[0];if(!file)return;if(file.size>20000)throw Error("Choose a profile smaller than 20 KB.");install(JSON.parse(await file.text()));msg("Profile reopened.");persist();}catch(err){msg("Could not open the profile. "+err.message);}finally{e.target.value="";}};
$("save").onclick=()=>saveFile("shade-profile.json",JSON.stringify(state.profile,null,2)+"\n","application/json");
$("svg").onclick=()=>saveFile("band-"+(selected+1)+".svg",Taper.sheet(state,selected),"image/svg+xml");
$("download-notes").onclick=()=>saveFile("assembly.md",Taper.schedule(state),"text/markdown");
let printKind="panels";
function preparePrint(){
  if(dirty)return;
  const pages=printKind==="gauges" ? Array(Taper.fitGauges(state).copies).fill(Taper.gaugeSheet(state))
    : state.bands.flatMap((_,i)=>Array.from({length:state.copies},()=>Taper.sheet(state,i)));
  $("print-pages").innerHTML=pages.join("");
}
window.addEventListener("beforeprint",preparePrint);
window.addEventListener("afterprint",()=>{$("print-pages").replaceChildren();printKind="panels";});
$("print").onclick=()=>{printKind="panels";preparePrint();window.print();};
$("gauges").onclick=()=>{printKind="gauges";preparePrint();window.print();};
try{const prior=localStorage.getItem("taper-atelier-v1");install(prior?JSON.parse(prior):Taper.example);}
catch{install(Taper.example);}
