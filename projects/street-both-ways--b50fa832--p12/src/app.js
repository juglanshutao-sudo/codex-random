'use strict';
const story=JSON.parse(document.querySelector('#data').textContent);
const $=sel=>document.querySelector(sel);
const area=$('#reading'), drawer=$('#drawer'), panel=$('#drawerBody');
const key='jiangwan.street.walk.v1', keptKey='jiangwan.street.receipt.v1';
let kept=[], keptProblem='';
let actions=[], live=Street.empty(), cursor=null, saveProblem='', coverReturn=false;
try { const stored=localStorage.getItem(key); if(stored) { actions=Street.parse(stored); live=Street.replay(actions); } }
catch { saveProblem='无法恢复本地脚印。你仍可入街，并在“我的脚印”导出备份。'; }
try {
  const stored=localStorage.getItem(keptKey);
  if (stored) kept=Street.parse(stored);
} catch {
  keptProblem='夹存页暂时无法读取。';
}
function save(){
  try {localStorage.setItem(key,Street.pack(actions)); saveProblem='';}
  catch {saveProblem='此浏览器未能保存脚印。请在“我的脚印”导出备份。';}
}
function note(line) { $('#notice').textContent=line; }
function close(){drawer.close();}
function openPanel(title,markup) {
  drawer.classList.toggle('compare-panel', title==='裁缝铺对读');
  panel.innerHTML='<h2 class="paneltitle" id="panel-title" tabindex="-1">'+title+'</h2>'+markup;
  if(!drawer.open) drawer.showModal();
  drawer.scrollTop=0;
  panel.querySelector('h2').focus({preventScroll:true});
}
function map(s){
  const short=['闸门','匙摊','面馆','石梯','裁缝','网场','相馆','票口','码头'];
  const active=s.stage!=='cover';
  const dots=story.stops.map((v,i)=>{
    const now=active&&s.place===i;
    const word=!s.visited[i]?'未到':s.visited[i]===3?'双向走过':'走过';
    return '<li class="'+(s.visited[i]?'past ':'')+(s.visited[i]===3?'both ':'')+(now?'here':'')+'" '+(now?'aria-current="step"':'')+'><i class="dot" aria-hidden="true"></i><span class="full">'+v[0]+'</span><span class="short">'+short[i]+'</span><span class="sr">，'+word+'</span></li>';
  }).join('');
  return '<section class="map" aria-label="街道九站"><div class="maphead"><b>街口　⇄　码头</b><span>'+(active?'脚印 '+s.visited.filter(Boolean).length+' / 9　·　当前位置 '+story.stops[s.place][0]:'九个地点　·　两种读序')+'</span></div><ol>'+dots+'</ol></section>';
}
const btn=(id,title,style='secondary',disabled=false)=>'<button data-act="'+id+'" class="'+style+'" '+(disabled?'disabled':'')+'>'+title+'</button>';
function art(small=false){
 return '<figure'+(small?' class="cut"':'')+'><img src="'+story.art+'" alt="原创套色版画：夕阳下，轮渡驶过岸边的裁缝铺与系缆桩。"><figcaption><span>江湾 · 最末一班渡船</span><span>PLATE 01 / 01</span></figcaption></figure>';
}
function cover(){
 let entry=live.stage==='cover' ? btn('D','从街口出发 →','primary')+btn('M','← 从码头出发') : btn('resume','回到我的行程 →','primary')+btn('fresh','另起一程');
 return '<section class="cover"><div class="intro"><div class="kicker">双向短篇　/　江湾</div><h1 tabindex="-1"><span>这条街</span><span>可以倒读</span></h1><div class="latin">THE STREET READS BOTH WAYS</div><p class="lede">末班渡船停运那天，女儿提着一袋钥匙去找母亲。沿同一条街往回走，母亲刚刚交出第一把。</p><div class="entry">'+entry+'</div></div>'+art()+'</section>'+map(Street.empty());
}
function narrator(s){return s.dir===1?['女儿 · 小禾','2024 年，停航日','街口 → 码头','顺着她走，找回那把系红绒线的小钥匙。']:['母亲 · 阿梁','1998 年，涨水夜','码头 → 街口','顺着她走，陪一群没有干鞋子穿的人回家。'];}
function rail(n){return '<aside class="rail">'+art(true)+'<h2>'+n[0]+'</h2><p>'+n[1]+'</p><p class="context">'+n[3]+'</p><div class="ticket">'+n[2]+'</div></aside>';}
function read(s,ro){
 const v=story.stops[s.place], n=narrator(s), o=story.objects[s.place], echo=Street.echo(s);
 let object='';
 if(o) object='<section class="object">'+(s.show?'<strong>已翻面 · '+o.name+'</strong><p>'+o[Street.voice(s)]+'</p>':btn('look','翻看'+o.name+'　＋','',ro))+'</section>';
 let next=Street.outside(s)?(s.visited[4]?btn('post','走出街道 · 寄信 →','primary',ro):'<span class="smallnote">这里是街端，掉头可回到街上。</span>'):btn('walk','走向'+story.stops[s.place+s.dir][0]+' '+(s.dir===1?'→':'←'),'primary',ro);
 return '<section class="reader">'+rail(n)+'<article class="reading"><div class="eyebrow">站 '+String(s.place+1).padStart(2,'0')+' / 09　·　'+v[2]+'</div><h1 id="station" tabindex="-1">'+v[0]+'</h1><p class="voice">'+v[s.dir===1?4:5]+'</p><p class="scene">'+v[3]+'</p>'+(echo?'<p class="echo">'+echo+'</p>':'')+object+(s.place===4?'<button data-act="compare" class="compare-link">裁缝铺对读</button>':'')+'<div class="walk">'+next+btn('turn','↶ 原地掉头','secondary',ro)+'</div></article></section>'+map(s);
}
function letter(s,ro) {
 const d=s.dir===1, n=narrator(s), end=s.stage==='ended';
 const sig=d?'小禾':'阿梁';
 let contents=end?'<p class="smallnote">2024 年 · 江湾 · 附图一张</p><blockquote>'+story.outputs[s.ending][d?2:3]+'<br>—— '+sig+'</blockquote><div class="entry">'+btn('record','重读我的脚印','primary',ro)+btn('fresh','从另一端再读','secondary',ro)+btn('compare','裁缝铺对读')+'</div>':
 '<p class="scene">多年后，江湾轮渡停航。母女在码头把三件旧物摆开。选一件拍给对方，让'+sig+'把话写完。</p><div class="post-options">'+Object.entries(story.outputs).map(([id,v])=>'<button data-act="send-'+id+'" '+(ro?'disabled':'')+'><strong>'+v[0]+'</strong><small>'+v[1]+'</small></button>').join('')+'</div>'+btn('back','回到街端','secondary',ro);
 return '<article class="letter"><div class="body"><div class="eyebrow">'+(end?'尾声 / 已署名':'街外 / 落款')+'　·　'+n[0]+'</div><h1 tabindex="-1">'+(end?'寄出'+story.outputs[s.ending][0]:'寄一件旧物')+'</h1>'+contents+'</div></article>'+map(s);
}
function render(focus=false) {
 const replay=cursor!==null, s=replay?Street.replay(actions,cursor):live;
 const preview=replay?'<div class="replaybar"><strong>重读脚印 '+cursor+' / '+actions.length+'</strong>'+btn('prev','上一步','',cursor<=1)+btn('next','下一步','',cursor>=actions.length)+btn('resume','回到最新位置','')+'</div>':'';
 area.innerHTML=preview+((!replay&&coverReturn)||s.stage==='cover'?cover():s.stage==='reading'?read(s,replay):letter(s,replay));
 if(focus){
   if (replay) (area.querySelector('[data-act="next"]:not(:disabled)')||area.querySelector('[data-act="prev"]:not(:disabled)')||area.querySelector('[data-act="resume"]')).focus({preventScroll:true});
   else {const heading=area.querySelector('h1');heading?.focus({preventScroll:true});}
   window.scrollTo(0,0);
 }
}
function start(act){actions=[act]; live=Street.replay(actions); cursor=null; coverReturn=false; save(); render(true); note(saveProblem);}
function act(val) {
 if(val==='record'){footprints();return;}
 if(val==='compare'){comparison();return;}
 if(val==='fresh'){fresh();return;}
 if(val==='resume'){cursor=null;coverReturn=false;render(true);return;}
 if(val==='prev' || val==='next'){if(cursor!==null){cursor=Math.min(actions.length,Math.max(1,cursor+(val==='next'?1:-1)));render(true);}return;}
 if(cursor!==null)return;
 if(val==='D'||val==='M'){start(val);return;}
 if(coverReturn)return;
 try {Street.apply(live,val);actions.push(val);save();render(true);note(saveProblem);}
 catch(e){note(e.message);}
}
function fresh(){
 const reverse=actions[0]==='D'?'M':'D';
 openPanel('另起一程','<p>新行程会换下当前脚印。你可先导出这一程，随时重新打开。</p><div class="panelactions">'+btn('export','导出当前脚印')+btn(reverse,reverse==='M'?'从码头出发':'从街口出发','primary')+btn(reverse==='M'?'D':'M',reverse==='M'?'从街口出发':'从码头出发')+'</div>');
}
function footprints(){
 const summary=saveProblem||'此浏览器自动记住最近一程。导出脚印后，可在别处打开。';
 let steps='';const s=Street.empty();
 actions.forEach((a,i)=>{Street.apply(s,a);const verb=a==='D'||a==='M'?'入街':a==='walk'?'抵达':a==='turn'?'掉头':a==='look'?'翻看'+story.objects[s.place].name:a==='back'?'回到街端':a==='post'?'走出街道':'寄出'+story.outputs[s.ending][0];
 steps+='<li><button data-step="'+(i+1)+'"><small>'+(s.dir===1?'小禾':'阿梁')+'</small>'+String(i+1).padStart(2,'0')+'　'+verb+' · '+story.stops[s.place][0]+'</button></li>';});
 openPanel('我的脚印','<p>'+summary+'</p><div class="panelactions">'+(actions.length?btn('export','导出脚印'):'')+btn('import','打开脚印文件')+btn('compare','裁缝铺对读')+'</div><input id="file" type="file" accept=".json,application/json" hidden>'+(steps?'<p class="smallnote">选任一步重读，当时尚未翻过的旧物也会保持原样。</p><ol class="log">'+steps+'</ol>':'<p>还没有脚印。可从街口或码头出发。</p>'));
}
function visibleWalk() {
  return actions.slice(0, cursor === null ? actions.length : cursor);
}
function visitTitle(visit) {
  return '第 '+visit.step+' 步 · '+(visit.voice==='d'?'小禾 · 2024':'阿梁 · 1998');
}
function readingSlip(visit) {
  const n=narrator({dir:visit.voice==='d'?1:-1});
  const back=visit.opened
    ? '<details><summary>当时翻过的纸背</summary><p>'+story.objects[4][visit.voice]+'</p></details>'
    : '<small>这次停留没有翻看纸背。</small>';
  return '<div class="slip-date">'+n[0]+'　'+n[1]+'</div><p class="slip-echo">'+visit.echo+'</p>'+back;
}
function comparison() {
  const walk=visibleWalk();
  const sides=[{title:'夹存的一程',walk:kept},{title:'手中的一程',walk}];
  const cards=sides.map(({title,walk:record},side)=>{
    const visits=Street.receipts(record);
    const heading='<h3>'+title+'</h3>';
    if (!visits.length) {
      const line=side===0?'还没有夹存。走到铺子后，可把一程的脚印留在这里。':'这段脚印还没到裁缝铺。';
      return '<section class="slip">'+heading+'<p>'+line+'</p></section>';
    }
    const last=visits.length-1;
    const options=visits.map((v,i)=>'<option value="'+i+'" '+(i===last?'selected':'')+'>'+visitTitle(v)+'</option>').join('');
    return '<section class="slip">'+heading+'<label>到铺的脚印 <select aria-label="'+title+'到铺的脚印" data-visit="'+side+'">'+options+
      '</select></label><div data-excerpt="'+side+'">'+readingSlip(visits[last])+'</div></section>';
  });
  const canKeep=Street.receipts(walk).length>0;
  const same=kept.length>0 && Street.pack(kept)===Street.pack(walk);
  const context=same?'两栏是同一段脚印。有过几次停留，就可以选不同的一次。':
    '两栏各从一段脚印里拾起那张纸。选一次到铺的脚步，听她那时候想起了谁。';
  openPanel('裁缝铺对读','<p class="compare-intro">'+context+'</p><div class="shared-bill"><b>玻璃下，同一张收据</b><p>'+story.stops[4][3]+
    '</p></div><div class="slips">'+cards.join('')+'</div><div class="panelactions">'+
    btn('keep',kept.length?'用手中这一程换下夹存':'夹存手中这一程','secondary',!canKeep)+
    (kept.length?btn('export-kept','导出夹存脚印'):'')+btn('record','返回我的脚印')+'</div>'+
    (keptProblem?'<p class="smallnote">'+keptProblem+'</p>':''));
  panel.querySelectorAll('[data-visit]').forEach(select=>{
    const side=Number(select.dataset.visit), visits=Street.receipts(sides[side].walk);
    select.onchange=()=>{panel.querySelector('[data-excerpt="'+side+'"]').innerHTML=readingSlip(visits[Number(select.value)]);};
  });
}
function keepWalk(replace=false) {
  const walk=visibleWalk();
  if (!Street.receipts(walk).length) return;
  if (kept.length && !replace) {
    openPanel('换下夹存脚印？','<p>夹存处只留一程。旧的一程可以先导出，手中的行程仍在原处。</p><div class="panelactions">'+
      btn('export-kept','导出原有夹存')+btn('confirm-keep','换下夹存','primary')+btn('compare','返回对读')+'</div>');
    return;
  }
  kept=walk;
  try {
    localStorage.setItem(keptKey,Street.pack(kept));
    keptProblem='';
  } catch {
    keptProblem='这次夹存只在当前页面有效。可导出夹存脚印。';
  }
  comparison();
}
function download(walk=actions){const link=document.createElement('a'),url=URL.createObjectURL(new Blob([Street.pack(walk)],{type:'application/json'}));link.href=url;link.download='江湾渡口-脚印.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
function openFile(){
 const file=$('#file');file.onchange=async()=>{const f=file.files[0];if(!f)return;
 try{const imported=Street.parse(await f.text());const accept=()=>{actions=imported;live=Street.replay(actions);cursor=null;coverReturn=false;save();close();render(true);note(saveProblem||'已打开脚印。');};
 if(actions.length){openPanel('打开这段脚印？','<p>文件内有 '+imported.length+' 步。打开后将换下当前行程。</p><div class="panelactions">'+btn('export','导出当前脚印')+'<button id="accept" class="primary">打开这段脚印</button></div>');$('#accept').onclick=accept;}else accept();
 }catch{openPanel('脚印文件无效','<p>请选用本作导出的完整 JSON。当前行程已保留。</p>'+btn('record','返回我的脚印'));}};
 file.click();
}
area.addEventListener('click',e=>{const b=e.target.closest('[data-act]');if(b)act(b.dataset.act);});
panel.addEventListener('click',e=>{
 const b=e.target.closest('button');if(!b)return;
 if(b.dataset.step){cursor=Number(b.dataset.step);coverReturn=false;close();render(true);return;}
 const a=b.dataset.act;if(a==='export')download();else if(a==='import')openFile();else if(a==='compare')comparison();else if(a==='keep')keepWalk();else if(a==='confirm-keep')keepWalk(true);else if(a==='export-kept')download(kept);else if(a==='record')footprints();else if(a==='D'||a==='M'){close();start(a);}
});
$('#book').onclick=()=>openPanel('线性读本','<p>任选一路，依次读到落款。每站的旧物可独立展开。</p>'+story.linear);
$('#record').onclick=footprints;$('#close').onclick=close;
$('#home').onclick=e=>{e.preventDefault();cursor=null;coverReturn=true;render(true);};
drawer.addEventListener('click',e=>{if(e.target===drawer)close();});
document.addEventListener('keydown',e=>{
 if(drawer.open||cursor!==null||coverReturn||live.stage!=='reading'||e.ctrlKey||e.altKey||e.metaKey||e.repeat)return;
 const target=e.target;if(target.matches('input,textarea,select,[contenteditable=true]'))return;
 const dir=e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0;
 if(dir){e.preventDefault();if(dir!==live.dir)act('turn');else if(!Street.outside(live))act('walk');else if(live.visited[4])act('post');}
});
render();if(saveProblem)note(saveProblem);
