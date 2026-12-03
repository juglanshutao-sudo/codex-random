'use strict';
const key = 'qingpu-drawer.1369.v1';
const fresh = () => ({version:1, stage:'door', path:[], back:false, seen:false, ending:null});
function valid(s) {
  if (!s || s.version !== 1 || !Array.isArray(s.path) || s.path.length > 3 ||
      !s.path.every(x => x === 0 || x === 1) || typeof s.back !== 'boolean' ||
      typeof s.seen !== 'boolean' || s.back && !s.seen) return false;
  const n = s.path.length;
  if (s.stage === 'receipt') return n === 3 && [0,1].includes(s.ending);
  if (s.ending !== null) return false;
  switch (s.stage) {
    case 'door': return n === 0;
    case 'visit': return n < 3;
    case 'hand': return n > 0;
    case 'bottom': return n === 3;
    default: return false;
  }
}
const main = document.querySelector('main');
const saveNotice = document.querySelector('#save');
const ledger = document.querySelector('#ledger');
const privateKey = key + '.this-tab';
const conflict = document.querySelector('#conflict');
const returnShared = document.querySelector('#return-shared');
let state = fresh();
let observed = null;
let mode = 'shared';
let moving = false;
function decode(raw) {
  if (raw === null) return fresh();
  const candidate = JSON.parse(raw);
  if (!valid(candidate)) throw new Error('invalid record');
  return candidate;
}
function readShared() {
  observed = localStorage.getItem(key);
  state = decode(observed);
  mode = 'shared';
  returnShared.hidden = true;
  saveNotice.textContent = observed === null ? '本机自动存档' : '已恢复本机进度';
}
function openPrivate() {
  mode = 'private';
  returnShared.hidden = false;
  try {
    sessionStorage.setItem(privateKey, JSON.stringify(state));
    saveNotice.textContent = '单独读程 · 本页存档';
  } catch {
    mode = 'memory';
    saveNotice.textContent = '仅本次阅读保留进度';
  }
}
try {
  const branch = sessionStorage.getItem(privateKey);
  if (branch === null) readShared();
  else {state = decode(branch);openPrivate();}
} catch { saveNotice.textContent = '未能读取存档，从门口开始'; }
function save() {
  try {
    if (mode === 'memory') return;
    if (mode === 'private') {openPrivate();return;}
    const next = JSON.stringify({...state, revision:(state.revision || 0)+1});
    localStorage.setItem(key, next);
    observed = next;
    state.revision = JSON.parse(next).revision;
    saveNotice.textContent = '已保存到本机';
  } catch {
    mode = 'memory';
    saveNotice.textContent = '仅本次阅读保留进度';
  }
}
async function protectMove(act) {
  if (moving) return;
  moving = true;
  try {
    if (mode !== 'shared') {advance(act);return;}
    if (!navigator.locks) {openPrivate();advance(act);return;}
    await navigator.locks.request(key, () => {
      let raw;
      try { raw = localStorage.getItem(key); }
      catch { openPrivate();advance(act);return; }
      if (raw === observed) {advance(act);return;}
      let next;
      try { next=decode(raw); } catch { next=null; }
      document.querySelector('#latest-info').textContent = next && next.stage === 'receipt'
        ? '另一页已经写完《'+endings[next.ending].title+'》。你可以取回这张收据，或在本页单独重读。'
        : '另一页更新了读程。你可以接着共用存档读，也可以从眼前这一页单独继续。';
      conflict.showModal();
    });
  } finally { moving = false; }
}
function attachShared() {
  try {
    readShared();
    sessionStorage.removeItem(privateKey);
  } catch {state=fresh();mode='shared';saveNotice.textContent='未能读取存档，从门口开始';}
  if (conflict.open) conflict.close();
  render();
}
document.querySelector('#load-latest').addEventListener('click',attachShared);
returnShared.addEventListener('click',attachShared);
document.querySelector('#fork').addEventListener('click',()=>{
  openPrivate();conflict.close();render();
});
const btn = (label, action, css='') => '<button class="'+css+'" type="button" data-act="'+action+'">'+label+'</button>';
function home() {
  return `<section class="spread"><figure class="coverArt"><div class="photo"><img src="assets/worktable.webp" alt="旧木线轴卧在墨绿桌布上，一缕红线绕过铜顶针，旁边压着折旧的纸样。"></div><figcaption class="cap"><span>FIG. 01 — 03</span><span>青浦巷 · 裁衣台上的遗留物</span></figcaption></figure>
  <div class="coverText"><span class="micro">腾铺手记 ／ 物件小说</span><h1>最后一只抽屉</h1><div class="rule"></div><p>下午五点，搬家的车就要开了。<br>妈先去了新屋，嘱咐你把铺子腾空。<br>裁衣台下，还有一只没拉开的抽屉。</p><div>${btn('拉开抽屉 <span aria-hidden="true">↗</span>','begin','primary start')} <span class="fine duration">约 6 分钟</span></div></div></section>
  <div class="inventory"><div class="index">抽屉清单</div>${visits.map(v=>'<span><b>'+v.plate+'</b>'+v.object+'</span>').join('')}</div>`;
}
function bar(label) {
  return '<div class="visitHead"><span class="index">'+label+'</span>'+btn('查看交接簿','ledger')+'</div>';
}
function chooser(labels) {
  return '<div class="choices">'+labels.map((label,i)=>btn(label,'choose'+i)).join('')+'</div>';
}
function visit() {
  const i = state.path.length;
  const v = visits[i];
  return bar('来访 '+(i+1)+' / 3')+`<section class="visit"><div><div class="date"><span class="clock">${v.time}</span> · ${v.job}　${v.name}</div><h1>${v.title}</h1><p class="storyText">${v.entrance}</p><blockquote class="speech">${v.speech}</blockquote>${i ? '<p class="storyText witness">'+v.witness[state.path[i-1]]+'</p>':''}</div>
  <section class="objectCard" aria-label="物件"><div class="objectLabel"><span class="index">物件 ${v.plate}</span><span class="plate">${state.back?'背面':'正面'}</span></div><div class="objectBody"><h2>${v.object}</h2><p class="material">${v.material}</p><p class="objectText">${state.back?v.back:v.front}</p>${btn(state.back?'↶ 翻回正面':'↷ 翻看背面','flip','flat flip')}${state.seen?'<p class="question">'+v.ask+'</p>'+chooser(v.choices):''}</div></section></section>`;
}
function hand() {
  const i = state.path.length-1;
  const v = visits[i], d = state.path[i];
  return bar('交接 '+(i+1)+' / 3')+`<section class="turn"><span class="micro">${v.time} ／ ${v.object}</span><h1>${v.choices[d]}</h1><p class="bigline">${v.hand[d]}</p>${btn(i===2?'看看抽屉底 ↗':'等下一位来客 ↗','next','primary')}</section>`;
}
function returnedSlip() {
  return returns[state.path[0]][state.path[1]];
}
function bottom() {
  const item = returnedSlip();
  return bar('17:00 ／ 打烊')+`<section class="finalScene"><span class="micro">抽屉底</span><h1>低半尺的口袋</h1><p class="bigline">${lastScene}</p><p class="speech">${state.path[2]===0?'墙那头，小谷拿着纸样学你的样子比划。你从留下的半张上认出了两只口袋之间的距离。':'你从窗帘布里取出半张纸样，在针孔边上对了一对，又仔细卷好。'}</p>
  <section class="return-note"><span class="micro">门口又响了一声</span><h2>${item.voice}折回来了</h2><p class="storyText">${item.visit}</p><details class="keepsake ${item.mark}"><summary>翻看${item.object}</summary><p>${item.underside}</p></details></section>
  <p class="question">车在街口按了一下喇叭。你在衬纸背面写信给妈。把刚收的夹件也放进去，这封信该留在哪里？</p>${chooser(endings.map(e=>e.choice))}</section>`;
}
function receipt() {
  const e = endings[state.ending], item = returnedSlip();
  return `<article class="receipt"><div class="cap"><span>青浦巷缝纫铺</span><span>十一月十六日 · 离店收据</span></div><h1>${e.title}</h1><p>妈：</p>${state.path.map((d,i)=>'<p>'+visits[i].letter[d]+'</p>').join('')}<p>${e.line}</p><p>${patternNotes[state.path[2]][state.ending]}</p>
  <aside class="postscript"><span class="micro">十一月十七日 ／ 补记</span><h2>${item.object}</h2><p>${item.mornings[state.ending]}</p></aside>
  <table><thead><tr><th>物件</th><th>接手人</th><th>留下的线索</th></tr></thead><tbody>${state.path.map((d,i)=>'<tr><td>'+visits[i].object+'</td><td>'+visits[i].recipient[d]+'</td><td>'+visits[i].trace[d]+'</td></tr>').join('')}</tbody></table><div class="sign">十七号 · ${e.seal}</div></article>
  <div class="actions">${btn('打印这张收据','print','primary')}${btn('再回到门口','restart')}</div><div id="confirm" class="actions"></div>`;
}
function render(move=true) {
  const pages = {door:home, visit, hand, bottom, receipt};
  main.innerHTML = pages[state.stage]();
  if (move) {
    window.scrollTo(0,0);
    main.focus({preventScroll:true});
  }
}
function writeEntries() {
  document.querySelector('#entries').innerHTML = visits.map((v,i)=>{
    const d=state.path[i];
    return '<div class="entry"><strong>'+v.plate+'　'+v.object+'</strong><p>'+(d===undefined?'尚未交接':v.recipient[d]+'　／　'+v.trace[d])+'</p></div>';
  }).join('');
}
main.addEventListener('click', event=>{
  const control = event.target.closest('button[data-act]');
  if (!control) return;
  const act = control.dataset.act;
  if (act==='ledger') {writeEntries(); ledger.showModal();return;}
  if (act==='print') {window.print();return;}
  if (act==='restart') {
    document.querySelector('#confirm').innerHTML = '<div class="restart"><p>重读会换掉本机的这次存档。要回到门口吗？</p>'+btn('保留这次收据','cancel')+btn('重新开始','reset')+'</div>';
    main.querySelector('[data-act="cancel"]').focus();return;
  }
  if (act==='cancel') {document.querySelector('#confirm').replaceChildren();main.querySelector('[data-act="restart"]').focus();return;}
  protectMove(act);
});
function advance(act) {
  if (act==='reset') state={...fresh(),revision:state.revision || 0};
  else if (act==='begin' && state.stage==='door') state.stage='visit';
  else if (act==='flip' && state.stage==='visit') {
    state.back=!state.back; state.seen=true;
    save();render(false);main.querySelector('[data-act="flip"]').focus({preventScroll:true});return;
  }
  else if (/^choose[01]$/.test(act)) {
    const d=Number(act.slice(-1));
    if (state.stage==='visit' && state.seen) {state.path.push(d);state.stage='hand';state.back=false;state.seen=false;}
    else if (state.stage==='bottom') {state.ending=d;state.stage='receipt';}
    else return;
  }
  else if (act==='next' && state.stage==='hand') state.stage=state.path.length===3?'bottom':'visit';
  else return;
  save();render();
}
document.querySelector('#dismiss').addEventListener('click',()=>ledger.close());
render(false);
