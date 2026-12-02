import {start,months,weather,initialAction,settle,record,replay,endingText,terms,pledgeOutlook} from './engine.mjs';
const $=id=>document.getElementById(id);
const SAVE='salt-parliament.1';
let state=start(), draft=initialAction(), notice='';
try {
  const saved=localStorage.getItem(SAVE);
  if(saved) state=replay(JSON.parse(saved));
} catch { notice='旧存档未能读取，当前显示新议程。'; }
const choices=[
  ['tax','船舶盐税','每船征收 1 / 2 / 3 银',['薄税','常税','重税']],
  ['buy','公仓收储','每批购入两袋盐',['不购','一批','两批']],
  ['ration','街坊配给','相对本季所需袋数',['少一袋','足额','加一袋']],
  ['pledge','下一季承诺','立约即获该席 1 点信任',terms.map(t=>t.name)]
];
function persist() {
  try{localStorage.setItem(SAVE,JSON.stringify(record(state)));return '本机已存档。';}
  catch{return '本机存档不可用，请导出议事录。';}
}
function noticeText(v){notice=v;$('status').textContent=v;}
function logs(entries){
  if(!entries.length) return '<p>第一份法案尚未签署。</p>';
  return entries.map((e,i)=>`<div class="history-item"><strong>${i+1} · ${e.month} / ${e.event}</strong><p>${choices[0][3][e.action.tax]}，收储 ${e.action.buy*2} 袋，实发 ${e.served}/${e.need} 袋。下一季${terms.find(t=>t.key===e.action.pledge).name}。</p><small>税入 ${e.income} − 收储 ${e.cost} − 港务 ${e.upkeep}。结存 ${e.cash} 银 / ${e.salt} 袋。商会 ${e.quay}，灶户 ${e.ward}。 ${e.outcome}。</small></div>`).join('');
}
function render(){
  const w=weather(state),end=state.ending, t=state.turn;
  $('session').textContent=end?'立卷归档 / CLOSED':`第 ${t+1} / 6 次议会　·　${months[t]}`;
  $('headline').textContent=end?endingText[end][0]:w.title;
  $('story').textContent=end?endingText[end][1]:w.story;
  $('weather').innerHTML=end?`共签署 ${t} 份法案　 ·　 累计欠配 ${state.hunger} 袋`:`<span>靠港 ${w.ships} 船</span><span>盐价 ${w.price} 银 / 批</span><span>所需 ${w.need} 袋</span>`;
  $('bill-title').textContent=end?'本届议决':'本季法案';
  $('season-tag').textContent=end?'最终记录':'拟定后签署生效';
  $('ledger-date').textContent=end?'封存余额':t?'上季结存':'开议余额';
  $('seed-label').textContent=`港历 No. ${String(state.seed).padStart(6,'0')}`;
  $('balances').innerHTML=[['库银',state.cash,'银'],['盐仓',state.salt,'袋'],['商会',state.quay,'/9'],['灶户',state.ward,'/9']].map(([n,v,u])=>`<div><small>${n}</small><strong>${v}<em> ${u}</em></strong></div>`).join('');
  if(end){
    $('desk').innerHTML=logs(state.log);
    $('budget').innerHTML=`<p>冬季欠配 <strong>${state.hunger} / 5 袋</strong></p><p>结局 <strong>${endingText[end][0]}</strong></p>`;
    $('sign').innerHTML='以相同港历重玩 <span>↻</span>';$('sign').disabled=false;
  } else {
    let rows='';
    if(state.pledge!=='free') rows=`<p class="obligation">上季到期 · ${terms.find(t=>t.key===state.pledge).desc.replace('下季','本季')} 兑现＋2，失约−3。</p>`;
    for(const [key,label,hint,options] of choices){
      if(key==='pledge'&&t===5) continue;
      rows+=`<div class="row"><div><h3 id="t-${key}">${label}</h3><p>${hint}</p></div><div class="options" role="group" aria-labelledby="t-${key}">${options.map((name,i)=>{const v=key==='pledge'?terms[i].key:i;return `<button data-key="${key}" data-i="${i}" aria-pressed="${draft[key]===v}">${name}</button>`;}).join('')}</div></div>`;
    }
    $('desk').innerHTML=rows+(t<5?'<section id="pledge-preview" aria-live="polite"></section>':'');
    $('sign').innerHTML='签署法案 <span aria-hidden="true">→</span>';
    updateBudget();
  }
  $('status').textContent=notice;
}
function showOutlook(after) {
  const holder=$('pledge-preview');
  if(!holder)return;
  if(draft.pledge==='free'){holder.innerHTML='';return;}
  const term=terms.find(t=>t.key===draft.pledge);
  const open=holder.querySelector('details')?.open;
  const rule='<p class="promise-rule"><strong>'+term.name+'</strong> · '+term.desc+' 兑现＋2，失约−3。</p>';
  if(!after || after.ending){holder.innerHTML=rule;return;}
  const rows=pledgeOutlook(after), possible=rows.filter(x=>x.plan).length;
  const table=rows.map(({market,plan})=>{
    const action=plan?choices[0][3][plan.tax]+'，收储 '+plan.buy+' 批':'无法兼顾';
    return `<tr><th>${market.title}</th><td>${market.ships} / ${market.price} / ${market.need}</td><td>${action}</td></tr>`;
  }).join('');
  holder.innerHTML=rule+`<details ${open?'open':''}><summary>下季履约试算 · ${possible} / ${rows.length} 种港况可行</summary><p>以草案结存试算五种港况。选择最低可行税率与最少采购，同时足额配给、兑现本约、维持两席信任，且不再立约。实际港况将在开议时揭晓。</p><table><thead><tr><th>假设</th><th>船 / 批价 / 需求</th><th>可行议案</th></tr></thead><tbody>${table}</tbody></table></details>`;
}
function updateBudget(){
  const w=weather(state), income=w.ships*(1+draft.tax), cost=w.price*draft.buy;
  let body=`<p>盐税收入 / 收储 / 港务 <strong>＋${income} / −${cost} / −4 银</strong></p>`;
  try {
    const after=settle(state,draft),e=after.log.at(-1);
    body+=`<p>草案结存 <strong>${after.cash} 银 · ${after.salt} 袋</strong></p><p>实发 / 需求 <strong>${e.served} / ${w.need} 袋</strong></p><p>签后商会 / 灶户 <strong>${after.quay} / ${after.ward}</strong></p><p>累计欠配 <strong>${after.hunger} / 5 袋</strong></p>`;
    if(state.pledge!=='free') body+=`<p>到期承诺 <strong>${e.outcome}</strong></p>`;
    showOutlook(after);
    if(after.ending&&after.turn<6) body+='<p class="warn">签署后将提前闭会。</p>';
    $('sign').disabled=false;
  }catch(err){showOutlook(null);body+=`<p class="warn">${err.message}</p>`;$('sign').disabled=true;}
  $('budget').innerHTML=body;
}
$('desk').addEventListener('click',e=>{
  const b=e.target.closest('button[data-key]');if(!b)return;
  const k=b.dataset.key,i=Number(b.dataset.i);
  draft[k]=k==='pledge'?terms[i].key:i;
  for(const opt of b.parentElement.children) opt.setAttribute('aria-pressed',String(opt===b));
  updateBudget();
});
function reset(s,msg){
  state=s;draft=initialAction();notice=msg+' '+persist();render();
  $('headline').focus({preventScroll:true});window.scrollTo(0,0);
}
$('sign').onclick=()=>{
  if(state.ending){reset(start(state.seed),'同一港历从霜降重开。');return;}
  const next=settle(state,draft),e=next.log.at(-1);
  reset(next,`${e.month}法案已签署。实发 ${e.served} 袋，${e.outcome}。`);
};
const dlg=$('dialog');
function openModal(title,html){$('modal-title').textContent=title;$('modal').innerHTML=html;dlg.showModal();}
$('close').onclick=()=>dlg.close();
$('history').onclick=()=>openModal('议事录',logs(state.log));
$('book').onclick=()=>{
  openModal('存档与回放',`<p class="note">每次签署后自动保存。复制下方记录可移至其他浏览器，载入时会按季重算并核对结局。</p><label for="data">议事录 JSON</label><textarea id="data" rows="5" spellcheck="false"></textarea><div class="actions"><button class="secondary" id="load">核对并载入</button><button class="secondary" id="download">下载记录</button></div><label for="seed">从新港历开局</label><input id="seed" type="number" min="0" max="999999" step="1" value="${state.seed}"><div class="actions"><button class="secondary" id="new">以此种子重开</button></div><p class="feedback" id="feedback" role="status"></p><details><summary>议事规则与结局</summary><p>主持六次议会，守到立春。每季支付 4 银港务。税率每升一档，商会好感的当季变化从＋1到0再到−1。实发每缺一袋，灶户信任减1；超过需求加1。累计欠配五袋或任一席信任归零即提前闭会。</p><p>下季承诺签约即得该席1点，下一季兑现再得2点，失约扣3点。顺利度冬后，两席信任均达7优先缔结双印春约；否则库银至少5、盐仓至少3可达仓廪迎春；其余为薄冰初解。</p></details>`);
  $('data').value=JSON.stringify(record(state));
  $('load').onclick=()=>{try{const raw=$('data').value;if(raw.length>10000)throw Error('记录过长。');const s=replay(JSON.parse(raw));dlg.close();reset(s,'回放已逐季核对并载入。');}catch(err){$('feedback').textContent='无法载入：'+err.message;}};
  $('new').onclick=()=>{try{if(!$('seed').value)throw Error('请输入港历种子。');const s=start(Number($('seed').value));dlg.close();reset(s,'新一届议会开席。');}catch(err){$('feedback').textContent=err.message;}};
  $('download').onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(record(state),null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=`salt-${state.seed}.json`;a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);};
};
render();
