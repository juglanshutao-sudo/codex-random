'use strict';
const E=Splicer, STORE='intertitle-splicer-v1', $=id=>document.getElementById(id);
const safe=value=>String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const number=n=>String(n+1).padStart(2,'0');
const shotNo=n=>'镜 '+number(n);
const pressed=(a,b)=>String(a===b);
let disk={}, filmIndex=0, slot=0, shot=0, documents=0, playback=null, timer=null, returnTo=null;
try {
  const saved=JSON.parse(localStorage.getItem(STORE));
  if(saved && saved.version===1){ disk=saved.reels||{};filmIndex=Math.max(0,films.findIndex(f=>f.id===saved.current)); }
} catch { $('save-state').textContent='未能读取旧记录，本次可继续修复'; }
if(!disk || typeof disk!=='object'||Array.isArray(disk))disk={};
const records={};
films.forEach(f=>records[f.id]=E.clean(f,disk[f.id]));
const F=()=>films[filmIndex], entries=()=>records[F().id], active=()=>entries()[slot];
function save(){
  try{localStorage.setItem(STORE,JSON.stringify({version:1,current:F().id,reels:records}));}
  catch{$('save-state').textContent='浏览器存储不可用，请导出本次证据清单';}
}
function asset(n,motion=false){return 'assets/'+F().id+'-'+(n+1)+(motion?'.webm':'.webp');}
const motion=window.matchMedia('(prefers-reduced-motion: reduce)');
function still(n,animated=false){
  if(animated&&!motion.matches)return '<video class="frame-art" autoplay loop muted playsinline poster="'+asset(n)+'" src="'+asset(n,true)+'" aria-label="'+safe(F().shots[n].description)+'"></video>';
  return '<img class="frame-art" src="'+asset(n)+'" alt="'+safe(F().shots[n].description)+'">';}
function drawStage(){
  $('stage').innerHTML=still(shot);$('meter').textContent='SHOT '+number(shot)+' / 04';
  $('shot-number').textContent=shotNo(shot);$('shot-title').textContent=F().shots[shot].title;
  $('strip').innerHTML=F().shots.map((s,i)=>'<button type="button" data-shot="'+i+'" aria-pressed="'+pressed(i,shot)+'"><img src="'+asset(i)+'" alt=""><span>'+number(i)+' '+s.title+'</span></button>').join('');
}
function drawProgress(){
  const count=entries().filter((e,i)=>!!E.card(F(),i,e)).length;
  $('count').textContent=count+' / 3 张就绪';
  $('slots').innerHTML=entries().map((e,i)=>'<button data-slot="'+i+'" aria-pressed="'+pressed(i,slot)+'">卡槽 '+number(i)+(E.card(F(),i,e)?' ✓':'')+'</button>').join('');
}
function drawForm(){
  const g=F().gaps[slot], e=active();
  $('notice').textContent=''; drawProgress();
  const part=e.mode==='new'?
    '<label class="form-label" for="custom">你的字幕 · 1 至 64 字</label><textarea id="custom" placeholder="为这两镜之间写一句话">'+safe(e.text)+'</textarea><p class="form-help">画面与导出字幕将署「修复者补写」。此类卡只登记作者，文意留待观众判断。</p>':
    '<span class="form-label">选底稿</span>'+g.drafts.map((d,i)=>'<button class="choice" data-draft="'+i+'" aria-pressed="'+pressed(i,e.draft)+'">'+safe(d.line).replace('{w}','<span class="lacuna">缺字</span>')+'</button>').join('')+
    '<span class="form-label">辨认缺字</span><div class="words">'+g.words.map((w,i)=>'<button class="word" data-word="'+i+'" aria-pressed="'+pressed(i,e.word)+'">'+w[0]+'</button>').join('')+'</div>'+
    '<label class="form-label" for="source">注明底稿出处</label><div class="source-line"><select id="source"><option value="">选择档案…</option>'+F().docs.map((d,i)=>'<option value="'+i+'" '+(e.source===i?'selected':'')+'>'+d.title+'</option>').join('')+'</select><button data-docs>查阅 ↗</button></div>';
  $('form').innerHTML='<div class="gap-compare"><span>镜 '+number(slot)+' 与 '+number(slot+1)+' 之间</span><button data-compare>对照前后镜 ↗</button></div><div class="form-intro"><h3>'+g.question+'</h3><div class="mode"><button data-mode="archive" aria-pressed="'+pressed(e.mode,'archive')+'">据稿</button><button data-mode="new" aria-pressed="'+pressed(e.mode,'new')+'">补写</button></div></div>'+part+
    '<button id="next" class="primary form-next"><span>'+(slot===2?'放映修复版':'装卡，校对下一张')+'</span><span aria-hidden="true">→</span></button>';
}
function showFilm(){
  $('meta').textContent='卷 '+number(filmIndex)+' / 03　·　'+F().year+'　·　'+F().en;
  $('title').textContent=F().title;$('premise').textContent=F().premise;
  $('film').value=F().id;drawStage();drawForm();
}
function selectSlot(index){
  slot=index;shot=index;drawStage();drawForm();
}
function triggerFocus(selector){const el=document.querySelector(selector);if(el)el.focus({preventScroll:true});}
function modal(eyeline,title,contents){
  $('dialog-body').innerHTML='<div class="modal-head"><div><div class="eyeline">'+eyeline+'</div><h2 id="dlg-title">'+title+'</h2></div><button class="close" data-close aria-label="关闭">×</button></div>'+contents;
  const dlg=$('dlg');dlg.setAttribute('aria-labelledby','dlg-title');if(!dlg.open)dlg.showModal();
  dlg.scrollTop=0;
}
function stopClock(){clearTimeout(timer);timer=null;}
function closeModal(){stopClock();playback=null;$('dlg').close();}
function showDocs(which=0,usage=true){
  documents=which;const d=F().docs[which];
  modal('ARCHIVE FILES · 卷 '+number(filmIndex),'本卷档案','<div class="modal-content"><div class="doc-tabs">'+F().docs.map((v,i)=>'<button class="secondary" data-document="'+i+'" data-usage="'+Number(usage)+'" aria-pressed="'+pressed(i,which)+'">'+v.title+'</button>').join('')+
    '</div><article class="document"><div class="stamp">'+d.kind+'　/　档 '+number(which)+'</div><blockquote>'+d.body+'</blockquote></article><div class="doc-foot">'+(usage&&active().mode==='archive'?'<button class="primary" data-cite>将此出处引入卡槽 '+number(slot)+'</button>':'')+
    '<button class="secondary" '+(returnTo?'data-result':'data-close')+'>'+(returnTo?'返回映后记录':'返回校对桌')+'</button></div></div>');
}
const regions={
  harbour:[[127,17,130,181],[134,15,127,130],[473,187,139,107],[654,136,123,115]],
  roof:[[157,101,130,125],[622,72,118,113],[363,125,104,100],[200,113,111,115]],
  moon:[[365,183,163,104],[362,98,178,117],[329,142,232,135],[417,57,180,158]]
};
function inspect(which=shot){
  const r=regions[F().id][which];
  modal('FRAME INSPECTION · '+shotNo(which),F().shots[which].title,'<div class="modal-content"><canvas id="proof" class="proof-crop" width="720" height="300" role="img" aria-label="'+safe(F().shots[which].description)+'"></canvas><p class="dialog-text">'+F().shots[which].description+'</p><button class="secondary" '+(returnTo?'data-result':'data-close')+'>'+(returnTo?'返回映后记录':'返回检片窗')+'</button></div>');
  const canvas=$('proof'),ctx=canvas.getContext('2d'),image=new Image();
  image.onload=()=>{
    ctx.fillStyle='#26352e';ctx.fillRect(0,0,720,300);
    const scale=Math.min(720/r[2],300/r[3]);
    ctx.drawImage(image,...r,(720-r[2]*scale)/2,0,r[2]*scale,r[3]*scale);
  };
  image.src=asset(which);
}
const labels={verified:['原稿有据','三张底稿的文意、缺字与出处，均与本卷留存物证相合。'],rewrite:['诚实补写','这是一份署明作者的演绎本。补写卡留在片中，供后来的观众辨认。'],conflict:['剪接有疑','字幕与镜头或所引档案相抵触。请沿下列镜号、档号回查。']};
function startFilm(raw){
  stopClock();returnTo=null;
  const report=E.review(F(),entries());
  if(!raw && report.result==='incomplete'){
    const gaps=report.rows.flatMap((r,i)=>r.value?[]:[number(i)]);$('notice').textContent='尚待校对的卡槽：'+gaps.join('、')+'。请选底稿、缺字和出处，或写一张补卡。';return;
  }
  playback={seq:E.sequence(F(),entries(),raw),raw,pos:0,playing:true,remaining:0,started:0};
  modal(raw?'SOURCE PRINT · 缺卡原片':'SCREENING PRINT · 修复试映',F().title,'<div id="projector"></div>');renderPlayer();
}
function renderPlayer(resume=false){
  const p=playback;if(!p)return;
  stopClock();const f=p.seq[p.pos];
  $('projector').innerHTML='<div class="film-screen">'+(f.kind==='shot'?still(f.shot,p.playing):'<div class="intertitle '+(Array.from(f.text).length>27?'long':'')+'"><strong>'+safe(f.text)+'</strong><small>'+safe(f.credit)+'</small></div>')+'</div><div class="player-foot"><button class="secondary" data-prev '+(p.pos===0?'disabled':'')+'>上一格</button><button class="primary" data-pause>'+(p.playing?'暂停':'继续')+'</button><button class="secondary" data-step>'+(p.pos===6?'结束放映':'下一格')+'</button><span class="play-info">'+(p.pos+1)+' / 7　'+(f.kind==='shot'?shotNo(f.shot)+' '+f.title:'字幕 '+number(f.slot))+'</span></div>';
  if(!resume)p.remaining=f.ms;
  if(p.playing){p.started=performance.now();timer=setTimeout(step,p.remaining);}
}
function step(){
  const p=playback;if(!p)return;
  if(p.pos<6){p.pos++;renderPlayer();return;}
  stopClock();playback=null;
  if(p.raw){
    modal('END OF SOURCE PRINT','缺卡原片放映完毕','<div class="modal-content"><p class="dialog-text">四个镜头之间留下三个空隙。逐张核对档案，即可放映你的修复版。</p><button class="primary" data-close>回到校对桌</button></div>');
  }else result();
}
function result(){
  const report=E.review(F(),entries());returnTo='result';
  modal('SCREENING REPORT · '+safe(F().title),labels[report.result][0],'<div class="modal-content"><p class="dialog-text">'+labels[report.result][1]+'</p>'+report.rows.map((r,i)=>{
    const matching=r.value.kind==='new'?'再创作文意由观众判断。':'镜 '+number(i)+' → '+number(i+1)+' · '+F().docs[F().gaps[i].source].kind+'可复核。';
    return '<article class="result-card"><div class="stamp">卡 '+number(i)+'　'+safe(r.value.credit)+'</div><strong>'+safe(r.value.text)+'</strong>'+(r.errors.length?r.errors.map(err=>'<p><span class="warning">'+err.type+'：</span>'+safe(err.detail)+' <button class="link-btn" data-proof="'+err.frame+'">'+shotNo(err.frame)+' 物证 ↗</button><button class="link-btn" data-read="'+err.doc+'">档 '+number(err.doc)+' ↗</button></p>').join(''):'<p>'+matching+'</p>')+'</article>';
  }).join('')+'<div class="result-actions"><button class="primary" data-replay>重放修复版</button><button class="secondary" data-vtt>导出字幕 VTT</button><button class="secondary" data-ledger>导出证据清单</button><button class="link-btn" data-close>回桌改剪</button></div></div>');
}
function download(file,text,type){
  const url=URL.createObjectURL(new Blob([text],{type})),a=document.createElement('a');
  a.href=url;a.download=file;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function ledger(){
  const film=F(),report=E.review(film,entries());
  return {version:1,film:film.title,edition:'原创虚构馆藏',verdict:labels[report.result][0],cards:report.rows.map((r,i)=>({slot:i+1,text:r.value.text,credit:r.value.credit,mode:r.value.kind,source:entries()[i].mode==='new'?null:film.docs[entries()[i].source],frames:[i,i+1].map(k=>({number:k+1,observation:film.shots[k].description})),disputes:r.errors.map(err=>({reason:err.type,frame:err.frame+1,checkDocument:film.docs[err.doc].title,observation:err.detail}))}))};
}
function completed(){
  if(!E.card(F(),slot,active())){
    $('notice').textContent=active().mode==='new'?'请先写下补卡文字。':'请完成底稿、缺字和档案出处三项校对。';return;
  }
  if(slot===2){startFilm(false);return;}
  selectSlot(slot+1);triggerFocus('[data-slot="'+slot+'"]');
}
$('film').innerHTML=films.map((f,i)=>'<option value="'+f.id+'">'+number(i)+'　'+f.title+'</option>').join('');
$('film').onchange=()=>{filmIndex=films.findIndex(f=>f.id===$('film').value);slot=0;shot=0;save();showFilm();};
$('source-play').onclick=()=>startFilm(true);$('inspect').onclick=()=>{returnTo=null;inspect();};
$('docs').onclick=()=>{returnTo=null;showDocs(0);};
$('dlg').addEventListener('cancel',()=>{stopClock();playback=null;returnTo=null;});
$('dlg').addEventListener('close',()=>{stopClock();playback=null;returnTo=null;});
$('form').addEventListener('change',event=>{
  if(event.target.id==='source'){const v=event.target.value;active().source=v===''?null:Number(v);save();drawProgress();$('notice').textContent='';}
});
$('form').addEventListener('input',event=>{
  if(event.target.id==='custom'){
    if(event.isComposing)return;
    const el=event.target;el.value=Array.from(el.value).slice(0,64).join('');active().text=el.value;save();drawProgress();$('notice').textContent='';
  }
});
$('form').addEventListener('compositionend',event=>event.target.dispatchEvent(new Event('input',{bubbles:true})));
document.addEventListener('click',event=>{
  const b=event.target.closest('button');if(!b)return;
  const data=b.dataset;
  if(b.id==='next'){completed();return;}
  if('shot' in data){shot=Number(data.shot);drawStage();triggerFocus('[data-shot="'+shot+'"]');return;}
  if('slot' in data){selectSlot(Number(data.slot));triggerFocus('[data-slot="'+slot+'"]');return;}
  if('compare' in data){
    modal('SHOT PAIR · 卡 '+number(slot),'对照前后镜','<div class="modal-content"><div class="pair">'+[slot,slot+1].map(i=>'<figure>'+still(i)+'<figcaption><strong>'+shotNo(i)+'　'+F().shots[i].title+'</strong><p>'+F().shots[i].description+'</p></figcaption></figure>').join('')+'</div><button class="secondary" data-close>回到卡槽 '+number(slot)+'</button></div>');return;
  }
  if('docs' in data){returnTo=null;showDocs(active().source??0);return;}
  for(const field of ['draft','word','mode']){
    if(field in data){active()[field]=field==='mode'?data[field]:Number(data[field]);save();drawForm();triggerFocus('[data-'+field+'="'+data[field]+'"]');return;}
  }
  if('document' in data){showDocs(Number(data.document),data.usage==='1');triggerFocus('[data-document="'+data.document+'"]');}
  if('cite' in data){active().source=documents;save();closeModal();drawForm();triggerFocus('#source');}
  if('close' in data)closeModal();
  if('prev' in data&&playback&&playback.pos){playback.pos--;renderPlayer();triggerFocus('[data-prev]');}
  if('step' in data){step();triggerFocus(playback?'[data-step]':'#dlg .close');}
  if('pause' in data&&playback){
    const p=playback;if(p.playing)p.remaining=Math.max(1,p.remaining-(performance.now()-p.started));p.playing=!p.playing;
    stopClock();const video=$('projector').querySelector('video');
    if(video){if(p.playing)video.play().catch(()=>{});else video.pause();}
    b.textContent=p.playing?'暂停':'继续';
    if(p.playing){p.started=performance.now();timer=setTimeout(step,p.remaining);}
    if(p.playing&&!video&&p.seq[p.pos].kind==='shot'&&!motion.matches){
      const screen=$('projector').querySelector('.film-screen');screen.innerHTML=still(p.seq[p.pos].shot,true);
    }
    triggerFocus('[data-pause]');
  }
  if('proof' in data)inspect(Number(data.proof));
  if('read' in data)showDocs(Number(data.read),false);
  if('result' in data)result();
  if('replay' in data)startFilm(false);
  if('vtt' in data)download(F().id+'.vtt',E.vtt(E.sequence(F(),entries())),'text/vtt;charset=utf-8');
  if('ledger' in data)download(F().id+'-evidence.json',JSON.stringify(ledger(),null,2),'application/json');
});
showFilm();
