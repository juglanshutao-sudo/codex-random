'use strict';
const G=Posthouses, $=id=>document.getElementById(id);
const meta=[['A','LIGHTHOUSE','Cape Pine','coast'],['B','WATER MILL','Fir Mill','mill'],['C','OBSERVATORY','Cloud Ridge','summit']];
const STORE='north-coast-posts-v1';
let log=G.record(), state=G.state(log), draft=[0,0,0], reveal=false, replay=0, storeFailed=false;
function persist() {
  try { localStorage.setItem(STORE,JSON.stringify({log,draft,reveal})); }
  catch {storeFailed=true; $('status').textContent='浏览器无法存档。可以导出战报留存。';}
}
function restore() {
  let value;
  try {value=localStorage.getItem(STORE);} catch {storeFailed=true;return;}
  if(!value) return;
  try {
    const saved=JSON.parse(value), computed=G.state(saved.log);
    if(!G.validBid(saved.draft,computed.desk?.capacity[0]??8) && !saved.reveal) throw Error();
    log=G.record(saved.log.seed,saved.log.policy); log.bids=saved.log.bids;
    state=computed; reveal=Boolean(saved.reveal && state.history.length) || state.done;
    draft=reveal ? [0,0,0] : [...saved.draft];
  } catch { $('status').textContent='本地存档损坏，已打开初始局。'; }
}
function text(id,value){$(id).textContent=value;}
function finishLabel() {return state.score[0]===state.score[1]?'两局平手':state.score[0]>state.score[1]?'青燕胜出':'朱鹭胜出';}
function winner(h,i){return h.outcomes[i]>0?'青燕送达':h.outcomes[i]<0?'朱鹭送达':h.round===6?'封存未送':'延至下班';}
function render() {
  const entry=reveal ? state.history.at(-1):state.desk;
  text('round-text','班次 '+String(entry.round).padStart(2,'0')+' / 06');
  text('stage-title',reveal ? (state.done?finishLabel():'本班揭单') : '分配脚力');
  text('you',String(state.score[0]).padStart(2,'0')); text('them',String(state.score[1]).padStart(2,'0'));
  $('progress').innerHTML=Array.from({length:6},(_,i)=>'<i class="mark '+(i+1<entry.round?'past':i+1===entry.round?'now':'')+'"></i>').join('');
  $('board').innerHTML=meta.map(([letter,english,place,art],i)=>{
    const controls=reveal?'<span class="label">本线回执</span><b class="result">'+winner(entry,i)+'</b>':
      '<span class="label">你的脚力</span><div class="step"><button aria-label="减少'+G.routes[i]+'脚力" data-step="-1" data-i="'+i+'">−</button><span class="count"><small>派</small><b id="bid-'+i+'"></b><small>点</small></span><button aria-label="增加'+G.routes[i]+'脚力" data-step="1" data-i="'+i+'">+</button></div>';
    return '<article class="ticket"><div class="ticket-top"><span class="route-tag">'+letter+' / '+english+'</span><span class="serial">邮路 '+letter+'</span></div><div class="stamp"><img src="art/'+art+'.webp" alt=""></div><div class="info"><div class="title-info"><h3>'+G.routes[i]+'</h3><span class="place">'+place+'</span></div><div class="prize"><strong>'+entry.loads[i]+'</strong><small>件</small></div></div><div class="arrival">'+(reveal?'你 '+entry.bid[i]+' 点 · 对手 '+entry.rival[i]+' 点':'新到 '+entry.fresh[i]+' · 积件 '+entry.carry[i])+'</div><div class="bidline">'+controls+'</div></article>';
  }).join('');
  text('identity','局号 '+log.seed+'　·　朱鹭采用'+G.policies[log.policy][0]);
  if(reveal){
    text('meter-title',state.done?'六班合计':'本班送达');
    $('meter').innerHTML='<b>青燕 '+(state.done?state.score[0]:entry.gains[0])+'　朱鹭 '+(state.done?state.score[1]:entry.gains[1])+'</b>';
    text('load-note',state.done?'最后封存 '+G.sum(state.carry)+' 件。':'下一班脚力上限　你 '+entry.afterCapacity[0]+' · 对手 '+entry.afterCapacity[1]);
    text('advance',state.done?'翻阅整局战报 ↗':'下一班 →');
    text('commit-note',state.done?'查看逐班记录或重玩此局':'平手的信件留在原路线');
  } else updateDraft();
  if(storeFailed) text('status','浏览器无法存档。可以导出战报留存。');
}
function updateDraft() {
  const cap=state.desk.capacity[0], total=G.sum(draft), left=cap-total;
  draft.forEach((n,i)=>text('bid-'+i,n));
  document.querySelectorAll('[data-step]').forEach(b=>b.disabled=Number(b.dataset.step)<0?draft[+b.dataset.i]===0:left===0);
  text('meter-title','剩余脚力 / 本班上限');
  $('meter').innerHTML=Array.from({length:cap},(_,i)=>'<i class="pip '+(i<left?'full':'')+'"></i>').join('')+' <b>'+left+' / '+cap+'</b>';
  const tired=G.fatigue(draft);
  text('load-note',state.desk.round===6?'末班派送，平手积件将封存。':'单线超过 3 点会疲劳。按此派单，下班可用 '+(8-tired)+' 点。');
  text('advance',total?'封单对投 →':'全线休息 →');
  text('commit-note',total?'已派 '+total+' 点 · 可留力不派':'先点 + 派脚力，或休息一班');
}
function show(title,body) {
  text('dlg-title',title); $('dlg-body').innerHTML=body;
  if(!$('dialog').open) $('dialog').showModal();
}
function reset(next) {
  log=next; state=G.state(log); draft=[0,0,0]; reveal=state.done; replay=0;
  $('dialog').close(); text('status','');persist();render();
}
function rules(){
  show('怎样赢下投递赛','<p>六班结束，累计送达信件较多的一方获胜。同分则平局。</p><h3>01　秘密派单</h3><p>每班基础有 8 点脚力，点击三站的 + 或 − 分配，允许不花完，也可以全线休息。对手在你封单前已锁定部署。</p><h3>02　同时揭单</h3><p>逐站比较点数。较高的一方拿走该站全部信件，两方相同则全部积至该站下一班。末班平手的信件封存，双方均不得分。</p><h3>03　当心疲劳</h3><p>下一班从 8 点开始，扣掉本班最重路线超过 3 点的部分。一次投入 6 点，下班只有 5 点。未用脚力不会累积。</p><h3>本局对手 · '+G.policies[log.policy][0]+'</h3><p>'+G.policies[log.policy][1]+'</p>');
}
function setup(){
  show('换局 / 读档','<div class="fields"><label>局号<input id="seed" maxlength="24" autocomplete="off" value="'+log.seed+'"></label><label>朱鹭邮局的策略<select id="policy">'+Object.entries(G.policies).map(([key,v])=>'<option value="'+key+'" '+(key===log.policy?'selected':'')+'>'+v[0]+'</option>').join('')+'</select></label></div><p class="hint" id="policy-tip"></p><div class="modal-row"><button id="new-seed">随机局号</button><button id="start">按此设置开局</button></div><h3>恢复投递战报</h3><p class="hint">载入本作导出的 JSON。未完局可接着玩。开局或读档会替换当前进度。</p><div class="fields"><input id="import" aria-label="选择战报" type="file" accept=".json,application/json"></div><p id="error" class="err" role="status"></p>');
  const hint=()=>text('policy-tip',G.policies[$('policy').value][1]); hint();$('policy').onchange=hint;
  $('new-seed').onclick=()=>{$('seed').value='NC-'+crypto.getRandomValues(new Uint32Array(1))[0].toString(36).toUpperCase();};
  $('start').onclick=()=>{try{reset(G.record($('seed').value.trim().toUpperCase(),$('policy').value));}catch(e){text('error',e.message);}};
  $('import').onchange=async e=>{
    try{
      const f=e.target.files[0]; if(!f) return;
      if(f.size>100000) throw Error('文件超出 100 KB。');
      const data=JSON.parse(await f.text()); G.state(data);
      const next=G.record(data.seed,data.policy); next.bids=data.bids; reset(next);
      text('status','已载入 '+next.bids.length+' 班记录。');
    }catch(err){text('error','无法读档。'+(err instanceof SyntaxError?'JSON 格式错误。':err.message));}
  };
}
function exportLog(){
  const blob=new Blob([JSON.stringify(G.report(log),null,2)+'\n'],{type:'application/json'});
  const url=URL.createObjectURL(blob), a=document.createElement('a'); a.href=url; a.download='north-coast-'+log.seed+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function transferForm(h) {
  const names=[...G.routes,'剩余脚力'];
  const options=G.transferOptions(h);
  return '<details class="whatif"><summary>复盘实验 · 移动一点脚力</summary><label>把 1 点从<select id="trial">'+options.map((o,i)=>'<option value="'+i+'">'+names[o.from]+' → '+names[o.to]+'</option>').join('')+'</select></label><p id="forecast" aria-live="polite"></p><p class="hint">固定对手本班派单，仅推算这一班。</p></details>';
}
function writeTrial(h) {
  const opt=G.transferOptions(h)[+$('trial').value];
  const ends=opt.outcomes.map((v,i)=>v===h.outcomes[i]?null:G.routes[i]+'改为'+(v===1?'青燕送达':v===-1?'朱鹭送达':h.round===6?'封存':'延班')).filter(Boolean);
  const allocation=opt.bid.join(' / ');
  text('forecast','试派 '+allocation+' 点：青燕 '+opt.gains[0]+' 件、朱鹭 '+opt.gains[1]+' 件（原为 '+h.gains.join(' / ')+'）。'+(ends.length?ends.join('，'):'三站归属相同')+'。'+(h.round<6?'下班你的上限 '+opt.nextCapacity+' 点。':''));
}
function ledger(){
  const hist=state.history;
  if(hist.length) replay=Math.min(Math.max(0,replay),hist.length-1);
  const h=hist[replay];
  let body='<p><b>'+log.seed+' · '+G.policies[log.policy][0]+'</b>　'+(state.done?finishLabel():'已封 '+hist.length+' / 6 班')+'</p>';
  if(h) {
    body+='<div class="modal-row"><button id="prev" '+(replay===0?'disabled':'')+'>← 前班</button><b>回放 '+(replay+1)+' / '+hist.length+'</b><button id="next" '+(replay===hist.length-1?'disabled':'')+'>后班 →</button></div><table class="receipt"><thead><tr><th>邮路</th><th>待送</th><th>你 / 对手</th><th>结果</th></tr></thead><tbody>'+G.routes.map((name,i)=>'<tr><td>'+name+'</td><td>'+h.loads[i]+'</td><td>'+h.bid[i]+' / '+h.rival[i]+'</td><td>'+winner(h,i)+'</td></tr>').join('')+'</tbody></table><p>班后累计　青燕 '+h.afterScore[0]+' 件 · 朱鹭 '+h.afterScore[1]+' 件</p>'+transferForm(h);
  }else body+='<p>封单后可在这里逐班查看派单与投递结果。</p>';
  body+='<div class="modal-row"><button id="export">导出战报 JSON</button><button id="again">重玩此局</button></div>';
  show('投递战报',body);
  if(h){$('trial').onchange=()=>writeTrial(h); writeTrial(h); $('prev').onclick=()=>{replay--;ledger();$('prev').disabled?$('next').focus():$('prev').focus();};$('next').onclick=()=>{replay++;ledger();$('next').disabled?$('prev').focus():$('next').focus();};}
  $('export').onclick=exportLog; $('again').onclick=()=>reset(G.record(log.seed,log.policy));
}
$('board').onclick=e=>{
  const b=e.target.closest('[data-step]'); if(!b || b.disabled || reveal) return;
  draft[+b.dataset.i]+=Number(b.dataset.step); updateDraft();persist();
};
$('advance').onclick=()=>{
  if(reveal && state.done){replay=state.history.length-1;ledger();return;}
  if(reveal){reveal=false;draft=[0,0,0];}
  else{log=G.submit(log,draft);state=G.state(log);reveal=true;draft=[0,0,0];}
  persist();render();
};
$('rules').onclick=rules;$('setup').onclick=setup;$('ledger').onclick=()=>{replay=Math.max(0,state.history.length-1);ledger();};
$('close').onclick=()=>$('dialog').close();
restore(); render();
