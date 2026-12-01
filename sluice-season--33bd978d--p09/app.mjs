import {routes,seasons,start,step,outlook} from './engine.mjs';
import {drawMap,placePackets} from './map.mjs';
const $=id=>document.getElementById(id);
const sum=a=>a.reduce((x,y)=>x+y,0);
let season=0, actions=[], states=[], selected=0, amount=2, cursor=null, pending=null, notice='';
const key='sluice-season.1';
function decode(id,orders){
  if(!Number.isInteger(id)||!seasons[id]||!Array.isArray(orders)||orders.length>seasons[id].spring.length) throw Error();
  const list=[start(seasons[id])];
  for(const a of orders){
    if(!Array.isArray(a)||a.length!==2||!a.every(Number.isInteger)) throw Error();
    list.push(step(list.at(-1),seasons[id],...a));
  }
  return list;
}
try{
  const raw=localStorage.getItem(key);
  if(raw){
    const data=JSON.parse(raw);
    states=decode(data.season,data.orders);season=data.season;actions=data.orders;
  }
}catch{notice='存档无法读取，已回到第一水季。';}
if(!states.length)states=decode(0,[]);
function persist(){
  try{localStorage.setItem(key,JSON.stringify({season,orders:actions}));notice='';}
  catch{notice='浏览器未能保存进度。本页仍可继续游玩。';}
}
function logText(a){
  return a[0]===-1?'蓄水':'开'+routes[a[0]].code+'闸，送往'+routes[a[0]].name+' '+a[1]+' 格';
}
function preview(s,level,gate) {
  const first=outlook(s,level,gate).find(row=>row.lack>0);
  if(!first) return '<strong>'+routes[gate].name+' · 本季已备足</strong><span>塘水与已发水量可覆盖余下需求。</span>';
  const send=s.water?amount:0;
  const after=outlook(s,level,gate,send).find(row=>row.day===first.day);
  const due=s.day+routes[gate].delay;
  const note=due>first.day?'本令第 '+due+' 日才到。':after.lack?'若发 '+send+' 格，当日仍缺 '+after.lack+' 格。':'若发 '+send+' 格，当日够用。';
  return '<strong>'+routes[gate].name+' · 第 '+first.day+' 日需 '+first.demand+' 格</strong><span>蓄水待命则缺 '+first.lack+' 格。'+note+'</span>';
}
function earlierDay(s) {
  return Math.max(1,Math.min(...s.missing.flatMap((n,g)=>n?[s.day-routes[g].delay]:[])));
}
function reconsider(day) {
  actions=actions.slice(0,day-1);states=decode(season,actions);
  selected=0;cursor=null;persist();paint();$('day').focus({preventScroll:true});
}
function nextSeason(id){
  season=id;states=decode(id,[]);actions=[];cursor=null;selected=0;amount=2;persist();paint();$('season').focus();
}
function requestSeason(id){
  if(!actions.length||states.at(-1).outcome){nextSeason(id);return;}
  pending=id;$('confirmTitle').textContent=id===season?'重新开始本季？':'切换水季？';$('confirm').showModal();
}
function run(g,n){
  const level=seasons[season],state=states.at(-1);
  if(state.outcome||cursor!==null)return;
  const next=step(state,level,g,n);
  actions.push([g,n]);states.push(next);persist();paint();
  $('feedback').textContent='第 '+state.day+' 日'+logText([g,n])+'。'+(next.outcome?'水季结束':'已到第 '+next.day+' 日清晨。');
  $('day').focus({preventScroll:true});
}
function selection(g){
  selected=g;paint();
}
function controls(s,level) {
  if(cursor!==null) return '<h3>调水令回放</h3><p>已结算 '+cursor+' / '+actions.length+' 日。'+(cursor?logText(actions[cursor-1])+'。':'开季清晨。')+'</p><div class="actions"><button id="prev" '+(!cursor?'disabled':'')+'>上一日</button><button id="next" '+(cursor===actions.length?'disabled':'')+'>下一日</button></div><button id="live" class="primary">返回当前进度</button>';
  if(s.outcome){
    const losses=s.missing.map((n,g)=>n?routes[g].name+'缺 '+n+' 格':'').filter(Boolean);
    return '<h3 class="outcome">'+(s.outcome==='win'?'四村安度旱季':'水塘告急')+'</h3><p>'+(losses.length?'第 '+s.day+' 日傍晚，'+losses.join('、')+'。最迟要在第 '+earlierDay(s)+' 日为断水村开始调度。':'四村合取 '+s.used+' 格。库余 '+s.water+' 格，塘余 '+sum(s.stock)+' 格，累计溢出 '+s.spill+' 格。')+'</p>'+(losses.length?'<button class="primary" id="retryOrder">从第 '+earlierDay(s)+' 日改令</button>':'')+'<button class="primary" id="continue">'+(s.outcome==='win'&&season<2?'进入下一水季':'再试本季')+'</button><button id="endReplay">回看逐日调度</button>';
  }
  return '<h3>今日开哪一闸？</h3><div class="gates">'+routes.map((r,g)=>'<button class="'+(g===selected?'chosen':'')+'" data-route="'+g+'" aria-pressed="'+(g===selected)+'">'+r.name+'<small>'+r.delay+' 日到</small></button>').join('')+'</div><div class="amount"><label for="size">放水量</label><select id="size" '+(s.water?'':'disabled')+'>'+[1,2,3].filter(n=>n<=s.water).map(n=>'<option '+(n===amount?'selected':'')+' value="'+n+'">'+n+' 格</option>').join('')+(!s.water?'<option>0 格</option>':'')+'</select><span>第 '+(s.day+routes[selected].delay)+' 日抵达'+(s.day+routes[selected].delay>level.spring.length?'（季后）':'')+'</span></div><div id="trial" aria-live="polite">'+preview(s,level,selected)+'</div><div class="actions"><button id="release" class="primary" '+(s.water?'':'disabled')+'>开'+routes[selected].code+'闸放水</button><button id="hold">蓄水一日</button></div>';
}
function renderBook(level,through){
  const under=actions.slice(0,through);
  $('records').textContent=under.length+' 道调水令';
  $('entries').innerHTML=under.length?under.map((a,i)=>{
    const s=states[i],next=states[i+1],used=next.used-s.used;
    return '<p><b>第 '+s.day+' 日</b>　'+logText(a)+'。泉入 '+level.spring[i]+'，到塘 '+sum(s.arrivals)+'，晨溢 '+s.dawnSpill+'；晚取 '+used+'，日末库余 '+(s.water-a[1])+'。</p>';
  }).join(''):'<p>尚未下达调水令。</p>';
}
function forecast(level,s){
  const col=(n,i,header)=>'<'+(header?'th':'td')+' class="'+(i+1===s.day?'today':i+1<s.day?'past':'')+'">'+n+'</'+(header?'th':'td')+'>';
  const row=(label,arr)=>'<tr><th scope="row">'+label+'</th>'+arr.map((x,i)=>col(x||'·',i,false)).join('')+'</tr>';
  $('forecast').innerHTML='<thead><tr><th>日期</th>'+level.spring.map((_,i)=>col((i+1)+' 日',i,true)).join('')+'</tr></thead><tbody>'+row('泉水入库',level.spring)+routes.map((r,g)=>row(r.name+'需水',level.needs.map(n=>n[g]))).join('')+'</tbody>';
}
function paint(){
  const level=seasons[season],idx=cursor??actions.length,s=states[idx];
  let marked=selected;
  if(cursor!==null||s.outcome) marked=actions[idx-1]?.[0]??-1;
  if(cursor===null&&s.outcome==='loss') marked=s.missing.findIndex(n=>n>0);
  if(s.water)amount=Math.min(Math.max(1,amount),s.water,3);
  $('season').value=season;
  $('seasonName').textContent=level.name+' ／ '+level.type;
  $('day').tabIndex=-1;$('day').textContent='第 '+String(s.day).padStart(2,'0')+' 日';
  $('phase').textContent=(cursor!==null?'回放':s.outcome?'结算':'清晨')+' / '+level.spring.length+' 日';
  $('mapStatus').textContent=(s.outcome?'日末':'清晨')+' · 在途 '+sum(s.queue.map(p=>p.amount))+' 格';
  $('map').innerHTML=drawMap(s,marked);placePackets($('map'));
  $('map').querySelectorAll('.pin').forEach(el=>{el.disabled=!!s.outcome||cursor!==null;el.onclick=()=>{selection(+el.dataset.g);$('map').querySelector('[data-g="'+selected+'"].pin').focus({preventScroll:true});};});
  $('inflight').hidden=!s.queue.length;
  $('inflight').textContent=s.queue.map(p=>routes[p.to].name+' '+p.amount+' 格 · 第 '+p.due+' 日到').join('　／　');
  $('reservoir').innerHTML='<div class="stockline"><strong>青洄库蓄水</strong><b>'+s.water+'<small> / '+level.cap+' 格</small></b></div><div class="gauge">'+Array.from({length:level.cap},(_,i)=>'<i class="'+(i<s.water?'wet':'')+'"></i>').join('')+'</div>';
  $('play').innerHTML=controls(s,level);
  document.querySelectorAll('[data-route]').forEach(b=>b.onclick=()=>{selection(+b.dataset.route);document.querySelector('[data-route="'+selected+'"]').focus({preventScroll:true});});
  if($('size'))$('size').onchange=e=>{amount=+e.target.value;$('trial').innerHTML=preview(s,level,selected);};
  if($('release'))$('release').onclick=()=>run(selected,amount);
  if($('hold'))$('hold').onclick=()=>run(-1,0);
  if($('retryOrder'))$('retryOrder').onclick=()=>reconsider(earlierDay(s));
  if($('continue'))$('continue').onclick=()=>nextSeason(s.outcome==='win'?Math.min(2,season+1):season);
  if($('endReplay'))$('endReplay').onclick=()=>review(0);
  if($('prev'))$('prev').onclick=()=>review(cursor-1);
  if($('next'))$('next').onclick=()=>review(cursor+1);
  if($('live'))$('live').onclick=()=>review(null);
  const last=idx?'上令 · '+logText(actions[idx-1])+'。':'';
  $('last').textContent=notice||last;
  $('replay').disabled=!actions.length||cursor!==null;
  forecast(level,s);renderBook(level,idx);
}
function review(n){cursor=n;paint();$('day').focus({preventScroll:true});}
$('season').innerHTML=seasons.map((l,i)=>'<option value="'+i+'">'+l.name+' · '+l.type+'</option>').join('');
$('season').onchange=e=>{const id=+e.target.value;e.target.value=season;requestSeason(id);};
$('restart').onclick=()=>requestSeason(season);
$('replay').onclick=()=>review(0);
$('cancel').onclick=()=>$('confirm').close();
$('accept').onclick=()=>{$('confirm').close();nextSeason(pending);};
$('rules').onclick=()=>$('manual').showModal();
paint();
