"use strict";
let revision=null;
const $=id=>document.getElementById(id);
let deck=Proof.sample(),active=0,left=2,right=0,feature=deck.layers[1].key;
let notice=msg=>$("status").textContent=msg;
const f=n=>(Math.round(n*100)/100).toString();
const item=(value,title,selected)=>`<option value="${esc(value)}" ${selected?"selected":""}>${esc(title)}</option>`;
const num=(id,name,val,min,max,step="any")=>`<label>${name}<input id="${id}" type="number" min="${min}" max="${max}" step="${step}" required value="${esc(val)}"></label>`;
const txt=(id,name,val)=>`<label>${name}<input id="${id}" maxlength="90" required value="${esc(val)}"></label>`;
const cardLabel=i=>String(i+1).padStart(2,"0")+" · "+deck.cards[i].name;
function err(e){notice("未更改工程 · "+e.message)}
function install(next,reset=false,selection=active,compare=false){
  Proof.check(next);revision=compare?Proof.compareEdit(deck,next):null;deck=next;active=selection;
  if(reset){active=0;left=0;right=Math.min(1,deck.cards.length-1);feature=deck.layers[0].key}
  if(active>=deck.cards.length)active=deck.cards.length-1;
  if(left>=deck.cards.length)left=0;
  if(right>=deck.cards.length||right===left)right=left===0?Math.min(1,deck.cards.length-1):0;
  if(!deck.layers.some(l=>l.key===feature))feature=deck.layers[0].key;
  render();
}
function render(){
  $("title").textContent=deck.title;
  $("deck").innerHTML=deck.cards.map((c,i)=>`<button class="card" data-index="${i}" aria-pressed="${i===active}">${Artwork.svg(deck,c)}<span>${esc(cardLabel(i))}</span></button>`).join("");
  const pairs=Proof.report(deck),bad=pairs.filter(p=>p.bad);
  $("summary").textContent=`${deck.cards.length} 张牌 · ${pairs.length} 个有向接缝 · ${bad.length} 个需校对`;
  $("pA").innerHTML=deck.cards.map((c,i)=>item(i,cardLabel(i),i===left)).join("");
  $("pB").innerHTML=deck.cards.map((c,i)=>i===left?"":item(i,cardLabel(i),i===right)).join("");
  showPair();edit();settings();showRevision();
}
$("deck").onclick=e=>{const btn=e.target.closest("[data-index]");if(btn){active=+btn.dataset.index;render()}};
function showPair(){
  if(deck.cards.length<2){$("witness").innerHTML="";$("result").textContent="加入第二张卡后可比较接缝。";return}
  const p=Proof.compare(deck,left,right);
  const rows=[...p.rows].sort((a,b)=>Proof.severity(b,deck)-Proof.severity(a,deck));
  const r=rows[0],a=deck.cards[left],b=deck.cards[right];
  const y=r.missing?deck.height/2:(a.lines[r.key].right+b.lines[r.key].left)/2;
  const da=r.da??0,db=r.db??0,W=deck.width;
  $("witness").innerHTML=`<svg viewBox="-18 ${y-9} 36 18" role="img" aria-label="左右两张卡在最差裁偏处的局部放大"><svg x="-18" y="-3" width="18" height="${deck.height+6}" viewBox="${W+da-18} -3 18 ${deck.height+6}">${Artwork.graphic(deck,a,true)}</svg><svg x="0" y="-3" width="18" height="${deck.height+6}" viewBox="${db} -3 18 ${deck.height+6}">${Artwork.graphic(deck,b,true)}</svg><path d="M0 -3v${deck.height+6}" stroke="#663b2c" stroke-width=".18" stroke-dasharray=".8 .5"/></svg>`;
  $("result").innerHTML=`<p class="hint">裁缝局部放大 · 左右刀位 ${f(da)} / ${f(db)} mm · 虚线为标注轮廓</p>`+rows.map(l=>`<div class="measure ${l.bad?"bad":""}"><b>${esc(deck.layers.find(x=>x.key===l.key).label)}</b>　${l.missing?"缺少轮廓标注":`最差 ${f(l.gap)} mm　·　标称 ${f(l.nominal)} mm　·　切向差 ${f(l.angle)}°`}　${l.bad?"需校对":"合格"}</div>`).join("");
}
$("pA").onchange=e=>{left=+e.target.value;if(left===right)right=left===0?1:0;render()};
$("pB").onchange=e=>{right=+e.target.value;showPair()};
$("worst").onclick=()=>{
  const pairs=Proof.report(deck);if(!pairs.length)return notice("至少需要两张卡");
  const score=p=>Math.max(...p.rows.map(r=>Proof.severity(r,deck)));
  const best=pairs.reduce((a,b)=>score(b)>score(a)?b:a);left=best.ai;right=best.bi;render();
};
function showRevision(){
  const el=$("revision");
  el.hidden=!revision;
  if(!revision){el.replaceChildren();return}
  el.innerHTML='<h3>修改前后校样</h3><p id="revisionCounts"></p>';
  $("revisionCounts").textContent=`需校对接缝 ${revision.before_failed} → ${revision.after_failed} / ${revision.pairs}，${revision.changes.length} 个轮廓读数有变化。`;
  if(!revision.changes.length)return;
  el.insertAdjacentHTML("beforeend",'<label>查看变动 <select id="changedPair"></select></label><div id="readings"></div><button id="changeExport">下载本次对照 JSON</button>');
  const picker=$("changedPair");
  picker.innerHTML=revision.changes.map((c,i)=>item(i,`${c.ai+1} ${c.left} → ${c.bi+1} ${c.right} / ${c.layer}`,i===0)).join("");
  function readings(){
    const c=revision.changes[+picker.value];
    const states=[["修正前",c.prior,revision.before_limits],["修正后",c.current,revision.after_limits]];
    const extent=Math.max(.01,...states.flatMap(([,r,lim])=>[r.gap??0,lim.tolerance]))*1.12;
    $("readings").innerHTML=states.map(([name,r,lim])=>{
      const status=r.missing?"缺少标注":r.bad?"需校对":"合格";
      const threshold=100*lim.tolerance/extent;
      const band=r.missing?"":`<div class="gapbar" aria-hidden="true"><i style="width:${100*r.gap/extent}%"></i><b style="left:${threshold}%"></b></div>`;
      return `<div class="reading ${r.bad?"issue":""}"><strong>${name} · ${status}</strong>${band}<span>${r.missing?"":`标称 ${f(r.nominal)} mm，最差 ${f(r.gap)} mm，切向差 ${f(r.angle)}°`}</span><small>裁偏 ±${f(lim.cut)} mm · 错位上限 ${f(lim.tolerance)} mm · 角度上限 ${f(lim.angle)}°</small></div>`;
    }).join("");
  }
  picker.onchange=readings;readings();
  $("changeExport").onclick=()=>download(JSON.stringify(revision,null,2),deck.title+"-revision.json","application/json");
}
function edit(){
  const c=deck.cards[active],v=c.lines[feature],l=deck.layers.find(l=>l.key===feature);
  $("edit").innerHTML=`<div class="inputs">${txt("cardName","牌名",c.name)}<label>图景<select id="motif">${["灯塔","柏树","帆船","岸屋","风车","芦苇","无"].map((m,i)=>item(i,m,i===c.motif)).join("")}</select></label><label>编辑轮廓<select id="feature">${deck.layers.map(l=>item(l.key,l.label,l.key===feature)).join("")}</select></label><label>轮廓状态<select id="present">${item(1,"已标注",!!v)}${item(0,"缺失",!v)}</select></label></div>`+
    (v?`<div class="inputs">${num("le","左端高度 mm",f(v.left),0,deck.height)}${num("ri","右端高度 mm",f(v.right),0,deck.height)}${num("ls","左切向 dy/dx",f(v.ls),-3,3)}${num("rs","右切向 dy/dx",f(v.rs),-3,3)}${num("mid","中央高度 mm",f(v.mid),0,deck.height)}</div>`:"")+
    `<details><summary>在牌面上定位轮廓</summary><p class="hint">点击靠左、中央或靠右的三分之一区域，设定对应高度。可用上方数值框精确输入。</p><div id="drawpane">${Artwork.svg(deck,c,true)}</div></details><div class="rowactions"><button class="primary">应用修改</button><button type="button" id="attach">导入扫描图</button>${c.scan?'<button type="button" id="detach">移除扫描图</button>':""}<button type="button" id="remove">移除本牌</button></div><p class="hint">高度从上边缘向下量。扫描图覆盖整张含 3 mm 出血的画面，轮廓须手工标注。</p>`;
  $("drawpane").onclick=e=>{
    if(!v)return notice("请先标注此轮廓");
    const rect=$("drawpane").querySelector("svg").getBoundingClientRect();
    const x=(e.clientX-rect.left)/rect.width,y=(e.clientY-rect.top)/rect.height;
    const field=x<1/3?"le":x>2/3?"ri":"mid";
    $(field).value=f(Math.max(0,Math.min(deck.height,y*deck.height)));$("edit").requestSubmit();
  };
  $("feature").onchange=e=>{feature=e.target.value;edit();settings()};
  $("present").onchange=e=>{
    const next=structuredClone(deck), lines=next.cards[active].lines;
    if(e.target.value==="0")delete lines[feature];
    else lines[feature]={left:l.base,right:l.base,ls:0,rs:0,mid:l.base};
    install(next,false,active,true);
  };
  $("attach").onclick=()=>{$("scanFile").value="";$("scanFile").click()};
  if(c.scan)$("detach").onclick=()=>{c.scan="";render()};
  $("remove").onclick=()=>{if(deck.cards.length===1)return notice("至少保留一张牌");if(confirm("从本工程移除 "+c.name+"？")){deck.cards.splice(active,1);install(deck)}};
}
$("edit").onsubmit=e=>{
  e.preventDefault();const copy=structuredClone(deck),c=copy.cards[active];
  c.name=$("cardName").value.trim();c.motif=+$("motif").value;
  if(c.lines[feature])c.lines[feature]={left:$("le").valueAsNumber,right:$("ri").valueAsNumber,ls:$("ls").valueAsNumber,rs:$("rs").valueAsNumber,mid:$("mid").valueAsNumber};
  try{install(copy,false,active,true);notice("已更新 "+c.name)}catch(e){err(e)}
};
$("scanFile").onchange=async e=>{
  const file=e.target.files[0],target=deck.cards[active];if(!file)return;
  try{
    if(!["image/jpeg","image/png"].includes(file.type)||file.size>3e6)throw Error("请选择 3 MB 以内的 PNG 或 JPEG");
    const result=await new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(r.result);r.onerror=()=>reject(Error("文件无法读取"));r.readAsDataURL(file)});
    const im=new Image();im.src=result;await im.decode();target.scan=result;render();notice("已嵌入扫描图，请核对标注")
  }catch(ex){err(ex)}
};
function settings(){
  const l=deck.layers.find(l=>l.key===feature);
  $("settings").innerHTML=`<div class="inputs">${txt("deckName","工程名",deck.title)}${num("width","牌宽 mm",deck.width,30,95)}${num("height","牌高 mm",deck.height,35,115)}${num("cut","每侧裁偏 ±mm",deck.cut,0,2)}${num("tol","容许错位 mm",deck.tolerance,0,10)}${num("angle","容许切向差 °",deck.angle,0,180)}${txt("layerName","当前轮廓名",l.label)}${num("layerBase","空白稿参考高度 mm",l.base,0,deck.height)}<label>轮廓色<input id="color" type="color" value="${l.color}"></label></div><button>应用牌组设置</button>`;
}
$("settings").onsubmit=e=>{
  e.preventDefault();const d=structuredClone(deck);d.title=$("deckName").value.trim();
  for(const [k,id] of Object.entries({width:"width",height:"height",cut:"cut",tolerance:"tol",angle:"angle"}))d[k]=$(id).valueAsNumber;
  const l=d.layers.find(l=>l.key===feature);l.label=$("layerName").value.trim();l.base=$("layerBase").valueAsNumber;l.color=$("color").value;
  try{install(d,false,active,true);notice("已更新尺寸与容差")}catch(ex){err(ex)}
};
$("layerAdd").onclick=()=>{if(deck.layers.length>=8)return notice("最多八条轮廓");const d=structuredClone(deck);let i=1;while(d.layers.some(l=>l.key==="line"+i))i++;
  const l={key:"line"+i,label:"新轮廓 "+i,color:"#c0ad83",base:d.height*.8};d.layers.push(l);for(const c of d.cards)c.lines[l.key]={left:l.base,right:l.base,mid:l.base,ls:0,rs:0};feature=l.key;install(d)};
$("add").onclick=()=>{
  if(deck.cards.length>=48)return notice("最多 48 张牌");
  const next={...deck,cards:[...deck.cards,Proof.card("新景 "+(deck.cards.length+1),deck.layers)]};
  try{install(next,false,next.cards.length-1)}catch(ex){err(ex)}
};
$("shuffle").onclick=()=>{revision=null;const tracked=[deck.cards[active],deck.cards[left],deck.cards[right]];for(let i=deck.cards.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[deck.cards[i],deck.cards[j]]=[deck.cards[j],deck.cards[i]]}
  [active,left,right]=tracked.map(c=>deck.cards.indexOf(c));render()};
$("fresh").onclick=()=>{if(confirm("以空白牌组替换编辑区？请先保存现有工程。")){const d=Proof.sample();d.title="未命名牌组";d.cards=[Proof.card("第一景",d.layers)];install(d,true);notice("已新建工程")}};
function download(data,name,mime){const url=URL.createObjectURL(new Blob([data],{type:mime})),a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),30000)}
$("save").onclick=()=>{download(JSON.stringify(deck,null,2),deck.title+".json","application/json");notice("已导出工程")};
$("open").onclick=()=>{$("file").value="";$("file").click()};
$("file").onchange=async e=>{try{const file=e.target.files[0];if(!file)return;const {deck:d,restored}=Proof.loadSaved(JSON.parse(await file.text()));await Promise.all(d.cards.filter(c=>c.scan).map(async c=>{const im=new Image();im.src=c.scan;await im.decode()}));install(d,true);notice("已打开 "+d.title+(restored?" · 已恢复 "+restored+" 条旧版空白轮廓":""))}catch(ex){err(ex)}};
$("csv").onclick=()=>{const field=x=>'"'+String(x).replace(/"/g,'""')+'"';const rows=[["left_index","left_name","right_index","right_name","layer","nominal_mm","worst_mm","angle_deg","left_offset_mm","right_offset_mm","status"]];
  for(const p of Proof.report(deck))for(const r of p.rows)rows.push([p.ai+1,deck.cards[p.ai].name,p.bi+1,deck.cards[p.bi].name,r.key,r.nominal,r.gap,r.angle,r.da,r.db,r.missing?"missing":r.bad?"repair":"pass"].map(x=>x??""));download(rows.map(row=>row.map(field).join(",")).join("\r\n"),deck.title+"-seams.csv","text/csv;charset=utf-8")};
function printSheets(blank=false){
  const d=deck,w=d.width,h=d.height,dx=w+12,dy=h+17;
  const cols=Math.max(1,Math.floor(194/dx)),rows=Math.max(1,Math.floor(251/dy)),per=cols*rows,output=[];
  const text=(x,y,s,size=3)=>`<text x="${x}" y="${y}" font-size="${size}" fill="#273932" font-family="sans-serif">${esc(s)}</text>`;
  for(let first=0;first<d.cards.length;first+=per){
    let content=text(10,12,d.title+(blank?" · 空白画稿":" · 裁切印版"),5)+text(10,18,`100% 实际大小　 ${w} × ${h} mm　 出血 3 mm`);
    d.cards.slice(first,first+per).forEach((c,n)=>{
      const x=10+(n%cols)*dx+4,y=27+Math.floor(n/cols)*dy;
      const marks=[[0,0,-1,-1],[w,0,1,-1],[0,h,-1,1],[w,h,1,1]].map(([u,v,s,t])=>`M${u+s*3.2} ${v}h${s*1.6}M${u} ${v+t*3.2}v${t*1.6}`).join(" ");
      let art=Artwork.graphic(d,c);
      if(blank){art=`<rect x="-3" y="-3" width="${w+6}" height="${h+6}" fill="#fff"/>`+d.layers.map(l=>`<path d="M-3 ${l.base}h6 M${w-3} ${l.base}h6" stroke="${l.color}" stroke-width=".4"/>`).join("")}
      content+=`<g transform="translate(${x} ${y})"><svg x="-3" y="-3" width="${w+6}" height="${h+6}" viewBox="-3 -3 ${w+6} ${h+6}">${art}</svg><path d="${marks}" fill="none" stroke="#171d18" stroke-width=".16"/>${text(0,h+7,cardLabel(first+n))}</g>`;
    });
    content+=text(10,282,"校准尺 50 mm")+text(175,285,`${first/per+1} / ${Math.ceil(d.cards.length/per)}`)+ '<path d="M10 284v3m0-1.5h50m0-1.5v3" fill="none" stroke="#131913" stroke-width=".25"/>';
    output.push(`<svg class="sheet" xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">${content}</svg>`);
  }
  $("printArea").innerHTML=output.join("");
}
$("print").onclick=()=>{printSheets();window.print()};
$("blank").onclick=()=>{printSheets(true);window.print()};
window.addEventListener("beforeprint",()=>{if(!$("printArea").childElementCount)printSheets()});
window.addEventListener("afterprint",()=>{$("printArea").innerHTML=""});
render();
