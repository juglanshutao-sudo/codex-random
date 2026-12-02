'use strict';
const E=Brine, $=id=>document.getElementById(id), key='brine-exchange.f9ea.v1';
let world=E.chart(1847), state=E.start(world), desired=1, quantity=1, messageTimer;
let saveNote='本机自动存档', recovery='';
try {
  const raw=localStorage.getItem(key);
  if(raw) {const restored=E.replay(JSON.parse(raw));state=restored;world=E.chart(state.seed);}
} catch(e) {recovery='旧航志无法读取。当前已打开起始航图。';}
function nextPort(){
  const order=world.orders.find((o,i)=>!state.done.includes(i)&&o.due>=state.day&&(o.src===state.port||o.dst===state.port)&&o.dst!==state.port);
  return order?order.dst:(state.port+1)%4;
}
desired=nextPort();
function save() {
  try{localStorage.setItem(key,JSON.stringify(E.ticket(state)));saveNote='已自动存档';}
  catch(e){saveNote='本机存储不可用，请导出航志';}
}
function notice(text){clearTimeout(messageTimer);$('toast').textContent=text;messageTimer=setTimeout(()=>$('toast').textContent='',3000);}
function show(title,body) {
  $('modalTitle').textContent=title;$('modalBody').innerHTML=body;
  if(!$('dialog').open)$('dialog').showModal();
}
function block(markup){return '<div class="modalblock">'+markup+'</div>';}
function button(text,attr='',klass=''){return '<button class="'+klass+'" '+attr+'>'+text+'</button>';}
function disabled(condition){return condition?'disabled':'';}
function orderLetter(i){return 'ABC'[i];}
function descr(w,action) {
  const [op,a,b]=action;
  switch(op){
    case 'buy':return '进货 '+a+' 件';
    case 'sell':return '现卖 '+E.goods[a].name+' × '+b;
    case 'sail':return '靠泊 '+w.ports[a].name;
    case 'deliver':return '兑现 '+orderLetter(a)+' 契';
    case 'wait':return '停泊一日';
    case 'close':return '交回季账';
  }
}
function logRows(w,actions) {
  let s=E.start(w);
  return actions.map(a=>{
    const before=s; s=E.move(w,s,a);
    const text=a[0]==='buy'?'进货 '+E.goods[w.ports[s.port].good].name+' × '+a[1]:descr(w,a);
    return {day:s.day,text,port:w.ports[s.port].name,cash:s.cash,delta:s.cash-before.cash};
  });
}
function act(action) {
  try {
    state=E.move(world,state,action);save();
    if(action[0]==='sail'){desired=nextPort();quantity=1;}
    render();notice(descr(world,action));
    if(state.result)settle();
  } catch(e){notice(e.message);}
}
function render() {
  const w=world,s=state,home=w.ports[s.port],g=home.good,good=E.goods[g],used=E.used(s),ended=!!s.result;
  const goodToSettle=E.qualified(w,s);
  $('summary').innerHTML='<div class="goal"><strong>'+(ended?(s.result==='won'?'本季签发通行证':'本季未获签'):'航季目标')+'</strong><small>兑现 2 张契约 · 结账时持有 '+w.goal+' 枚</small></div>'+
    '<div class="stat"><small>航季日历</small><strong>'+s.day+'</strong> <em>/ '+w.limit+' 日</em></div>'+
    '<div class="stat"><small>船上现钱</small><strong>'+s.cash+'</strong> <em>枚</em></div>'+
    '<div class="stat"><small>已交契约</small><strong>'+s.done.length+'</strong> <em>/ 2 张</em></div>'+
    button(ended?'查看季账':goodToSettle?'达标 · 结账':(s.day<w.limit?'提前结账':'结账'),'id="settleBtn"','settle '+(goodToSettle?'strong':''));
  $('chartNo').textContent='CHART № '+String(w.seed).padStart(4,'0');
  $('pins').innerHTML=w.ports.map((p,i)=>{
    const [x,y]=PilotChart.pins[i];const here=i===s.port,sel=i===desired;
    return '<button class="pin '+(here?'here':'')+' '+(sel?'chosen':'')+'" style="left:'+x*100+'%;top:'+y*100+'%" aria-label="'+(here?'现泊 ':'规划前往 ')+p.name+'" aria-pressed="'+sel+'" data-port="'+i+'"><i></i><b>'+p.name+(here?' · 泊':'')+'</b></button>';
  }).join('');
  const target=w.ports[desired],leg=E.passage(w,s.port,desired,s.day),arrival=s.day+leg.days;
  const problem=ended?'航季已结账':arrival>w.limit?'抵达将超过航季':leg.fee>s.cash?'现钱不足以支付航费':'';
  $('navpanel').innerHTML='<div class="between"><div><div class="routehead">'+home.name+' → '+target.name+'</div><div class="routeinfo">'+leg.days+' 日航程 · 航费 '+leg.fee+' 枚 · 第 '+arrival+' 日抵港</div></div>'+
    button('启航 →','id="sailBtn" '+disabled(!!problem),'strong')+'</div><div class="routefoot">'+(problem||'点海图换目的港。'+(leg.adverse?'此段逆潮，已加 1 日。':'此段潮水平稳。'))+'</div>';
  $('marketTitle').textContent=home.name+'货栈';
  const q=E.price(w,s.port,s.day,g),max=Math.min(Math.floor((E.CAP-used)/good.weight),Math.floor(s.cash/q.ask));quantity=Math.min(Math.max(1,quantity),Math.max(1,max));
  const inventory=s.hold.map((n,i)=>{
    if(!n)return '';
    return '<div class="inventory"><span>'+E.goods[i].name+' × '+n+' <small>收 '+E.price(w,s.port,s.day,i).bid+' 枚/件</small></span><span class="tinyactions">'+button('卖 1','data-sell="'+i+'" data-qty="1" '+disabled(ended))+(n>1?button('全卖','data-sell="'+i+'" data-qty="'+n+'" '+disabled(ended)):'')+'</span></div>';
  }).join('');
  $('trade').innerHTML='<div class="product"><span class="itemmark">'+good.short+'</span><div><h3>'+good.name+'</h3><small>本港出产 · 每件占 '+good.weight+' 舱位</small></div></div>'+
    '<div class="between"><span>本日进价</span><span><b class="money">'+q.ask+'</b> 枚 / 件</span></div>'+
    '<div class="tradeRow"><div class="stepper">'+button('−','id="minus" aria-label="减少进货数量" '+disabled(ended||quantity<=1))+'<output aria-label="订货量">'+quantity+'</output>'+button('+','id="plus" aria-label="增加进货数量" '+disabled(ended||quantity>=max))+'</div>'+button('进货 · '+q.ask*quantity+' 枚','id="buyBtn" '+disabled(ended||max<1),'strong')+'</div>'+
    '<div class="between minor"><span>可装 '+max+' 件</span><button id="pricesBtn">各港报价</button></div>'+
    '<div class="hold"><div class="between"><b>船舱</b><span>'+used+' / '+E.CAP+' 舱位</span></div><div class="pockets" aria-hidden="true">'+Array.from({length:E.CAP},(_,i)=>'<i class="'+(i<used?'full':'')+'"></i>').join('')+'</div>'+(inventory||'<p class="minor">空舱 · 进货后可在其他港口现卖或交契。</p>')+'</div>';
  if(!ended) {
    const o=w.orders.find((o,i)=>!s.done.includes(i)&&o.src===s.port&&o.dst===desired&&o.due>=arrival);
    $('trade').insertAdjacentHTML('beforeend','<div class="voyage"><div class="between"><b>下一航段</b>'+button('比较装载量','id="planBtn"')+'</div><p class="minor">'+(o?target.name+' 收 '+E.goods[o.g].name+' × '+o.qty+'，履约支付 '+o.reward+' 枚。':home.name+' → '+target.name+'。查看不同装载量的抵港余款。')+'</p></div>');
  }
  $('orders').innerHTML=w.orders.map((o,i)=>{
    const done=s.done.includes(i),expired=s.day>o.due,ready=!done&&!expired&&s.port===o.dst&&s.hold[o.g]>=o.qty;
    const flag=done?'已兑现':expired?'已过期':'第 '+o.due+' 日截止';
    const missing=Math.max(0,o.qty-s.hold[o.g]);
    let action='';
    if(!ended&&!done&&!expired) {
      if(ready) action=button('交契 · 领 '+o.reward+' 枚','data-deliver="'+i+'"','strong');
      else if(missing && o.src===s.port) action=button('备货 '+missing+' 件','data-load="'+i+'" '+disabled(max===0));
      else {
        const target=missing?o.src:o.dst;
        action=button(missing?'看供货港':'看目的港','data-focus="'+target+'"');
      }
    }
    return '<article class="bill '+(expired&&!done?'missed':'')+'"><div class="between"><span class="kicker">B / L — '+orderLetter(i)+'</span><span class="flag">'+flag+'</span></div><h3>'+E.goods[o.g].name+' × '+o.qty+'</h3><p class="routeinfo">'+w.ports[o.src].name+' → '+w.ports[o.dst].name+'</p><div class="between"><p>交付得 <b>'+o.reward+'</b> 枚</p>'+action+'</div></article>';
  }).join('');
  $('last').textContent=s.actions.length?'第 '+s.day+' 日 · '+home.name+'　'+descr(w,s.actions.at(-1)):'第 1 日 · '+home.name+'　领船开航，入账 '+E.START+' 枚。';
  $('saveState').textContent=saveNote;
  draw();
}
function draw(){PilotChart.paint($('water'),world,state,desired);}
function planning() {
  const w=world,s=state,cases=E.manifests(w,s,desired),home=w.ports[s.port],port=w.ports[desired];
  const heading=home.name+' → '+port.name+' · 装载试算';
  if(!cases.length){show(heading,block('<p>当前航费或剩余航期不足以跑这一段。请选择别的目的港，或先在本港变卖余货。</p>'));return;}
  const rows=cases.map(c=>'<tr><th scope="row">'+c.units+' 件</th><td>'+c.dockCash+'</td><td>'+(c.orders.map(orderLetter).join('、')||'—')+'</td><td>'+c.finalCash+'</td><td>'+(c.units?button('选 '+c.units+' 件','data-plan="'+c.units+'"'):'空载')+'</td></tr>').join('');
  show(heading,block('<p>第 '+cases[0].arrival+' 日靠港，按抵港日价格计算。假定今天增购「'+E.goods[home.good].name+'」，抵达后履行可交契约，再卖尽余货。以下金额均为枚。</p><table class="scenario"><thead><tr><th>增购</th><th>靠港余款</th><th>交契</th><th>清舱现钱</th><th>备货</th></tr></thead><tbody>'+rows+'</tbody></table><p class="minor">靠港余款已扣进价和航费。选择数量只填写货栈，下一段所需货物仍可留舱。</p>'));
}
function guide() {
  show('船主须知',block('<p>航季结束前，交付任意两张契约，并让现钱达到本季目标。达标后可立即结账，也可继续争取第三契和余利。</p><ol><li>看交货契的货种、件数、目的港与截止日。点「备货」选中数量，再到货栈确认进货。</li><li>每港只产一种货，全港回收各类货。空舱可多装几件赚取价差。保留航费，油和陶各占两个舱位。</li><li>点海图的港名预看航费、航期，再点「启航」。抵港后到交货契点「交契」。现卖的货不能再交契。</li><li>买卖与交契不耗日。候潮花 2 枚及 1 日。最后一天仍可在当前港交易，点「结账」领取季账；未达双目标则失签。</li></ol>'));
}
function prices() {
  const g=world.ports[state.port].good;
  const rows=world.ports.map((p,i)=>{
    const day=i===state.port?state.day:state.day+E.passage(world,state.port,i,state.day).days;
    const sale=E.price(world,i,day,g).bid;
    return '<div class="logrow"><b>D'+day+'</b><span>'+p.name+' · '+E.goods[p.good].name+'进价 '+E.price(world,i,day,p.good).ask+'</span><em>收 '+sale+'</em></div>';
  }).join('');
  show('各港报价',block('<p>本港今日、其他港按今天出航的抵达日报价。右栏为各港收购本港特产「'+E.goods[g].name+'」的单价，单位为枚。</p>'+rows)+block(button('泊港候潮 · 1 日 / 2 枚','id="waitBtn" '+disabled(state.result||state.cash<2||state.day>=world.limit))));
}
function settle() {
  const w=world,s=state,met=E.qualified(w,s),ended=s.result;
  show(ended?'航季结算':'交回季账',block('<p class="endtitle">'+(ended?(met?'通行签已签发':'本季未获签'):(met?'两项目标已达成':'当前交账将失签'))+'</p><p>第 '+s.day+' 日 · '+w.ports[s.port].name+'</p><div class="logrow"><b>契约</b><span>已交 '+s.done.length+' / 目标 2 张</span></div><div class="logrow"><b>现钱</b><span>持有 '+s.cash+' / 目标 '+w.goal+' 枚</span></div><p class="minor">船舱的货物须先卖出才计入现钱。</p>')+block('<div class="actions">'+(ended?button('季账 CSV','id="csvBtn"','strong')+button('复盘航志','id="reviewBtn"')+button('另开航季','id="newBtn"'):button('继续经营','id="continueBtn"')+button('确认结账','id="finishBtn"',met?'strong':'warn'))+'</div>'));
}
function files() {
  show('航图与存档',block('<h3>另开航季</h3><p class="minor">相同航图号会重建相同的港口、潮候、价格与契约。新航季会替换本机进度，可先导出当前航志。</p><div class="actions"><label for="seed">航图号</label><input type="number" id="seed" min="0" max="4294967295" value="'+world.seed+'">'+button('换一个','id="rollBtn"')+button('开新局','id="startBtn"','strong')+'</div>')+
    block('<h3>携带航志</h3><p>导出本局的种子和全部行动。导入时可先逐步复盘，再选择从该步接手。</p><div class="actions">'+button('导出 JSON','id="exportBtn"')+button('本局复盘','id="reviewBtn"')+'</div><p><label for="inputFile">读入航志文件</label></p><input type="file" id="inputFile" accept=".json,application/json"><p id="fileError" role="alert" class="dialogerror"></p>'));
}
function exportFile(name,data,type) {
  const url=URL.createObjectURL(new Blob([data],{type})),a=document.createElement('a');
  a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1500);
}
function csv() {
  const rows=logRows(world,state.actions);
  const data=[['日','港','行动','现金变动','余额'],[1,world.ports[0].name,'领船开航',E.START,E.START],...rows.map(r=>[r.day,r.port,r.text,r.delta,r.cash])];
  exportFile('盐港-'+state.seed+'-季账.csv','\ufeff'+data.map(r=>r.join(',')).join('\r\n'),'text/csv;charset=utf-8');
}
let watched=null;
function playback(file,at) {
  const w=E.chart(file.seed),rows=logRows(w,file.actions),r=rows[at-1],view=E.replay({...file,actions:file.actions.slice(0,at)});
  watched={file,at};
  show('航志复盘',block('<p>航图 № '+file.seed+' · 第 '+view.day+' 日 · '+w.ports[view.port].name+'</p><div class="replaybar"><label for="scrub">第 '+at+' / '+rows.length+' 步　'+(r?r.text:'领船开航')+'</label><input id="scrub" type="range" min="0" max="'+rows.length+'" value="'+at+'"><div class="between">'+button('上一步','id="prevBtn" '+disabled(at<=0))+button('下一步','id="nextBtn" '+disabled(at>=rows.length))+'</div></div><p>现金 '+view.cash+' 枚 · 舱位 '+E.used(view)+' / 8 · 已交 '+view.done.length+' 契</p><p class="minor">船舱：'+(view.hold.map((n,g)=>n?E.goods[g].name+' × '+n:'').filter(Boolean).join('、')||'空舱')+'</p>')+
    block(button('从此步接手（替换本机进度）','id="adoptBtn"','strong')));
}
function ledger() {
  const rows=logRows(world,state.actions);
  const lines=rows.map(r=>'<div class="logrow"><b>D'+r.day+'</b><span>'+r.port+' · '+r.text+'</span><em>'+r.cash+' 枚</em></div>').join('');
  show('船上全卷',block('<div class="logrow"><b>D1</b><span>'+world.ports[0].name+' · 开航</span><em>'+E.START+' 枚</em></div>'+lines)+block('<div class="actions">'+button('导出账册 CSV','id="csvBtn"')+button('逐步复盘','id="reviewBtn"')+'</div>'));
}
function adopt(s) {
  state=s;world=E.chart(s.seed);desired=nextPort();quantity=1;save();render();$('dialog').close();
  if(s.result)settle();
}
document.addEventListener('click',e=>{
  const b=e.target.closest('button');if(!b||b.disabled)return;
  if(b.dataset.port!==undefined){const p=Number(b.dataset.port);if(p===state.port){notice('现泊 '+world.ports[p].name);return;}desired=p;render();document.querySelector('[data-port="'+p+'"]').focus({preventScroll:true});return;}
  if(b.dataset.plan!==undefined){quantity=Number(b.dataset.plan);$('dialog').close();render();$('buyBtn').focus();return;}
  if(b.dataset.sell!==undefined){act(['sell',Number(b.dataset.sell),Number(b.dataset.qty)]);return;}
  if(b.dataset.deliver!==undefined){act(['deliver',Number(b.dataset.deliver)]);return;}
  if(b.dataset.load!==undefined){const o=world.orders[Number(b.dataset.load)];quantity=o.qty-state.hold[o.g];render();$('buyBtn').focus();return;}
  if(b.dataset.focus!==undefined){desired=Number(b.dataset.focus);render();$('sailBtn').focus();return;}
  switch(b.id) {
    case 'plus':case 'minus':quantity+=b.id==='plus'?1:-1;render();$(b.id).focus({preventScroll:true});break;
    case 'buyBtn':act(['buy',quantity]);break;
    case 'sailBtn':act(['sail',desired]);break;
    case 'fileBtn':case 'newBtn':files();break;
    case 'guideBtn':guide();break;
    case 'closeBtn':case 'continueBtn':$('dialog').close();break;
    case 'pricesBtn':prices();break;
    case 'planBtn':planning();break;
    case 'waitBtn':$('dialog').close();act(['wait']);break;
    case 'settleBtn':settle();break;
    case 'finishBtn':act(['close']);break;
    case 'ledgerBtn':ledger();break;
    case 'csvBtn':csv();break;
    case 'rollBtn':$('seed').value=crypto.getRandomValues(new Uint32Array(1))[0];break;
    case 'startBtn':
      try{const chart=E.chart($('seed').valueAsNumber);adopt(E.start(chart));notice('新航季已开');}
      catch(error){$('fileError').textContent=error.message;}break;
    case 'exportBtn':exportFile('盐港-'+state.seed+'-航志.json',JSON.stringify(E.ticket(state),null,2),'application/json');break;
    case 'reviewBtn':playback(E.ticket(state),state.actions.length);break;
    case 'prevBtn':case 'nextBtn':playback(watched.file,watched.at+(b.id==='nextBtn'?1:-1));$(b.id)?.focus();break;
    case 'adoptBtn':adopt(E.replay({...watched.file,actions:watched.file.actions.slice(0,watched.at)}));notice('已接手航志');break;
  }
});
document.addEventListener('change',async e=>{
  if(e.target.id==='scrub'){playback(watched.file,Number(e.target.value));$('scrub').focus();return;}
  if(e.target.id!=='inputFile'||!e.target.files[0])return;
  try{
    const f=e.target.files[0];if(f.size>262144)throw Error('文件超过 256 KiB');
    const t=JSON.parse(await f.text());const s=E.replay(t);playback(E.ticket(s),s.actions.length);
  }catch(error){$('fileError').textContent='无法读取：'+error.message;}
});
new ResizeObserver(draw).observe($('water'));render();if(recovery)notice(recovery);
