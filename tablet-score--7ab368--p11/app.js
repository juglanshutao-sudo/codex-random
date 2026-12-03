'use strict';
const byId=id=>document.getElementById(id);
const {esc,groupText} = Draft;
const letters=LOOM.labels;
const key='four-hole-score-studio-v1';
let project=Draft.sample(), card=7, pick=0, tab='thread', rep=0;
let groupFrom=1,groupTo=null;
let initialMessage='';
try {
  const stored=localStorage.getItem(key);
  if(stored) project=Draft.validate(JSON.parse(stored));
} catch { initialMessage='本地草稿未能读取，已打开示例。'; }
const num=n=>String(n).padStart(2,'0');
const signed=n=>n>0?'+'+n:String(n);
const note=t=>{byId('status').textContent=t;};
const options=(n,active,prefix='')=>Array.from({length:n},(_,i)=>'<option value="'+i+'" '+(i===active?'selected':'')+'>'+prefix+num(i+1)+'</option>').join('');
function saveLocal() {
  try { localStorage.setItem(key,JSON.stringify(project)); }
  catch { note('浏览器未能保存本地草稿，请保存工程文件。'); }
}
function update(action) {
  const next=structuredClone(project);
  try { action(next); Draft.validate(next); project=next; saveLocal(); draw(); }
  catch(e) { note(e.message); }
}
function chooseCard() {
  return '<div class="card-select"><label><small>当前卡片</small> <select id="cardno" aria-label="当前卡片">'+options(project.cards.length,card,'卡 ')+'</select></label><span class="code">'+num(card+1)+' / '+num(project.cards.length)+'</span></div>';
}
function stripe() {
  return '<div class="minihead"><span>穿线总览 · 从左向右</span><button class="linkbtn" id="palette">编辑线色</button></div><div class="strip">'+project.cards.map((c,i)=>'<button data-card="'+i+'" aria-pressed="'+(i===card)+'" class="mini '+(i===card?'on':'')+'" aria-label="选择卡 '+(i+1)+'"><span>'+num(i+1)+'</span>'+c.holes.map(v=>'<i style="background:'+project.palette[v].hex+'"></i>').join('')+'</button>').join('')+'</div>';
}
function drawThread() {
  const c=project.cards[card];
  const face=Array.from({length:4},(_,i)=>(c.start+i)%4);
  const controls=c.holes.map((y,i)=>'<label>'+letters[i]+' <i class="dot" style="background:'+project.palette[y].hex+'"></i><select data-hole="'+i+'" aria-label="'+letters[i]+' 孔色线">'+project.palette.map((p,j)=>'<option value="'+j+'" '+(j===y?'selected':'')+'>'+esc(p.name)+'</option>').join('')+'</select></label>').join('');
  return chooseCard()+'<div class="atlas"><div class="card-drawing" title="标字朝右，近端在左">'+face.map(h=>'<span class="pip" style="background:'+project.palette[c.holes[h]].hex+'">'+letters[h]+'</span>').join('')+'<span class="engrave">'+num(card+1)+'</span></div><div class="hole-list">'+controls+'</div></div><div class="controls"><label class="control">穿向 <select id="thread">'+['S','Z'].map(s=>'<option '+(s===c.thread?'selected':'')+'>'+s+'</option>').join('')+'</select></label><label class="control">近上起孔 <select id="start">'+[...letters].map((s,i)=>'<option value="'+i+'" '+(i===c.start?'selected':'')+'>'+s+'</option>').join('')+'</select></label></div>'+stripe()+'<details><summary>摆卡与观察方位</summary>'+Draft.convention+'</details>';
}
function pickField() {
  return '<label class="control">当前梭 <select aria-label="当前梭" id="pickno">'+options(project.picks.length,pick,'第 ')+'</select></label>';
}
function drawTurn(rows) {
  groupFrom=Math.min(groupFrom,project.cards.length);groupTo=Math.min(groupTo??project.cards.length,project.cards.length);
  const s=rows[pick+rep*project.picks.length][card];
  return chooseCard()+pickField()+'<p class="hint">同梭各卡转完一个孔位后，过纬一次。</p><h3>卡 '+num(card+1)+' · 当前 '+s.turn+'</h3><div class="turn-actions"><button data-set="F">F 向前转</button><button data-set="B">B 向后转</button></div><p class="statusline">表孔 '+s.hole+' · '+esc(project.palette[s.color].name)+' · '+(s.reverse?'本梭换向':'本梭未换向')+'</p><h3 class="rowtitle">分组转卡</h3><div class="range"><label>卡 <input id="from" type="number" min="1" max="'+project.cards.length+'" value="'+groupFrom+'"></label><label>至 <input id="to" type="number" min="1" max="'+project.cards.length+'" value="'+groupTo+'"></label></div><div class="switches"><button data-pack="F">组内 F</button><button data-pack="B">组内 B</button></div><p class="hint">编辑一轮转序；续轮自动沿用。</p>';
}
function drawTwist(one,two) {
  const vals=[['首轮净转',signed(one.end[card].twist)],['首轮峰值',one.peaks[card]],['两轮净转',signed(two.end[card].twist)],['两轮峰值',two.peaks[card]]];
  return chooseCard()+'<div class="twist-grid">'+vals.map(([k,v])=>'<div class="stat"><small>'+k+'</small><b>'+v+'</b></div>').join('')+'</div><p class="hint">单位为四分之一转。峰值取从开局至该轮结束时的最大绝对值。F 记 +1，B 记 −1。</p><p class="statusline">首轮末近上孔 '+letters[one.end[card].phase]+' · 起孔 '+letters[project.cards[card].start]+'</p>'+stripe();
}
function draw() {
  const focus=document.activeElement?.id;
  const pos=byId('picknav').firstElementChild?.scrollLeft||0;
  const stripPos=byId('inspector').querySelector('.strip')?.scrollLeft||0;
  card=Math.max(0,Math.min(card,project.cards.length-1));
  pick=Math.max(0,Math.min(pick,project.picks.length-1));
  const one=LOOM.simulate(project), two=LOOM.simulate(project,2);
  const n=project.cards.length,m=project.picks.length, r=rep*m+pick;
  byId('name').textContent=project.name;
  byId('meta').textContent=n+' 张四孔卡　/　'+m+' 梭一轮　/　'+n*4+' 根经线';
  byId('key').innerHTML=project.palette.map(y=>'<div><i class="spool" style="--y:'+y.hex+'"></i>'+esc(y.name)+'</div>').join('');
  byId('loom').innerHTML=Paper.ribbon(project,two.rows);
  byId('size').textContent=n+' 卡 × '+m*2+' 梭';
  const board=byId('board');
  const width=Math.min(board.clientHeight*n*12/(2*m*11),board.clientWidth*.70);
  board.style.setProperty('--band',width+'px');
  const actualH=width*2*m*11/(n*12);
  byId('selmark').style.bottom=Math.min(board.clientHeight-16,Math.max(0,(board.clientHeight-actualH)/2+(r+.5)*actualH/(2*m)-7))+'px';
  byId('rowguide').style.bottom=((board.clientHeight-actualH)/2+r*actualH/(2*m))+'px';
  byId('rowguide').style.height=actualH/(2*m)+'px';
  byId('selmark').textContent='◂ '+num(r+1);
  document.querySelectorAll('[data-tab]').forEach(el=>{el.classList.toggle('active',el.dataset.tab===tab);el.setAttribute('aria-pressed',String(el.dataset.tab===tab));});
  byId('inspector').innerHTML=tab==='thread'?drawThread():tab==='turn'?drawTurn(two.rows):drawTwist(one,two);
  byId('picknav').innerHTML='<div class="pickrail" aria-label="选择梭号">'+project.picks.map((row,i)=>{
    const symbol=row.includes('F')&&row.includes('B')?'F/B':row[0];
    return '<button data-pick="'+i+'" data-way="'+symbol+'" aria-label="第 '+(i+1)+' 梭" aria-pressed="'+(i===pick)+'" class="'+(i===pick?'on':'')+'"><small>'+num(i+1)+'</small>'+symbol+'</button>';
  }).join('')+'</div>';
  byId('readout').innerHTML='<b>第 '+(rep+1)+' 轮 · 第 '+num(pick+1)+' 梭</b><span>'+groupText(project.picks[pick])+'</span><button class="linkbtn" id="fliprep">切到第 '+(2-rep)+' 轮</button><button class="linkbtn" id="editturn">编辑此梭</button>';
  byId('picknav').firstElementChild.scrollLeft=pos;
  const strip=byId('inspector').querySelector('.strip');
  if(strip) strip.scrollLeft=stripPos;
  if(focus&&byId(focus)&&document.activeElement===document.body) byId(focus).focus({preventScroll:true});
}
function modal(title,html) {
  byId('dialog-title').textContent=title; byId('dialog-content').innerHTML=html;
  byId('dialog').showModal();
}
function settings() {
  modal('工程设置','<form id="settingsform"><div class="fields"><label>织样名称<input id="pname" value="'+esc(project.name)+'" maxlength="60" required></label><label>卡片数（1–40）<input id="count" type="number" min="1" max="40" step="1" value="'+project.cards.length+'" required></label><label>每轮梭数（1–128）<input id="length" type="number" min="1" max="128" step="1" value="'+project.picks.length+'" required></label></div><p class="hint">新增卡沿用最右卡的穿法和转序，新增梭沿用末梭；缩短时裁去尾部。</p><button class="primary">应用设置</button></form>');
}
let done=0;
const progressKey=key+'-work';
function persistWork() {
  const record={format:'four-hole-progress/1',project,done};
  try{localStorage.setItem(progressKey,JSON.stringify(record));}
  catch{note('浏览器无法保留进度，可下载进度文件。');}
  return record;
}
function workBody(){
  const limit=project.picks.length*999;
  const info=done<limit?LOOM.atPick(project,done):null;
  const text=info?'<p class="work-round">第 '+info.round+' 轮 · 第 '+num(info.pick)+' 梭</p><h3>'+groupText(project.picks[info.pick-1])+'</h3><p>按上方转卡后，过纬一次，再记为已织。</p>':'<h3>999 轮已全部完成</h3>';
  const detail=info?'<details><summary>本梭转后 · 各卡表孔与净转数</summary><ol>'+info.states.map(s=>'<li>表孔 '+s.hole+' · '+esc(project.palette[s.color].name)+' · 净转 '+signed(s.twist)+(s.reverse?' · 换向':'')+'</li>').join('')+'</ol></details>':'';
  return '<div class="work-reader"><p>'+esc(project.name)+' · 已织 <b id="done">'+done+'</b> 梭</p>'+text+'<div class="modebuttons"><button class="primary" id="nextwork" '+(info?'':'disabled')+'>记为已织，下一梭</button><button id="prevwork" '+(done?'':'disabled')+'>退回一梭</button></div>'+detail+'<button id="bookmark">下载工程与进度</button><p class="hint">下次从同一工程打开织机跟谱可续织。换设备时从“打开工程”读回进度文件。</p></div>';
}
function openWork(){
  done=0;
  try{
    const record=Draft.bookmark(JSON.parse(localStorage.getItem(progressKey)));
    if(JSON.stringify(record.project)===JSON.stringify(project))done=record.done;
  }catch{}
  modal('织机跟谱',workBody());
}
function advanceWork(delta){
  done=Math.max(0,Math.min(999*project.picks.length,done+delta));
  persistWork();byId('dialog-content').innerHTML=workBody();
  (byId(delta>0?'nextwork':'prevwork').disabled?byId(delta>0?'prevwork':'nextwork'):byId(delta>0?'nextwork':'prevwork')).focus();
}
function paletteDialog() {
  modal('编辑线色','<form id="colorsform"><div class="fields">'+project.palette.map((y,i)=>'<label class="swatch-row"><input aria-label="色线 '+(i+1)+' 色值" type="color" value="'+y.hex+'"><input aria-label="色线 '+(i+1)+' 名称" type="text" maxlength="20" value="'+esc(y.name)+'" required></label>').join('')+'</div><button class="primary">应用线色</button></form>');
}
function download(content,ext,type) {
  const url=URL.createObjectURL(new Blob([content],{type}));
  const a=document.createElement('a'); a.href=url; a.download=project.name.replace(/[\\/:*?"<>|]/g,'_')+ext; a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1500);note('已生成 '+a.download);
}
document.addEventListener('submit',e=>{
  e.preventDefault();
  if(e.target.id==='settingsform') {
    const n=Number(byId('count').value),m=Number(byId('length').value),name=byId('pname').value.trim();
    if(!name){byId('pname').focus();return;}
    update(p=>{
      p.name=name;
      p.cards=Array.from({length:n},(_,i)=>structuredClone(p.cards[Math.min(i,p.cards.length-1)]));
      p.picks=Array.from({length:m},(_,i)=>{const row=p.picks[Math.min(i,p.picks.length-1)];return row.slice(0,n).padEnd(n,row.at(-1));});
    });
  } else if(e.target.id==='colorsform') {
    const palette=[...document.querySelectorAll('.swatch-row')].map(l=>({hex:l.children[0].value,name:l.children[1].value.trim()}));
    if(palette.some(y=>!y.name)){note('每个色号都需要名称。');return;}
    update(p=>{p.palette=palette;});
  }
  byId('dialog').close();
});
document.addEventListener('click',e=>{
  const b=e.target.closest('button');
  if(!b) {
    const stitch=e.target.closest('#ribbon rect[data-pick]');
    if(stitch){const i=Number(stitch.dataset.pick)-1;pick=i%project.picks.length;rep=Math.floor(i/project.picks.length);card=Number(stitch.dataset.card)-1;draw();}
    return;
  }
  if(b.dataset.tab){tab=b.dataset.tab;draw();return;}
  if(b.dataset.card!==undefined){card=Number(b.dataset.card);draw();return;}
  if(b.dataset.pick!==undefined){pick=Number(b.dataset.pick);draw();return;}
  if(b.dataset.set||b.dataset.pack) {
    const from=b.dataset.pack?byId('from').valueAsNumber-1:card;
    const to=b.dataset.pack?byId('to').valueAsNumber-1:card;
    if(![from,to].every(Number.isInteger)||from<0||to>=project.cards.length||from>to) {note('分组范围无效，请按从小到大填写有效卡号。');return;}
    if(b.dataset.pack){groupFrom=from+1;groupTo=to+1;}
    const way=b.dataset.set||b.dataset.pack;
    update(p=>{const row=p.picks[pick];p.picks[pick]=row.slice(0,from)+way.repeat(to-from+1)+row.slice(to+1);});
    note('已更新第 '+(pick+1)+' 梭，卡 '+(from+1)+' 至 '+(to+1)+' 转 '+way);return;
  }
  switch(b.id){
    case 'weave':openWork();break;
    case 'nextwork':advanceWork(1);break;
    case 'prevwork':advanceWork(-1);break;
    case 'bookmark':download(JSON.stringify(persistWork(),null,2),'.progress.json','application/json');break;
    case 'settings':settings();break;
    case 'palette':paletteDialog();break;
    case 'fliprep':rep=1-rep;draw();break;
    case 'editturn':tab='turn';draw();byId('inspector').scrollIntoView({block:'nearest'});break;
    case 'open':byId('file').click();break;
    case 'save':download(JSON.stringify(project,null,2)+ '\n','.tablet.json','application/json');break;
    case 'export': case 'downloadsheet':download(Paper.sheet(project),'.score.html','text/html;charset=utf-8');break;
    case 'show-sheet':
      modal('织机操作谱','<iframe class="sheetframe" id="sheetframe" title="织机操作谱"></iframe><div class="dialog-actions"><button id="print">打印操作谱</button><button id="downloadsheet">下载 HTML</button></div>');
      byId('sheetframe').srcdoc=Paper.sheet(project);break;
    case 'print':byId('sheetframe').contentWindow.print();break;
    case 'close':byId('dialog').close();break;
  }
});
document.addEventListener('change',async e=>{
  const t=e.target;
  if(t.id==='file') {
    const f=t.files[0];t.value='';if(!f)return;
    try{if(f.size>1024*1024)throw Error('文件超过 1 MiB'); const raw=JSON.parse(await f.text());
      const saved=raw?.format==='four-hole-progress/1'?Draft.bookmark(raw):null;
      const p=saved?saved.project:Draft.validate(raw);project=p;
      if(saved){done=saved.done;persistWork();}groupFrom=1;groupTo=null;card=0;pick=0;rep=0;note('已打开 '+p.name);saveLocal();draw();if(saved)openWork();}
    catch(err){note('打开失败：'+err.message);}
  }else if(t.id==='cardno'){card=Number(t.value);draw();}
  else if(t.id==='pickno'){pick=Number(t.value);draw();}
  else if(t.id==='start') update(p=>{p.cards[card].start=Number(t.value);});
  else if(t.id==='thread') update(p=>{p.cards[card].thread=t.value;});
  else if(t.dataset.hole!==undefined)update(p=>{p.cards[card].holes[Number(t.dataset.hole)]=Number(t.value);});
});
let resized;
window.addEventListener('resize',()=>{clearTimeout(resized);resized=setTimeout(draw,100);});
draw();note(initialMessage);
