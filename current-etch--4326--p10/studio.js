"use strict";
const $=id=>document.getElementById(id);
const storeKey="current-etch.v1";
let state=Etch.initial, svg="", lines;
let boot="版号与参数自动保存在本机。";
try {
  const saved=localStorage.getItem(storeKey);
  if(saved) state=Etch.edition(JSON.parse(saved));
} catch {boot="本机记录无法读取，已打开初始版。";}
function show(next,message) {
  const s=Etch.edition(next);
  if(!lines || s.seed!==state.seed || s.field!==state.field || s.spacing!==state.spacing)
    lines=Etch.generate(s);
  state=s;svg=Plate.render(s,lines);$("print").innerHTML=svg;
  $("seed").value=String(s.seed).padStart(4,"0");
  $("spacing").value=s.spacing;$("gap").textContent=s.spacing+" 单位";
  $("caption").textContent=Etch.fields[s.field]+" · "+String(s.seed).padStart(4,"0")+" 版 · "+lines.length+" 条流线";
  document.querySelectorAll("[data-field],[data-ink]").forEach(btn=>{
    const key=btn.dataset.field?"field":"ink";btn.setAttribute("aria-pressed",String(btn.dataset[key]===s[key]));
  });
  try {localStorage.setItem(storeKey,JSON.stringify(s));} catch {message+=" 本机存储不可用，可导出保存。";}
  $("feedback").textContent=message;
}
show(state,boot);
document.querySelectorAll("[data-field],[data-ink]").forEach(btn=>btn.onclick=()=>{
  show({...state,...btn.dataset},"已更新印版。");
});
$("spacing").oninput=e=>show({...state,spacing:Number(e.target.value)},"线距已更新。");
$("seedForm").onsubmit=e=>{
  e.preventDefault();show({...state,seed:Number($("seed").value)},"已按版号重印。");
};
$("prev").onclick=()=>show({...state,seed:(state.seed+999999)%1000000},"已切换上一版。");
$("next").onclick=()=>show({...state,seed:(state.seed+1)%1000000},"已切换下一版。");
$("surprise").onclick=()=>show({...state,seed:crypto.getRandomValues(new Uint32Array(1))[0]%1000000},"已抽取新版号。");
function download(contents,suffix) {
  const a=document.createElement("a"),url=URL.createObjectURL(new Blob([contents],{type:"image/svg+xml"}));
  a.href=url;a.download="current-etch-"+state.field+"-"+state.seed+suffix+".svg";a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1500);
}
$("save").onclick=()=>{
  download(svg,"");$("feedback").textContent="已导出含版号与参数的 SVG。";
};
$("plot").onclick=()=>{
  const job=Plot.plan(lines);
  download(Plot.render(state,job),"-pens");
  $("feedback").textContent="已分为两笔。预计抬笔空程从 "+(job.before/1000).toFixed(2)+" m 减至 "+(job.after/1000).toFixed(2)+" m。";
};
$("open").onclick=()=>$("file").click();
$("file").onchange=async e=>{
  const file=e.target.files[0]; if(!file) return;
  try {
    if(file.size>8*1024*1024) throw new Error();
    const doc=new DOMParser().parseFromString(await file.text(),"image/svg+xml");
    if(doc.querySelector("parsererror") || doc.documentElement.namespaceURI!=="http://www.w3.org/2000/svg" || doc.documentElement.localName!=="svg") throw new Error();
    const meta=doc.querySelector("metadata#current-etch-edition");
    if(!meta) throw new Error();
    show(Etch.edition(JSON.parse(meta.textContent)),"已从 SVG 参数重建印版。");
  } catch {$("feedback").textContent="无法打开。请选择本工作台导出的 SVG，当前印版已保留。";}
  e.target.value="";
};
