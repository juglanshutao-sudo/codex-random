'use strict';
const E=Estuary, $=id=>document.getElementById(id), KEY='pocket-estuary-campaign-v1';
const html=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const signed=n=>(n>=0?'+':'')+n;
const who=k=>k==='player'?'你':k==='rival'?'对岸商行':'无人';
let state=E.create('鹭湾-07'), saved=true, notice='', restoreFailed=false;
try { const raw=localStorage.getItem(KEY); if(raw) state=E.restore(JSON.parse(raw)); }
catch { notice='旧记录无法读取。可以从备份导入，开始操作会保存当前新航次。'; restoreFailed=true; }
function persist(){try{localStorage.setItem(KEY,JSON.stringify(E.pack(state)));saved=true;restoreFailed=false;}catch{saved=false;notice='浏览器不能自动存档。请从「存档 / 新局」导出记录。';}}
const fprice=(c,day,market)=>E.price(c.fish,day-c.landed,market);
function trade(){
  const s=state,t=s.player,m=s.lot,f=E.FISH[m.fish],box=$('trade');
  const funds='<div class="funds"><span>我的现金 <b>'+t.cash+' 币</b></span><span>对岸现金 <b>'+s.rival.cash+' 币</b></span></div>';
  if(s.phase==='bid'){
    const max=E.maxBid(s),valuation=E.valuation(s.day,m,t),value=valuation.worth,offer=Math.min(max,Math.floor(value*.72));
    box.innerHTML='<h2 id="actiontitle">密封报价</h2><p class="note">'+(max===0?'本日现金或空舱不足，只能弃标。':'为整批 '+m.qty+' 箱出一个总价。出价高者得货，赢家支付自己的报价。')+'</p>'+funds+'<div class="entry"><label for="bid">整批报价</label><button class="step" id="minus" aria-label="减一币">−</button><input id="bid" type="number" inputmode="numeric" min="0" max="'+max+'" step="1" value="'+offer+'"><button class="step" id="plus" aria-label="加一币">+</button></div><div class="meta"><span><button class="linkbtn calc" id="calc">整批估值 '+value+' 币</button> · 平手'+(m.priority==='player'?'你':'对岸')+'优先</span><button class="linkbtn" id="pass">本轮弃标</button></div><button class="go wide" id="submit"><span>封存并开标</span><span aria-hidden="true">→</span></button><p class="small" id="msg"></p>';
    $('calc').onclick=()=>modal('整批估值','<h3>'+f.name+' · '+m.qty+' 箱</h3><p>今天预计可卖 '+valuation.immediate+' 箱，每箱 '+valuation.fresh+' 币。余下 '+(m.qty-valuation.immediate)+' 箱，每箱按 '+valuation.carry+' 币估算。合计 '+value+' 币。</p><p>可调的起始价按估值的 72% 取整，并受你手头现金与可用舱位限制。余货以后能否卖出，取决于买单、价格和保鲜期。</p>');
    function adjust(n){const v=Number($('bid').value)||0;$('bid').value=Math.min(max,Math.max(0,v+n));}
    $('minus').onclick=()=>adjust(-1);$('plus').onclick=()=>adjust(1);
    function submit(b){try{E.seal(s,b);notice='';persist();render();focusAction();}catch(err){$('msg').textContent=err.message;}}
    $('submit').onclick=()=>submit($('bid').value===''?NaN:$('bid').valueAsNumber);$('pass').onclick=()=>submit(0);
    $('bid').onkeydown=e=>{if(e.key==='Enter') $('submit').click();};
  }else if(s.phase==='sell'){
    const rec=s.pending,max=Math.min(t.stock.length,m.demand);
    box.innerHTML='<h2 id="actiontitle">'+(rec.winner==='player'?'你拿下了这批鱼':rec.winner==='rival'?'对岸拿下这批鱼':'本批流拍')+'</h2><p class="note">你的报价 '+rec.bid+' 币，对岸 '+rec.plan.bid+' 币。'+(rec.bid===rec.plan.bid&&rec.bid>0?'按同价优先权成交。':'')+'</p>'+funds+(max?'<div class="entry"><label for="sell">按入舱顺序出货</label><select id="sell">'+Array.from({length:max+1},(_,i)=>'<option value="'+i+'" '+(i===max?'selected':'')+'>'+i+' 箱</option>').join('')+'</select></div>':'<div class="receipt">冷藏舱为空，今日没有鱼货可售。</div>')+'<p class="small" id="quote"></p><button class="go wide" id="close"><span>'+(s.day===E.DAYS?(max?'出货并结算航次':'结算航次'):(max?'出货并收市':'收市'))+'</span><span aria-hidden="true">→</span></button>';
    function quote(){let q=max?+$('sell').value:0; const revenue=t.stock.slice(0,q).reduce((n,c)=>n+fprice(c,s.day,m.market),0); const expires=t.stock.slice(q).filter(c=>s.day-c.landed+1>=E.FISH[c.fish].life).length;$('quote').textContent='可收 '+revenue+' 币 · 今夜将损耗 '+expires+' 箱'+(s.day===E.DAYS?' · 剩余可用鱼货每箱清算 1 币':'');}
    if(max){$('sell').onchange=quote;quote();}else{$('quote').hidden=true;}$('close').onclick=()=>{E.close(s,max?+$('sell').value:0);notice='';persist();render();focusAction();};
  }else{
    const p=t.cash-E.CAPITAL,r=s.rival.cash-E.CAPITAL;
    box.innerHTML='<h2 id="actiontitle">'+(p>r?'你赢下了这次航季':p===r?'两岸商行平局':'对岸赢下了这次航季')+'</h2><div class="profit">'+signed(p)+' 币</div><p class="note">你的净利 · 对岸净利 '+signed(r)+' 币</p>'+funds+'<p class="small">入货 '+t.paid+' 币 · 回款 '+t.revenue+' 币 · 损耗 '+t.spoil+' 箱</p><button class="go wide" id="inspect"><span>回看八日账本</span><span aria-hidden="true">→</span></button><button class="linkbtn" id="again">开启新航次</button>';
    $('inspect').onclick=()=>ledger();$('again').onclick=management;
  }
}
function focusAction(){const a=$('actiontitle');a.tabIndex=-1;a.focus({preventScroll:true});}
function render(){
 const s=state,m=s.lot,f=E.FISH[m.fish];$('daynum').textContent=String(s.day).padStart(2,'0');$('lotcode').textContent='LOT '+String(s.day).padStart(3,'0');$('species').textContent=f.name+' · '+f.en;$('latin').textContent=f.latin;$('qty').textContent=m.qty+' 箱 / LOT';
 $('fish').src='assets/'+f.art+'.webp';$('fish').alt=f.name+'的版画插图';$('fresh').textContent=E.price(m.fish,0,m.market)+' 币/箱';$('demand').textContent=m.demand+' 箱';$('life').textContent=f.life+' 日';
 $('slots').textContent=s.player.stock.length+' / '+E.CAPACITY+' 箱';$('crates').innerHTML=Array.from({length:E.CAPACITY},(_,i)=>{
  const c=s.player.stock[i],age=c?s.day-c.landed:0,hot=c&&age+1===E.FISH[c.fish].life;
  return '<div class="crate '+(c?'full ':'')+(hot?'hot':'')+'">'+(c?'<strong>'+E.FISH[c.fish].name+' · '+fprice(c,s.day,m.market)+' 币</strong><span>'+(hot?'今夜到期':'已存 '+age+' 夜')+'</span>':'<span>'+String(i+1).padStart(2,'0')+'　空舱</span>')+'</div>';}).join('');
 const prev=s.logs.at(-1);$('last').textContent=notice || (prev?'第 '+prev.day+' 日收市 · 你卖出 '+prev.player.sales.length+' 箱，入账 '+prev.player.receipts+' 币，损耗 '+prev.player.aged.length+' 箱。':'鱼货依入舱顺序售出。每过一夜，每箱售价减 2 币。');$('seeddisplay').textContent='航次 '+s.seed;trade();
}
function modal(title,body){$('modalname').textContent=title;$('content').innerHTML=body;if(!$('modal').open)$('modal').showModal();}
$('dismiss').onclick=()=>$('modal').close();$('modal').onclick=e=>{if(e.target===$('modal')){const b=$('modal').getBoundingClientRect();if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)$('modal').close();}};
$('rules').onclick=()=>modal('鱼市营业规则','<h3>01 · 隐秘报价</h3><p>两家各有 60 币、六个冷藏位，连续经营八日。每日同时报价，最高价买走整批。零币代表弃标，两家都弃标则流拍。平手按当日公示的优先权成交。冷藏舱必须装得下整批。</p><h3>02 · 估算一批货</h3><p>先算现有库存占去几个买单。新货能当日卖出的按当日价计，其余按次日基准价减 2 币粗估。末日余货只值 1 币。初始报价是估值的 72%，可以改成任意合法整数。</p><h3>03 · 出货、过夜、收市</h3><p>每家各有今日公布的买单数。可卖零箱或多箱，每次先出最早到港的鱼。也可留货搏明日行情。鱼到港当天算保鲜第一日，到保鲜最后一晚即损耗。新鲜基准价为沙丁鱼 9、鲭鱼 12、鲽鱼 15 币。每日行情使三种价格同涨同落，每过一夜再减 2 币。</p><p>第八日先出货、扣除到期损耗，然后将余货每箱作价 1 币收清。最后现金减 60 即为净利，较高者胜，同额平局。</p><h3>04 · 对手与账本</h3><p>对岸商行开市即定价，只看种子、今日公告、自家现金与库存，按自己的预计收入保留利润。它总是尽量出货。开标后可以在账本查阅其参数和双方库存。新局复用种子可重玩相同行情。</p>');
function stocks(arr,d){return arr.length?arr.map(c=>E.FISH[c.fish].name+'('+Math.max(0,d-c.landed)+'夜)').join('、'):'空舱';}
function ledger(selected){
 const s=state,recs=[...s.logs,...(s.pending?[s.pending]:[])]; if(!recs.length){modal('航次账本','<p>第一份报价开封后，这里会列出双方报价、对岸估值和库存轨迹。</p>');return;}
 const i=selected??recs.length-1,r=recs[i],p=r.plan;
 let detail='<div class="ledgerdays">'+recs.map((v,k)=>'<button data-day="'+k+'" class="chip '+(k===i?'chosen':'')+'">'+v.day+' 日</button>').join('')+'</div><h3>第 '+r.day+' 日 · '+E.FISH[r.lot.fish].name+' × '+r.lot.qty+'</h3><p class="receipt">你报 '+r.bid+' 币，对岸报 '+p.bid+' 币。'+(r.winner?who(r.winner)+'得货。':'双方弃标。')+'</p><h3>对岸如何报价</h3><p>预算 '+p.budget+' 币，空舱 '+p.free+' 位。预计即售 '+p.immediate+' 箱 × '+p.fresh+' 币，留存 '+(r.lot.qty-p.immediate)+' 箱 × '+p.carry+' 币，合计 '+p.worth+' 币。取 '+p.margin+'% 后向下取整，再受现金与舱容限制，封存 '+p.bid+' 币。</p>';
 for(const [k,label] of [['player','你的商行'],['rival','对岸商行']]){const t=r[k];detail+='<h3>'+label+'</h3><p>开市 '+r.before[k].cash+' 币 · '+stocks(r.before[k].stock,r.day)+'</p>'+(t?'<p>卖 '+t.sales.length+' 箱收入 '+t.receipts+' 币，损耗 '+t.aged.length+' 箱，清算 '+t.salvage.length+' 箱。收市 '+t.after.cash+' 币 · '+stocks(t.after.stock,r.day+1)+'</p>':'<p>等待收市。</p>');}
 if(r.player) detail+='<hr><h3>若当天换个报价</h3><p>重算这一天，按当日买单尽量出货。实际航次会保留。</p><div class="actions"><label for="trial">假设报价</label><input id="trial" type="number" min="0" step="1" value="'+r.bid+'"><button id="compare" class="secondary">试算收市</button></div><p id="trialresult" role="status"></p>';
 modal('航次账本',detail);$('content').querySelectorAll('[data-day]').forEach(b=>b.onclick=()=>ledger(+b.dataset.day));
 if(r.player){
   $('compare').onclick=()=>{
     const replay=E.restore({...E.pack(s),actions:s.actions.slice(0,i)});
     try{
       E.seal(replay,$('trial').valueAsNumber);
       const winner=replay.pending.winner;
       E.close(replay,Math.min(replay.player.stock.length,replay.lot.demand));
       $('trialresult').textContent=(winner?who(winner)+'得货':'本批流拍')+'。假设收市 '+replay.player.cash+' 币、留仓 '+replay.player.stock.length+' 箱。较实际收市现金 '+signed(replay.player.cash-r.player.after.cash)+' 币。';
     }catch(err){$('trialresult').textContent=err.message;}
   };
 }
}
$('journal').onclick=()=>ledger();
function management(){
 modal('存档与新航次','<h3>当前航次 · '+html(state.seed)+'</h3><p>'+(restoreFailed?'旧存档读取失败。':saved?'每次开标、收市后自动保存至当前浏览器。':'当前浏览器不能保存。')+'导出的 JSON 可在另一浏览器继续相同航次。</p><div class="actions"><button class="secondary" id="export">导出航次</button><button class="secondary" id="import">导入航次</button><input type="file" id="file" hidden accept=".json,application/json"></div><hr><h3>开启新航次</h3><p>同一种子会得到相同的鱼货、买单和报价策略。开始新局或成功导入会替换当前自动存档。</p><div class="actions"><label for="seed">种子</label><input id="seed" maxlength="48" value="'+html(state.seed)+'"><button class="go" id="new">开始新局</button></div><p id="error" role="status" class="error"></p>');
 $('export').onclick=()=>{const blob=new Blob([JSON.stringify(E.pack(state),null,2)],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='pocket-estuary-voyage.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);};
 $('import').onclick=()=>$('file').click(); const commit=s=>{state=s;notice='';persist();$('modal').close();render();focusAction();};
 $('file').onchange=async e=>{try{const f=e.target.files[0];if(!f)return;if(f.size>10000)throw new Error('航次文件超过 10 KB。');const s=E.restore(JSON.parse(await f.text()));commit(s);}catch(err){$('error').textContent='导入失败，当前航次已保留。'+err.message;e.target.value='';}};
 $('new').onclick=()=>{try{commit(E.create($('seed').value.trim()));}catch(err){$('error').textContent=err.message;}};
}
$('manage').onclick=management;render();
