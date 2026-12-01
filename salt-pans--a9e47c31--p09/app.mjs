import {start,advance,possible,replay,seedName,DAYS,SITES,WEATHER,CONTRACTS,saturation,pumpSize,score,wins} from './model.mjs';
const $=s=>document.querySelector(s);
const symbols={
 sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2"/>',
 wind:'<path d="M2 8h13a3 3 0 1 0-3-3M3 12h16a2 2 0 1 1-2 2M5 16h7a3 3 0 1 1-3 3"/>',
 cloud:'<path d="M5 18a4 4 0 1 1 1-8 6 6 0 0 1 11-2 5 5 0 1 1 1 10Z"/>',
 rain:'<path d="M4 14a3 3 0 1 1 1-6 5 5 0 0 1 10-1 4 4 0 1 1 2 7M8 16l-2 4m7-4-2 4m7-4-2 4"/>',
 book:'<path d="M3 5q5-2 9 1 4-3 9-1v14q-5-2-9 1-4-3-9-1zM12 6v14"/>',
 seasons:'<path d="M3 5h18v15H3zM3 9h18M7 3v4m10-4v4m-9 6h3m2 0h3"/>',
 pond:'<path d="m3 13 9-5 9 5-9 5zM3 16l9 5 9-5M7 8l5-3 5 3"/>',
 salt:'<path d="m3 16 6-10 4 6 3-4 5 8-8 4zM9 6l1 10 3 4m0-8 2 5"/>',
 pump:'<path d="M3 16V9h12V6l6 5-6 5v-3H7v3z"/>',
 harvest:'<path d="m5 20 11-12m-3-4 7 6m-9-4 3-3m0 5 3-3m0 5 3-3"/>',
 rest:'<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
 log:'<path d="M5 3h14v18H5zM8 7h8m-8 4h8m-8 4h6"/>',
 coin:'<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="5"/>',
 storage:'<path d="M3 10l9-6 9 6v10H3zM8 20v-7h8v7"/>',
 arrow:'<path d="M3 12h16m-6-6 6 6-6 6"/>'
};
const icon=k=>'<i aria-hidden="true"><svg viewBox="0 0 24 24">'+(symbols[k]||'')+'</svg></i>';
document.querySelectorAll('[data-icon]').forEach(el=>el.outerHTML=icon(el.dataset.icon));
const params=new URLSearchParams(location.search), saveKey='tideworks-salt-pans-v1';
let g, selected=1, message='', storageOK=true;
try{
 const cached=JSON.parse(localStorage.getItem(saveKey)||'null');
 if(cached && (!params.has('seed')||seedName(params.get('seed'))===cached.seed))g=replay(cached.seed,cached.acts);
}catch{ /* Broken or inaccessible storage starts a fresh local season. */ }
if(!g)g=start(params.get('seed'));
const fmt=n=>Number(n.toFixed(1)).toString(), dd=n=>String(n).padStart(2,'0');
function save(){
 try{localStorage.setItem(saveKey,JSON.stringify({seed:g.seed,acts:g.history.map(h=>h.act)}));}
 catch{storageOK=false;}
}
function say(s){$('#announce').textContent=s;}
function actionButton(act,title,k,primary=true){
 return '<button class="btn '+(primary?'primary':'secondary')+'" data-act="'+act+'" '+(!possible(g,act)?'disabled':'')+'>'+icon(k)+title+'</button>';
}
function weather(){
 const idx=g.day-1,w=WEATHER[g.weather[idx]],next=idx+1<DAYS?WEATHER[g.weather[idx+1]]:null;
 $('#weather').innerHTML='<div class="dayrow"><span class="weather-icon">'+icon(w.icon)+'</span><div><span class="micro">'+(g.done?'Season closed':'Day '+dd(g.day)+' of '+DAYS)+'</span><strong>'+w.name+'</strong></div></div><div class="weather-days">'+(next&&!g.done?'Tomorrow '+icon(next.icon)+next.name:'Final weather observation')+'</div>';
}
function showMap(){
 if(!$('#pins').children.length){
  $('#pins').innerHTML=SITES.map((s,i)=>'<button class="pin" data-i="'+i+'" aria-label="Select '+s.name+'"><small>'+dd(i+1)+'</small><span class="pin-name">'+s.short+'</span></button>').join('');
 }
 $('#pins').querySelectorAll('button').forEach((b,i)=>{b.classList.toggle('active',i===selected);b.setAttribute('aria-pressed',i===selected);});
 const colors=['#81a484','#c1a362','#bf8273'];
 $('#readings').innerHTML=SITES.map((s,i)=>'<button class="reading '+(i===selected?'active':'')+'" data-i="'+i+'" aria-pressed="'+(i===selected)+'"><span class="tiny">Basin '+dd(i+1)+'</span><strong>'+s.short+'</strong><span class="level"><b style="background:'+colors[i]+'"></b>'+saturation(g.ponds[i])+'% saturated</span></button>').join('');
}
function inspector(){
 if(g.done){
  $('#work').innerHTML='<div class="end"><span class="overline">Season closed · '+g.seed+'</span><h2>'+(wins(g)?(g.orders.every(Boolean)?'A full ledger':'The saltworks thrives'):'The ships depart')+'</h2><p>'+g.orders.filter(Boolean).length+' of 3 orders shipped · '+score(g)+' coins earned.</p><p>'+(wins(g)?'Your buyers will return next season.':'Two orders were needed to keep the saltworks open.')+'</p><div class="end-actions"><button class="btn primary" data-menu="restart">Replay this seed</button><button class="btn" data-menu="season">Choose a season</button><button class="btn" data-menu="log">Review shifts</button></div></div>';return;
 }
 const p=g.ponds[selected],s=SITES[selected],sat=saturation(p);
 let button,hint;
 if(selected<2){
  const amt=pumpSize(g,selected),salt=p.w>0?p.d*amt/p.w:0;
  button=actionButton('pump'+selected,'Pump to '+SITES[selected+1].short.toLowerCase(),'pump');
  hint=amt>0?'Move '+fmt(amt)+' L and '+fmt(salt)+' kg of dissolved salt downstream.':'The next basin needs room or this basin needs water.';
 }else{
  const available=Math.floor(p.s+1e-8);
  button=actionButton('harvest','Rake '+available+' kg into store','harvest');
  hint=available?'Gather whole kilograms before rain dissolves them.':'Wait for the water to evaporate, or pump in more concentrated brine.';
 }
 $('#work').innerHTML='<div class="detail-top"><span class="tag">Basin '+dd(selected+1)+' / '+s.role+'</span><span class="type-icon">'+icon('pond')+'</span></div><h2>'+s.name+'</h2><p class="sub">'+['Deep reserve for feeding the works.','Shallow water thickens in the sun.','Rake the salt left by the retreating brine.'][selected]+'</p><div class="meter-top"><span>Brine saturation</span><b>'+sat+'%</b></div><div class="meter"><span style="width:'+sat+'%"></span></div><div class="amounts"><div><span>Water</span><b>'+fmt(p.w)+' L</b></div><div><span>Dissolved</span><b>'+fmt(p.d)+' kg</b></div><div><span>Crystals</span><b>'+fmt(p.s)+' kg</b></div></div><div class="actionarea">'+(message?'<p class="notice">'+message+'</p>':'')+'<p class="actionhint">'+hint+' One day per shift.</p>'+button+actionButton('rest','Wait a day','rest',false)+'</div>';
}
function orders(){
 $('#store').innerHTML='<div class="inventory">'+icon('storage')+'Salt store <b>'+g.stock+' kg</b></div>';
 $('#contracts').innerHTML=CONTRACTS.map((o,i)=>{
 const shipped=g.orders[i],late=!shipped&&(g.day>o.due||g.done),ready=possible(g,'ship'+i);
 return '<article class="order"><div class="order-meta"><span>'+o.kind+'</span><span>By day '+dd(o.due)+'</span></div><h3>'+o.name+'</h3><div class="orderline"><span>'+o.need+' kg salt</span><span class="price">'+icon('coin')+o.price+' coins</span></div>'+(ready?'<button class="ship" data-act="ship'+i+'">Ship '+o.need+' kg →</button>':'<span class="chip">'+(shipped?'✓ Shipped':late?'Closed':Math.max(0,o.need-g.stock)+' kg still needed')+'</span>')+'</article>';
 }).join('');
}
function render(){
 weather();showMap();inspector();orders();
 $('#count').textContent='('+g.history.length+')';
 $('#saveNote').textContent=(storageOK?'Saved on this device':'Session only')+' · Seed '+g.seed;
}
function commit(act){
 const n=advance(g,act);if(!n)return;
 g=n;const h=g.history.at(-1);
 message=h.result;save();render();say('Day '+h.day+'. '+h.result+' '+(g.done?'Season closed.':'Day '+g.day+' begins.'));
}
let opener=null;
function modal(title,body){
 if(!$('#dialog').open)opener=document.activeElement;
 $('#dialogBody').innerHTML='<h2 id="dialogTitle">'+title+'</h2>'+body;
 $('#dialog').setAttribute('aria-labelledby','dialogTitle');
 if(!$('#dialog').open)$('#dialog').showModal();
 $('#closeDialog').focus();
}
function close(){if($('#dialog').open)$('#dialog').close();}
$('#dialog').addEventListener('close',()=>{if(opener?.isConnected)opener.focus();});
function guide(){
 modal('Field guide','<p>Ship any two of the three orders in twelve days. Each pump, harvest, shipment or wait takes one day. Weather arrives after your action.</p><ol><li><b>Follow the brine.</b> Select a basin on the map. Pump up to 10 L from the intake to the concentrator, or from the concentrator to the crystal beds. The dissolved salt travels with the water.</li><li><b>Watch the weather.</b> Clear sky and wind evaporate water. When brine reaches 100% saturation the excess salt forms crystals. Shallow crystal beds dry fastest. Rain can dissolve unharvested crystals.</li><li><b>Rake and ship.</b> Only crystal beds are raked, in whole kilograms. Two kilograms are already ready there on day one. Ship from the ledger on or before the due day.</li></ol><p class="smallprint">The seed fixes the weather for the whole season. Shift log records every move. Native Tab and Enter move through the controls.</p>');
}
function season(){
 const url=new URL(location.href);url.search='';url.searchParams.set('seed',g.seed);url.hash='';
 modal('Season menu','<p>Share a seed to play the same weather sequence. Starting a season replaces the run saved on this device.</p><label for="seed">Season seed</label><input id="seed" type="text" maxlength="18" value="'+g.seed+'" autocomplete="off" spellcheck="false"><button id="startSeed" class="btn primary">Start this seed</button><button id="randomSeed" class="btn secondary">Start a new random seed</button><label for="share">Share this season</label><input id="share" readonly><button id="copy" class="btn">Copy seed link</button>');
 $('#share').value=url.href;
}
function logbook(){
 modal('Shift log','<p>Season '+g.seed+' · '+score(g)+' coins earned.</p>'+(g.history.length?'<ol class="loglist">'+g.history.map(h=>'<li><b>Day '+dd(h.day)+'</b> · '+h.weather+'<br>'+h.result+' <small>Weather '+(h.change>=0?'formed ':'dissolved ')+fmt(Math.abs(h.change))+' kg in the beds.</small></li>').join('')+'</ol>':'<p class="smallprint">Your first shift will appear here.</p>'));
}
function newgame(seed){
 g=start(seed);selected=1;message='';save();
 const url=new URL(location.href);url.search='';url.searchParams.set('seed',g.seed);url.hash='';
 history.replaceState(null,'',url);close();render();say('Season '+g.seed+' started.');
}
document.addEventListener('click',e=>{
 const b=e.target.closest('button');if(!b)return;
 if(b.hasAttribute('data-act')){commit(b.dataset.act);return;}
 if(b.hasAttribute('data-i')){
  const ref=b.classList.contains('reading');selected=Number(b.dataset.i);message='';showMap();inspector();
  if(ref)$('#readings').querySelectorAll('button')[selected].focus({preventScroll:true});
  say(SITES[selected].name+' selected. '+saturation(g.ponds[selected])+' percent saturated.');return;
 }
 const id=b.dataset.menu||b.id;
 if(id==='guide')guide();if(id==='season')season();if(id==='log')logbook();if(id==='closeDialog')close();
 if(id==='restart')newgame(g.seed);
 if(id==='startSeed')newgame($('#seed').value);
 if(id==='randomSeed'){const bits=new Uint32Array(1);crypto.getRandomValues(bits);newgame('TIDE-'+bits[0].toString(36));}
 if(id==='copy'){const input=$('#share');input.select();navigator.clipboard?.writeText(input.value).then(()=>b.textContent='Link copied').catch(()=>b.textContent='Link selected for copying');}
});
save();render();
