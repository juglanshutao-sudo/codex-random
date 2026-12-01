"use strict";
const w = globalThis.Wheel;
const byId = id => document.getElementById(id);
const nums = ["I","II","III","IV","V","VI"];
let edition;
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
    input.type="radio"; input.name="act"; input.value=value; input.checked=edition.spec.act===value;
    input.addEventListener("change",()=>{
      apply({...edition.spec,act:value},true,false);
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
function apply(raw,updateURL,syncControls=true) {
  const fresh=w.compose(raw);
  const endOnly=edition && edition.spec.seed===fresh.spec.seed && edition.spec.motif===fresh.spec.motif &&
    edition.spec.act!==fresh.spec.act;
  edition=fresh;
  if(syncControls){byId("seed").value=fresh.spec.seed;byId("motif").value=fresh.spec.motif;}
  byId("title").textContent=fresh.title;
  byId("edition").textContent="谱本 "+fresh.spec.v;
  byId("folio").textContent="种子「"+fresh.spec.seed+"」　/　"+w.labels[fresh.spec.motif];
  byId("colophon").textContent="重读此卷　"+receipt(fresh);
  if(endOnly){
    byId("beat6").querySelector("p").textContent=fresh.passages[5].text;
    document.querySelectorAll("[name=act]").forEach(el=>el.checked=el.value===fresh.spec.act);
  }else{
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
  if(updateURL) history.replaceState(null,"","#"+w.bookmark(fresh.spec));
}
function restore() {
  try{ apply(location.hash ? w.parseBookmark(location.hash) : w.defaults,false);notice(""); }
  catch(e){apply(w.defaults,false);notice(e.message+" 已展示初始卷。");}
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
byId("jump").addEventListener("click",e=>{e.preventDefault();byId("hinge").querySelector("input:checked").focus();});
byId("save").addEventListener("click",()=>{
  const txt=["停渡簿 · "+edition.title,...edition.passages.map((p,i)=>(i+1)+"  "+p.heading+"\n"+p.text),"重读书签  "+w.bookmark(edition.spec)].join("\n\n")+"\n";
  const a=make("a"), url=URL.createObjectURL(new Blob([txt],{type:"text/plain;charset=utf-8"}));
  a.href=url;a.download="停渡簿-"+edition.title+".txt";document.body.append(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),1000);notice("本卷文本已生成。");
});
byId("print").addEventListener("click",()=>window.print());
window.addEventListener("hashchange",restore);
restore();
