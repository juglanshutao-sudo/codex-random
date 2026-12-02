'use strict';
const E=window.Lot, $=id=>document.getElementById(id);
const saveKey='last-lot-catalogue-v1';
const esc=value=>String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const num=n=>String(n).padStart(2,'0');
let game=E.newSale('KILN-007'), savedText='本机自动保存', cursor=0;
try {const raw=localStorage.getItem(saveKey);if(raw)game=E.restore(JSON.parse(raw));}
catch {savedText='存档读取失败，已打开初始场次';}
function save(){
  try{localStorage.setItem(saveKey,JSON.stringify(E.record(game)));savedText='已保存到本机';}
  catch{savedText='本机存储不可用，可导出存档';}
}
function lotRow(id,pos,tag){
  const l=E.lots[id];return '<div class="catalog-item"><span class="order">'+num(pos+1)+'</span><img class="thumb" src="assets/lot-'+id+'.webp" alt=""><div><b>'+l.name+'</b><small>'+E.glazes[l.glaze]+' · '+E.forms[l.form]+' · '+l.base+' 分</small></div><span>'+tag+'</span></div>';
}
function trail(s){
  return s.trail.length?s.trail.slice(-4).map(t=>E.seats[t.seat]+(t.amount?' '+t.amount:' 退场')).join('　→　'):'尚未有人举牌';
}
function bidBook(events) {
  if (!events.length) return '<p class="dim">本件尚未有人举牌。</p>';
  return '<ol class="bid-book" aria-label="完整逐笔竞价">' + events.map((event,index) =>
    '<li><span class="book-no">'+num(index+1)+'</span><b>'+E.seats[event.seat]+'</b><span>'+
    (event.amount?'举牌 <strong>'+event.amount+'</strong> 枚':'退出本件')+'</span></li>'
  ).join('') + '</ol>';
}
function balanceScore(s,seat) {
  return s.cash[seat]+' 枚 → '+E.live(s,seat).reserve+' 分';
}
function history(round) {
  const sale=game.sales[round], id=game.order[round], events=sale?sale.trail:game.trail;
  const owner=sale?(sale.seat<0?'流拍':E.seats[sale.seat]+'以 '+sale.price+' 枚买入'):'竞拍进行中';
  const options=game.order.slice(0,game.round+1).map((id,i)=>
    '<option value="'+i+'" '+(round===i?'selected':'')+'>LOT '+num(i+1)+' · '+E.lots[id].name+'</option>'
  ).join('');
  const nav='<div class="book-nav"><label>选择拍品 <select id="book-round">'+options+'</select></label>'+
    '<button class="ui-btn" data-history="'+(round-1)+'" '+(round===0?'disabled':'')+'>上一件</button>'+
    '<button class="ui-btn" data-history="'+(round+1)+'" '+(round===game.round?'disabled':'')+'>下一件</button></div>';
  $('modal-title').textContent='逐件竞价簿';
  $('modal-body').className='dialog-content';
  $('modal-body').innerHTML=nav+lotRow(id,round,owner)+'<h3>完整竞价 · '+events.length+' 笔</h3>'+bidBook(events);
  if(!$('modal').open)$('modal').showModal();
  $('modal').scrollTop=0;
}
function mandate(s,l,sold) {
  const counts=E.live(s,0).counts, sets=Math.min(...counts);
  const missing=E.glazes.filter((_,i)=>counts[i]===sets);
  const needed=missing.join('、');
  const futureId=s.order[s.round+1], next=futureId===undefined?null:E.lots[futureId];
  const projection=sold?'已成套 '+sets+' 组':(E.marginal(s,0,l.id)>l.base?'拿下本件即成一套，另得 9 分':'下一套还缺 '+needed);
  return '<div class="mandate"><div class="mandate-line"><b>三釉委托</b><span>'+projection+'</span></div>'+
    '<button class="next-preview" data-open="catalog">'+(next?'下件 '+next.name+' · '+E.glazes[next.glaze]:'末件 · 查看全册')+' <span>↗</span></button></div>';
}
function switchboard(s,l,sold) {
  const sale=sold?s.sales.at(-1):null;
  const owner=sale?(sale.seat<0?'流拍':E.seats[sale.seat]):'';
  const amount=s.price+1, cash=s.cash[0];
  const controls=sold?
    '<button class="primary" data-act="next">'+(s.round===8?'查看总分':'下一件拍品')+' →</button><button class="pass" data-open="ledger">查看成交单</button>':
    '<button class="primary" data-act="bid" '+(cash<amount?'disabled':'')+'>举牌 '+amount+' 枚 →</button><button class="secondary" data-act="jump" '+(cash<s.price+3?'disabled':'')+'>跳价至 '+(s.price+3)+'</button><button class="pass" data-act="pass">弃拍</button>';
  const tip=sold?('本件'+(sale.seat<0?'无人买入':'已计入'+owner+'的收藏')+'。'):
    ('你的余额 '+cash+' 枚　·　买入增加 '+E.marginal(s,0,l.id)+' 收藏分');
  const signal=sold?owner:s.leader<0?'轮到你举牌':E.seats[s.leader]+' 领先';
  const logLink=s.trail.length?'<button class="history-link" data-history="'+s.round+'">全部 '+s.trail.length+' 笔 ↗</button>':'';
  return '<section class="spread"><figure class="plate"><img src="assets/lot-'+l.id+'.webp" alt="'+E.glazes[l.glaze]+l.name+'，高 '+l.height+' 厘米"><div class="stage-meta"><b>LOT '+num(s.round+1)+' / 09</b><span>Plate '+String.fromCharCode(65+l.id)+'</span></div><figcaption class="plate-caption"><span>Stoneware study</span><span>H. '+l.height+' cm</span></figcaption></figure>'+
    '<section class="auction"><div class="kicker"><i class="dot"></i>'+(sold?'已落槌':'正在竞拍')+'　/　LOT '+num(s.round+1)+'</div><h2 class="lot-name">'+l.name+'</h2><div class="subtitle">'+l.en+'</div>'+
    '<div class="traits"><span class="chip"><i class="glaze g'+l.glaze+'"></i>'+E.glazes[l.glaze]+'</span><span>'+E.forms[l.form]+'类</span><span>底分 '+l.base+'</span></div>'+
    '<div class="quote"><strong class="price">'+(sold?s.price:s.price||1)+'</strong><div class="quotedetail"><b>'+(sold?'成交价':s.price?'当前叫价':'起拍价')+' · 枚</b><small>'+signal+'</small></div></div>'+
    '<div class="bid-trail"><span>'+trail(s)+'</span>'+logLink+'</div><div class="actions">'+controls+'</div><p class="tip">'+tip+'</p>'+mandate(s,l,sold)+'</section></section>';
}
function finalShelf(s) {
  const before=[], groups=[];
  for(const id of s.items[0]){
    const previous=E.portfolio(0,before,0).bonus;
    before.push(id);
    if(E.portfolio(0,before,0).bonus>previous)groups.push(id);
  }
  const tiles=s.items[0].map(id=>{
    const lot=E.lots[id],round=s.order.indexOf(id),finish=groups.includes(id);
    return '<button class="shelf-item" data-history="'+round+'" aria-label="查看'+lot.name+'竞价簿"><img alt="" src="assets/lot-'+id+'.webp"><span><b>'+lot.name+'</b><small>'+E.glazes[lot.glaze]+(finish?' · 成套 +9':' · '+lot.base+' 底分')+'</small></span></button>';
  }).join('');
  return '<section class="shelf"><div class="shelf-label">你的入藏 <b>'+s.items[0].length+' 件</b><small>'+groups.length+' 套三釉</small></div><div class="shelf-items">'+
    (tiles||'<p>本场没有入藏，余款按两枚一分结算。</p>')+'</div></section>';
}
function result(s) {
  const scores=[0,1,2].map(seat=>({seat,...E.live(s,seat)})).sort((a,b)=>b.total-a.total);
  const top=scores.filter(x=>x.total===scores[0].total).map(x=>E.seats[x.seat]);
  const rows=scores.map(v=>'<div class="result-row"><span>'+num(1+scores.filter(x=>x.total>v.total).length)+'</span><div><b>'+E.seats[v.seat]+'</b><small>拍品 '+v.base+' 分　组合 '+v.bonus+' 分　余款折分 '+balanceScore(s,v.seat)+'</small></div><strong>'+v.total+' 分</strong></div>').join('');
  return '<section class="final"><div class="mono">FINAL ACCOUNT / 拍卖结算</div><h2>Under the hammer.</h2><p>'+top.join('、')+(top.length>1?' 并列获胜':' 赢得本场')+' · 九件拍品已结算</p>'+rows+finalShelf(s)+'<div class="actions"><button class="primary" data-open="replay">逐步回放</button><button class="secondary" data-open="session">再开一场</button></div></section>';
}
function render(){
  const s=game,l=E.lots[s.order[s.round]];
  $('code').textContent=s.seed;$('saved').textContent=savedText;
  $('board').innerHTML=s.phase==='end'?result(s):switchboard(s,l,s.phase==='sold');
  const future=s.order.slice(s.round+1,s.round+4);
  $('queue').innerHTML=future.length?future.map((id,i)=>{const a=E.lots[id];return '<div class="queue-item"><span class="order">'+num(s.round+i+2)+'</span><img class="thumb" src="assets/lot-'+id+'.webp" alt=""><span class="q-name">'+a.name+'<small>'+a.en+'</small></span><span class="q-meta">'+E.glazes[a.glaze]+' · '+a.base+' 分</span></div>';}).join(''):'<p class="tip">已到图录末页。</p>';
  $('seats').innerHTML=E.seats.map((name,i)=>'<div class="seat seat-'+i+'"><span class="seat-id">'+['A','B','C'][i]+'</span><div><b>'+name+'</b><small>'+E.rules[i]+'</small></div><span class="balance">'+s.cash[i]+'<small>枚余额</small></span></div>').join('');
}
function summary(s){
  return '<table><thead><tr><th>席位</th><th>本体</th><th>组合</th><th>余款折分</th><th>总分</th></tr></thead><tbody>'+E.seats.map((n,i)=>{const v=E.live(s,i);return '<tr><td>'+n+'</td><td>'+v.base+'</td><td>'+v.bonus+'</td><td>'+balanceScore(s,i)+'</td><td>'+v.total+'</td></tr>';}).join('')+'</tbody></table>';
}
function replay(){
  const data=E.record(game),s=E.restore({...data,actions:data.actions.slice(0,cursor)}),l=E.lots[s.order[s.round]],a=data.actions[cursor-1];
  const event=cursor===0?'开场':a==='next'?(s.phase==='end'?'最终结算':'翻至下一件'):a==='pass'?'你弃拍':'你举牌 '+a+' 枚';
  const stepControls='<div class="replay-ctrl"><button data-step="first" '+(!cursor?'disabled':'')+'>开场</button><button data-step="-1" '+(!cursor?'disabled':'')+'>← 上一步</button><button data-step="1" '+(cursor===data.actions.length?'disabled':'')+'>下一步 →</button><button data-step="last" '+(cursor===data.actions.length?'disabled':'')+'>当前</button></div>';
  const ends=[];
  data.actions.forEach((act,index)=>{if(act==='next')ends.push(index);});
  if(ends.length<=game.round)ends.push(data.actions.length);
  const jump='<label class="replay-jump">跳至拍品最后记录 <select id="replay-round"><option value="" disabled selected>选择拍品…</option>'+ends.map((step,i)=>'<option value="'+step+'">LOT '+num(i+1)+' · '+E.lots[s.order[i]].name+'</option>').join('')+'</select></label>';
  const sale=s.sales[s.round];
  const outcome=sale?(sale.seat<0?'流拍':E.seats[sale.seat]+' · '+sale.price+' 枚成交'):'在拍';
  return '<p><b>第 '+cursor+' / '+data.actions.length+' 步</b>　'+event+'</p>'+stepControls+jump+
    lotRow(l.id,s.round,outcome)+summary(s)+
    '<h3>截至此步的完整竞价 · '+s.trail.length+' 笔</h3>'+bidBook(s.trail);
}
function dialog(kind){
  const s=game;let title,body;
  if(kind==='rules'){
    title='竞拍规则';body='<ol><li>九件窑器依次拍卖。三席各持 36 枚，你先举牌，对手按顺序加价，也可能退场。举牌后仍可能被超越。</li><li>每次至少加一枚。跳价可直接加三枚。弃拍会退出本件，下一件重新入场。最后的领先者以叫价成交。</li><li>底分与组合分相加，再加每两枚余款折算的一分。九件后比较总分，同分共享名次。</li></ol><h3>三席的组合委托</h3>'+E.seats.map((n,i)=>'<p><b>'+n+'</b>　'+E.rules[i]+'。</p>').join('')+'<p class="dim">同件可计入底分和一份组合。查看完整图录，预先判断下一次补齐组合的机会。</p>';
  }else if(kind==='catalog'){
    title='本场完整图录';body=s.order.map((id,i)=>{const r=s.sales[i];return lotRow(id,i,r?(r.seat<0?'流拍':E.seats[r.seat]+' · '+r.price+' 枚'):i===s.round?'在拍':'待拍');}).join('');
  }else if(kind==='ledger'){
    title='收藏与成交';body=summary(s)+E.seats.map((n,i)=>'<p><b>'+n+'</b>　'+(s.items[i].map(id=>E.lots[id].name).join('、')||'尚未入藏')+'</p>').join('')+'<h3>成交记录</h3>'+(s.sales.length?s.sales.map((r,i)=>'<button class="ledger-sale" data-history="'+i+'">'+lotRow(r.id,i,(r.seat<0?'流拍':E.seats[r.seat]+' · '+r.price+' 枚')+' ↗')+'</button>').join(''):'<p>首件落槌后记录成交。</p>')+'<button class="ui-btn" data-open="replay">逐步回放</button>';
  }else if(kind==='replay'){
    title='本场逐步回放';cursor=0;body=replay();
  }else{
    title='场次与存档';body='<p>当前场次 <b>'+esc(s.seed)+'</b>。存档记录种子与每一步操作，可在其他设备继续或回放。</p><div class="actions"><button class="ui-btn" data-session="export">导出 JSON 存档</button><button class="ui-btn" data-session="import">导入存档</button><button class="ui-btn" data-open="replay">逐步回放</button></div><input type="file" hidden id="import" accept=".json,application/json"><h3>重新开场</h3><p>输入同一种子可重玩相同目录。开场或导入会替换当前本机进度，可先导出保存。</p><label>场次种子　<input type="text" id="seed" maxlength="40" value="'+esc(s.seed)+'"></label><div class="actions"><button class="primary" data-session="restart">按种子开场</button><button class="ui-btn" data-session="random">随机新场</button></div><p id="message" role="status"></p>';
  }
  $('modal-title').textContent=title;$('modal-body').className='dialog-content';$('modal-body').innerHTML=body;
  if(!$('modal').open)$('modal').showModal();
  $('modal').scrollTop=0;
}
function activate(event){
  const b=event.target.closest('button');if(!b||b.disabled)return;
  if(b.id==='close')return $('modal').close();
  if(b.hasAttribute('data-history'))return history(Number(b.dataset.history));
  if(b.dataset.open)return dialog(b.dataset.open);
  if(b.dataset.act){
    const k=b.dataset.act,action=k==='bid'?game.price+1:k==='jump'?game.price+3:k;
    E.apply(game,action);save();render();$('notice').textContent='第 '+(game.round+1)+' 件。'+trail(game)+(game.phase==='sold'?'，已落槌。':'。');
    document.querySelector('#board .actions button:not(:disabled)')?.focus({preventScroll:true});
  }
  if(b.dataset.step){
    const mode=b.dataset.step;cursor=mode==='first'?0:mode==='last'?game.actions.length:cursor+Number(mode);
    $('modal-body').innerHTML=replay();$('modal-body').querySelector('[data-step="'+mode+'"]:not(:disabled)')?.focus();
  }
  if(b.dataset.session==='export'){
    const blob=new Blob([JSON.stringify(E.record(game),null,2)],{type:'application/json'}),url=URL.createObjectURL(blob);
    const a=document.createElement('a');a.href=url;a.download='last-lot-save.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  if(b.dataset.session==='import')$('import').click();
  if(['random','restart'].includes(b.dataset.session)){
    const seed=b.dataset.session==='random'?'KILN-'+crypto.getRandomValues(new Uint32Array(1))[0].toString(36).toUpperCase():$('seed').value.trim();
    try{game=E.newSale(seed);save();render();$('modal').close();window.scrollTo(0,0);}catch(e){$('message').textContent=e.message;}
  }
}
document.addEventListener('click',activate);
document.addEventListener('change',async e=>{
  if(e.target.id==='book-round'){history(Number(e.target.value));$('book-round').focus();return;}
  if(e.target.id==='replay-round'){cursor=Number(e.target.value);$('modal-body').innerHTML=replay();$('replay-round').focus();return;}
  if(e.target.id!=='import'||!e.target.files.length)return;
  try{
    const file=e.target.files[0];if(file.size>32768)throw Error('存档超过 32 KB');
    const restored=E.restore(JSON.parse(await file.text()));game=restored;save();render();$('modal').close();window.scrollTo(0,0);
  }catch(err){$('message').textContent='导入失败：'+err.message;e.target.value='';}
});
render();
