"use strict";
const w = globalThis.Wheel;
const byId = id => document.getElementById(id);
const nums = ["I","II","III","IV","V","VI"];
let edition;
let decided = false;
function setLocation() {
  const params=new URLSearchParams(w.bookmark(edition.spec));
  if(!decided) params.set("act","choose");
  history.replaceState(null,"","#"+params.toString());
}
function notice(s) { byId("status").textContent=s; }
function make(tag, text) {
  const el=document.createElement(tag);
  if (text !== undefined) el.textContent=text;
  return el;
}
function receipt(r) { return "种子「"+r.spec.seed+"」　·　"+w.labels[r.spec.motif]+"　·　"+w.choices[r.spec.act]+"　·　谱本 "+r.spec.v; }
function hinge() {
  const fs=make("fieldset"); fs.id="hinge";
  fs.append(make("legend","末班开出去，你把它放在哪里？"));
  for (const [value, name] of Object.entries(w.choices)) {
    const label=make("label"), input=make("input");
    input.type="radio"; input.name="act"; input.value=value; input.checked=decided && edition.spec.act===value;
    input.addEventListener("change",()=>{
      apply({...edition.spec,act:value},true,false,true);
      notice("已排印所选的封底。");
    });
    label.append(input,document.createTextNode(name)); fs.append(label);
  }
  return fs;
}
function scene(canvas,seed) {
  const g=canvas.getContext("2d");
  if(!g)return;
  const W=canvas.width,H=canvas.height;
  g.clearRect(0,0,W,H);
  let n=w.hash(seed) || 1;
  function unit(){ n=(Math.imul(n,1664525)+1013904223)>>>0;return n/4294967296; }
  function line(x,y,x2,y2,ink,width=2){g.beginPath();g.strokeStyle=ink;g.lineWidth=width;g.moveTo(x,y);g.lineTo(x2,y2);g.stroke();}
  function shape(points,ink){g.beginPath();points.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.closePath();g.fillStyle=ink;g.fill();}
  const pale="#d6d8ba",water="#71968a",dark="#163d3e";
  // Cut marks in the current. Unprinted paper between them describes reflections.
  for(let y=100;y<H;y+=9){for(let x=-30;x<W;x+=55+unit()*38){line(x,y,x+5+unit()*42,y-unit()*3,water,1+unit()*2);}}
  for(let i=0;i<48;i++){const x=i*16;line(x,102,x+15,100-unit()*6,pale,1.3);}
  const x=150+unit()*110,y=123;
  shape([[x,y],[x+265,y],[x+241,y+20],[x+74,y+26],[x+24,y+19]],pale);
  shape([[x+57,y-2],[x+70,y-25],[x+186,y-25],[x+215,y-2]],pale);
  for(let i=0;i<6;i++){g.fillStyle=dark;g.fillRect(x+80+i*19,y-20,12,13);}
  line(x+52,y-26,x+196,y-26,pale,4);line(x+131,y-26,x+129,y-51,pale,3);
  for(let i=0;i<6;i++)line(x+38+i*31,y+7,x+59+i*31,y+6,dark,2);
  for(let i=0;i<6;i++)line(x+50+i*14,y+38+i*5,x+220-i*13,y+38+i*5,pale,1);
  shape([[0,180],[79,170],[138,172],[125,180],[0,202]],pale);
  for(const [px,py] of [[13,176],[67,169],[104,169]]){line(px,py+4,px,py+53,pale,5);line(px+4,py+13,px+24,py+1,pale,2);}
}
function apply(raw,updateURL,syncControls=true,hasDecision=false) {
  const fresh=w.compose(raw);
  const sameReading=edition && edition.spec.seed===fresh.spec.seed && edition.spec.motif===fresh.spec.motif;
  edition=fresh;
  decided=hasDecision;
  if(syncControls){byId("seed").value=fresh.spec.seed;byId("motif").value=fresh.spec.motif;}
  byId("title").textContent=fresh.title;
  byId("edition").textContent="谱本 "+fresh.spec.v;
  byId("folio").textContent="种子「"+fresh.spec.seed+"」　/　"+w.labels[fresh.spec.motif];
  byId("colophon").textContent=decided ? "重读此卷　"+receipt(fresh) : "待封底　读完第五章，请决定物件的去向。";
  byId("print").disabled=!decided;
  byId("save").disabled=!decided;
  if(!sameReading){
    const pages=byId("pages");pages.replaceChildren();
    fresh.passages.forEach((p,i)=>{
      const block=make("section"), title=make("h3");
      block.className="beat";block.id="beat"+(i+1);
      title.append(make("span",nums[i]),document.createTextNode(p.heading));
      block.append(title,make("p",p.text));pages.append(block);
      if(i===4)pages.append(hinge());
    });
    scene(byId("ferry"),fresh.spec.seed);
  }
  byId("beat6").hidden=!decided;
  byId("beat6").querySelector("p").textContent=decided ? fresh.passages[5].text : "";
  document.querySelectorAll("[name=act]").forEach(el=>el.checked=decided && el.value===fresh.spec.act);
  byId("parallel").hidden=!decided;
  if(!sameReading || !decided)byId("parallel-open").open=false;
  if(decided && byId("parallel-open").open)drawParallel();
  if(updateURL)setLocation();
}
function restore() {
  try{
    if(!location.hash){apply(w.defaults,false);notice("");return;}
    const params=new URLSearchParams(location.hash.slice(1));
    const pending=params.getAll("act").length===1 && params.get("act")==="choose";
    if(pending)params.set("act","cross");
    apply(w.parseBookmark(params.toString()),false,true,!pending);notice("");
  }catch(e){apply(w.defaults,false);notice(e.message+" 已展示初始卷。");}
}
byId("compose").addEventListener("submit",e=>{
  e.preventDefault();
  try{apply({...edition.spec,seed:byId("seed").value,motif:byId("motif").value},true);notice("已排印。地址栏可收藏此卷。");}
  catch(err){notice(err.message);byId("seed").focus();}
});
byId("random").addEventListener("click",()=>{
  const salt=new Uint32Array(1);crypto.getRandomValues(salt);
  apply({...edition.spec,seed:"江记-"+salt[0].toString(36),motif:byId("motif").value},true);notice("已用新种子排印。");
});
byId("jump").addEventListener("click",e=>{e.preventDefault();(byId("hinge").querySelector("input:checked") || byId("hinge").querySelector("input")).focus();});
function download(data,type,filename) {
  const a=make("a"), url=URL.createObjectURL(new Blob([data],{type}));
  a.href=url;a.download=filename;document.body.append(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
byId("save").addEventListener("click",()=>{
  const txt=["停渡簿 · "+edition.title,...edition.passages.map((p,i)=>(i+1)+"  "+p.heading+"\n"+p.text),"重读书签  "+w.bookmark(edition.spec)].join("\n\n")+"\n";
  download(txt,"text/plain;charset=utf-8","停渡簿-"+edition.title+"-"+w.choices[edition.spec.act]+"-"+w.hash(edition.spec.seed).toString(36)+".txt");
  notice("本卷文本已生成。");
});
function splitEndings() {
  const versions=["keep","cross"].map(act=>w.compose({...edition.spec,act}));
  const endings=versions.map(r=>r.passages[5].text.match(/[^。！？]+[。！？]?/gu));
  const [left,right]=endings;
  let pre=0,post=0;
  while(pre<Math.min(left.length,right.length) && left[pre]===right[pre])pre++;
  while(post<Math.min(left.length,right.length)-pre && left.at(-1-post)===right.at(-1-post))post++;
  return {versions,before:left.slice(0,pre).join(""),after:left.slice(left.length-post).join(""),
    differences:endings.map(rows=>rows.slice(pre,rows.length-post).join(""))};
}
function parallelContent(pair) {
  const block=make("div"),columns=make("div");
  columns.className="twin";
  const para=text=>{const p=make("p",text);p.className="common";return p;};
  block.append(para(pair.before));
  pair.versions.forEach((r,i)=>{
    const side=make("section");
    side.append(make("h4",w.choices[r.spec.act]),make("p",pair.differences[i]));
    columns.append(side);
  });
  block.append(columns,para(pair.after));
  return block;
}
function drawParallel() {
  const page=byId("parallel-page");
  page.replaceChildren(parallelContent(splitEndings()));
}
byId("parallel-open").addEventListener("toggle",()=>{
  if(decided && byId("parallel-open").open)drawParallel();
});
byId("save-pair").addEventListener("click",()=>{
  const pair=splitEndings();
  const doc=document.implementation.createHTMLDocument("停渡簿 · "+edition.title+" · 对读本");
  doc.documentElement.lang="zh-CN";
  const charset=make("meta");charset.setAttribute("charset","utf-8");doc.head.prepend(charset);
  const vp=make("meta");vp.name="viewport";vp.content="width=device-width,initial-scale=1";doc.head.append(vp);
  const style=make("style");style.textContent="*{box-sizing:border-box}body{color:#203833;background:#f5f2e7;margin:0 auto;padding:5vw;max-width:840px;font:18px/1.88 'Noto Serif CJK SC',SimSun,serif;overflow-wrap:anywhere}h1{margin:.45em 0 .1em}h2{font-size:1.1em;color:#893a25;margin:1.55em 0 .3em}p{margin:.4em 0}.twin{display:grid;grid-template-columns:1fr 1fr;gap:22px}.twin section{border-top:1px solid}.twin h4{color:#893a25;margin:.6em 0}footer{border-top:1px solid;margin-top:2em;padding-top:.7em;font:12px/1.7 monospace}@media(max-width:540px){.twin{grid-template-columns:1fr}}@media print{body{background:white;padding:0;font-size:10pt}.twin{grid-template-columns:1fr 1fr}h2{break-after:avoid}.twin section{break-inside:avoid}}@page{size:A4;margin:15mm}";
  doc.head.append(style);
  const main=make("main");
  main.append(make("h1","停渡簿 · "+edition.title),make("p","对读本　/　种子「"+edition.spec.seed+"」　/　"+w.labels[edition.spec.motif]));
  edition.passages.slice(0,5).forEach((pass,i)=>main.append(make("h2",nums[i]+"　"+pass.heading),make("p",pass.text)));
  main.append(make("h2","VI　封底"),parallelContent(pair));
  const foot=make("footer");
  pair.versions.forEach(r=>foot.append(make("p",w.choices[r.spec.act]+"　"+w.bookmark(r.spec))));
  main.append(foot);doc.body.append(main);
  download("<!doctype html>\n"+doc.documentElement.outerHTML+"\n","text/html;charset=utf-8","停渡簿-对读-"+w.hash(edition.spec.seed).toString(36)+".html");
  notice("已生成含两种去向和重读书签的独立对读本。");
});
byId("print").addEventListener("click",()=>window.print());
window.addEventListener("hashchange",restore);
restore();
