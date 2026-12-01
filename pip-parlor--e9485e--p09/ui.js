'use strict';
const G=Parlor, $=id => document.getElementById(id), letters=['A','B','C'], names=['你','电脑'];
const key='pip-parlor-v1', masks=[[],[4],[0,8],[0,4,8],[0,2,6,8],[0,2,4,6,8],[0,2,3,5,6,8]];
let record=G.newRecord('study'), cursor=null, timer, replayTimer, auto=false, saveText='';
try { const prior=localStorage.getItem(key); if(prior) record=G.validate(JSON.parse(prior)); }
catch {saveText='旧存档无法读取。';}
const mobile=document.createElement('div'); mobile.className='mobile-cue'; document.querySelector('.layout').before(mobile);
function die(face,cls='') {
  return '<span class="die '+cls+'" role="img" aria-label="'+face+' 点">'+
    Array.from({length:9},(_,i)=>'<i aria-hidden="true" class="'+(masks[face].includes(i)?'on':'')+'"></i>').join('')+'</span>';
}
function save() {
  try {localStorage.setItem(key,JSON.stringify(record)); saveText='已保存到此浏览器';}
  catch {saveText='浏览器存储不可用，可复制棋谱保存';}
}
function replace(value) {
  stopAuto(); clearTimeout(timer); record=value; cursor=null; save(); $('dialog').close(); render(); schedule();
}
function info(boards,side,lane,face) {
  const own=boards[side][lane], opp=boards[1-side][lane];
  return {gain:G.scoreColumn([...own,face])-G.scoreColumn(own),removed:opp.filter(v=>v===face).length,
    loss:G.scoreColumn(opp)-G.scoreColumn(opp.filter(v=>v!==face)),count:own.filter(v=>v===face).length+1};
}
function actionLine(ply) {
  const lane=record.moves[ply], side=ply%2, face=G.faceAt(record,ply);
  const effect=info(G.at(record,ply),side,lane,face);
  return names[side]+'把 '+face+' 点放入 '+letters[lane]+' 列，得 '+effect.gain+' 分'+
    (effect.removed?'，消去对方 '+effect.removed+' 枚（−'+effect.loss+' 分）':'')+'。';
}
function lastPair(n) {
  if(!n)return [];
  const start=(n-1)-((n-1)%2);
  return Array.from({length:n-start},(_,index)=>{
    const i=start+index, side=i%2, face=G.faceAt(record,i), lane=record.moves[i];
    const e=info(G.at(record,i),side,lane,face);
    return '<span class="receipt-row"><b>'+names[side]+'</b><span>'+face+' 点落 '+letters[lane]+'，+'+e.gain+' 分'+
      (e.removed?'；消去 '+e.removed+' 枚（对方 −'+e.loss+'）':'')+'</span></span>';
  });
}
function laneMarkup(boards,side,lane,enabled) {
  const col=boards[side][lane], cells=Array.from({length:3},(_,i)=>col[i]||0);
  if(side===1) cells.reverse();
  const tag=side===0?'button':'div', attr=side===0?' data-lane="'+lane+'"'+(enabled&&col.length<3?'':' disabled'):'';
  const head='<span class="lane-head"><b>'+letters[lane]+'</b><span>'+G.scoreColumn(col)+' 分</span></span>';
  const stack='<span class="stack">'+cells.map(v=>'<span class="slot">'+(v?die(v,side===0?'gold':''):'')+'</span>').join('')+'</span>';
  return '<'+tag+attr+' class="lane" aria-label="'+names[side]+'的 '+letters[lane]+' 列，'+(col.join('、')||'空')+'，'+G.scoreColumn(col)+' 分">'+(side===1?head+stack:stack+head)+'</'+tag+'>';
}
function play(lane) {
  if(cursor!==null||record.moves.length%2) return;
  const pos=G.at(record);
  if(G.full(pos)||!G.legal(pos[0]).includes(lane)) return;
  record.moves.push(lane); save(); render(); schedule();
}
function schedule() {
  clearTimeout(timer);
  if(cursor!==null || G.full(G.at(record)) || record.moves.length%2===0) return;
  timer=setTimeout(()=>{
    const board=G.at(record), face=G.faceAt(record,record.moves.length);
    record.moves.push(G.computer(board,face)); save(); render();
  },480);
}
function openReplay() {
  stopAuto(); clearTimeout(timer); cursor=0; $('dialog').close(); render();
}
function step(delta) {
  if(cursor===null)return;
  stopAuto(); cursor=Math.max(0,Math.min(record.moves.length,cursor+delta)); render();
}
function stopAuto() {
  clearTimeout(replayTimer);auto=false;
}
function toggleAuto() {
  if(auto){stopAuto();render();return;}
  if(cursor===record.moves.length)cursor=0;
  auto=true;render();
  function tick(){
    if(!auto||cursor===null)return;
    cursor++;
    if(cursor>=record.moves.length)stopAuto();
    render();
    if(auto)replayTimer=setTimeout(tick,680);
  }
  replayTimer=setTimeout(tick,680);
}
function signed(value) {return value>0?'+'+value:String(value);}
function examine() {
  stopAuto();render();
  const options=G.alternatives(G.at(record,cursor),G.faceAt(record,cursor));
  const actual=record.moves[cursor];
  modal('比较这手落点','<p class="prose">同一枚 '+G.faceAt(record,cursor)+' 点。试算对手六种等可能骰面；每面选让你分差最低的回击。</p>'+
    '<table class="analysis-table"><thead><tr><th>落列</th><th>落完分差</th><th>回击后平均分差</th></tr></thead><tbody>'+
    options.map(o=>'<tr><th>'+letters[o.lane]+(o.lane===actual?' · 实战':'')+'</th><td>'+signed(o.gap)+'</td><td>'+
      (o.replies.length?signed(Number(o.meanGap.toFixed(2))):'已终局')+'</td></tr>').join('')+
    '</tbody></table><h3 class="section-name">查看一条回击</h3><label class="select-label">你的落列 <select id="tryLane">'+
    options.map(o=>'<option value="'+o.lane+'" '+(o.lane===actual?'selected':'')+'>'+letters[o.lane]+' 列</option>').join('')+
    '</select></label> <label class="select-label">对手骰面 <select id="tryFace">'+[1,2,3,4,5,6].map(f=>'<option>'+f+'</option>').join('')+
    '</select></label><p id="outcome" class="case-result" role="status"></p>');
  function inspect(){
    const option=options.find(o=>o.lane===Number($('tryLane').value));
    const reply=option.replies[Number($('tryFace').value)-1];
    $('tryFace').disabled=!reply;
    $('outcome').textContent=reply?'对手把 '+reply.face+' 点落在 '+letters[reply.lane]+' 列，你的分差从 '+signed(option.gap)+' 变为 '+signed(reply.gap)+(reply.terminal?'，棋局结束。':'。'):
      '你的落骰已填满棋盘，终局分差为 '+signed(option.gap)+'。';
  }
  $('tryLane').onchange=inspect;$('tryFace').onchange=inspect;inspect();
}
function render() {
  const n=cursor===null?record.moves.length:cursor, boards=G.at(record,n), done=G.full(boards);
  const preview=cursor!==null, side=n%2, enabled=!preview&&!done&&side===0;
  const score=G.scores(boards), face=G.faceAt(record,n), study=record.mode==='study';
  $('mode').textContent=study?'策略残局 · 固定开局':'自由对局 · 种子局';
  $('title').textContent=study?'双四之争':'三列对局'; $('tableNo').textContent=record.seed;
  const result=score[0]===score[1]?'平局':score[0]>score[1]?'你赢了':'电脑获胜';
  const label=(side,txt)=>'<span><i></i>'+txt+'</span><span><b>'+score[side]+'</b><small>分</small></span>';
  $('north').innerHTML=label(1,'电脑'); $('south').innerHTML=label(0,'你的骰盘');
  $('upper').innerHTML=letters.map((_,i)=>laneMarkup(boards,1,i,false)).join('');
  $('lower').innerHTML=letters.map((_,i)=>laneMarkup(boards,0,i,enabled)).join('');
  $('turn').textContent=preview?'逐手复盘':done?'终局结算':'当前手骰';
  $('ply').textContent=preview?n+' / '+record.moves.length:'第 '+(done?n:n+1)+' 手';
  $('action').textContent=preview?(n?'第 '+n+' 手后':'开局位置'):done?result:enabled?'轮到你落骰':'电脑落骰中';
  $('subAction').textContent=preview?'棋面与分数已回到这一步。':done?'你的得分 '+score[0]+'，电脑 '+score[1]+'。':enabled?'将 '+face+' 点放入自己的任一空列位。':'电脑正在比较各列的回击机会。';
  $('currentDie').innerHTML=preview||done?'<div class="review-mark">'+(preview?'↶':'◆')+'</div>':die(face,'hero-die');
  const pair=lastPair(n);
  const mobileTitle=preview||done?'<strong>'+$('action').textContent+'</strong>':
    '<strong>'+die(face,'gold')+(enabled?'手骰 '+face+' 点 · 点下方骰列':'电脑落骰中')+'</strong>';
  mobile.innerHTML='<div class="cue-top">'+mobileTitle+'<small>'+$('ply').textContent+'</small></div>'+
    (pair.length?'<div class="mobile-receipt" aria-label="最近一轮行动">'+pair.join('')+'</div>':'');
  let controls='';
  if(preview) controls='<h3 class="section-name">棋谱位置</h3><div class="stepbar"><button id="prev" '+(n?'':'disabled')+'>← 上一步</button><button id="next" '+(n<record.moves.length?'':'disabled')+'>下一步 →</button><button id="autoReplay" '+(record.moves.length?'':'disabled')+'>'+(auto?'暂停':'自动播放')+'</button><button class="primary" id="resume">返回对局</button></div>'+(!done&&side===0?'<button class="study-link" id="examine">试算其他落点 ↗</button>':'');
  else if(done) controls='<h3 class="section-name">一方已放满九枚骰子</h3><div class="actions"><button class="primary" id="reviewResult">逐手复盘</button><button id="again">另开一局</button></div>';
  else {
    controls='<h3 class="section-name">'+(enabled?'选择落点':'等待对手')+'</h3>';
    if(enabled) controls+=letters.map((l,i)=>{
      const allowed=boards[0][i].length<3, e=info(boards,0,i,face);
      const reason=e.removed?'消去 '+e.removed+' 枚 · 对手 −'+e.loss:e.count>1?e.count+' 枚同点':'单枚计分';
      return '<button class="choice" data-lane="'+i+'" '+(allowed?'':'disabled')+'><span class="letter">'+l+'</span><strong>'+(allowed?'己方 +'+e.gain:'已满')+'</strong><small>'+(allowed?reason:'本列封满')+'</small><span class="arr">↗</span></button>';
    }).join('');
    else controls+='<p class="helper">本手结束后轮到你。</p>';
  }
  $('liveControls').innerHTML=controls;
  const opening=study?'眼前两枚 4：补进 A 列能成三枚，落到 B 列可消去对面的一对。':'双方从空盘开始。任一方填满九格后，比总分。';
  $('status').innerHTML='<h3 class="section-name last">'+(n?(preview?'上一步':'最近一轮'):'开局提示')+'</h3>'+ (n?(preview?actionLine(n-1):pair.join('')):opening);
  $('saved').textContent=saveText||'本局会自动保存到此浏览器'; $('replay').hidden=preview||!record.moves.length;
  if(preview){
    $('prev').onclick=()=>step(-1);$('next').onclick=()=>step(1);
    $('autoReplay').onclick=toggleAuto;
    if($('examine'))$('examine').onclick=examine;
    $('resume').onclick=()=>{stopAuto();cursor=null;render();schedule();};
  }else if(done){$('reviewResult').onclick=openReplay; $('again').onclick=newMenu;}
}
function modal(title,body) {
  if(auto){stopAuto();render();}
  $('dialogTitle').textContent=title; $('dialogBody').innerHTML=body;
  if(!$('dialog').open) $('dialog').showModal();
}
function newMenu() {
  const seeded=crypto.getRandomValues(new Uint32Array(1))[0];
  modal('开新局','<p class="prose">自由局从空棋盘开始。相同种子会给出相同的骰序。本局棋谱可先在「棋谱」中复制。</p><label class="field">骰序种子<input id="seed" type="text" inputmode="numeric" maxlength="10" value="'+seeded+'"></label><p class="error" id="problem" role="alert"></p><div class="actions"><button class="primary" id="start">开始自由局</button><button id="study">重开「双四之争」</button></div>');
  $('start').onclick=()=>{
    const input=$('seed').value.trim(), value=Number(input);
    if(!/^\d{1,10}$/.test(input)||value>4294967295){$('problem').textContent='请输入 0 至 4294967295 的整数。';return;}
    replace(G.newRecord('duel',value));
  };
  $('study').onclick=()=>replace(G.newRecord('study'));
}
$('new').onclick=newMenu;
$('rules').onclick=()=>modal('怎么下','<div class="prose"><p><b>放骰。</b>双方轮流把当前骰放进自己的 A、B 或 C 列。每列可放三枚。</p><p><b>消点。</b>对手相同列中，点数与新骰相同的骰子全部移除。</p><p><b>组合。</b>每列按点数分别计分：同点一枚计原值，两枚计原值的四倍，三枚计九倍。例如 4、4、2 合计 18 分。</p><p><b>收桌。</b>落骰和消除结算后，只要任一方填满九格即结束；总分高者赢，同分为平。</p><p>点下方棋列或右侧落点，键盘可用 1、2、3。电脑只评估下一手六个点数的可能回应。</p></div>');
$('archive').onclick=()=>{
  modal('棋谱与存档','<p class="prose">保存下面的文字，可以恢复种子、双方走法与当前进度。载入会替换当前局。</p><label class="field">棋谱文字<textarea id="code" rows="4" spellcheck="false"></textarea></label><p id="problem" role="status"></p><div class="actions"><button id="copy">复制棋谱</button><button id="import">载入此谱</button><button id="watch">逐手回看</button></div>');
  $('code').value=JSON.stringify(record);
  $('copy').onclick=async()=>{try{await navigator.clipboard.writeText($('code').value);$('problem').textContent='已复制。';}catch{$('code').select();$('problem').textContent='已选中，可用系统复制操作保存。';}};
  $('import').onclick=()=>{try{replace(G.validate(JSON.parse($('code').value)));}catch{$('problem').textContent='棋谱无效：请检查版本、种子和走法。当前局仍可继续。';}};
  $('watch').onclick=openReplay;
};
$('replay').onclick=openReplay;
document.addEventListener('click',e=>{const b=e.target.closest('[data-lane]');if(b&&!b.disabled)play(Number(b.dataset.lane));});
document.addEventListener('keydown',e=>{
  if($('dialog').open||e.altKey||e.ctrlKey||e.metaKey||e.repeat)return;
  if(/^[123]$/.test(e.key)){e.preventDefault();play(Number(e.key)-1);}
  if(cursor!==null&&['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();step(e.key==='ArrowLeft'?-1:1);}
});
window.addEventListener('storage',ev=>{if(ev.key===key&&ev.newValue)try{
  record=G.validate(JSON.parse(ev.newValue));stopAuto();cursor=null;render();schedule();
}catch{}});
render(); schedule();
