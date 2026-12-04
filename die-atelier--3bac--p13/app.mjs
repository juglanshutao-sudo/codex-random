import {MATERIAL,FACES,REFITS,LIMIT,ROUNDS,start,current,options,seals,tally,act,encode,decode,chance,forecast} from './game.mjs';
import {tray,instrument} from './art.mjs';
const el=id=>document.getElementById(id), STORAGE='die-atelier/run-v1';
const sym=f=>'<span aria-hidden="true" class="sym '+f+'">'+({b:'✹',bb:'✹',g:'◆',gg:'◆',p:'◈'}[f])+'</span>';
const percent=p=>p===0?'0%':p===1?'100%':(100*p).toFixed(1)+'%';
const btn=(action,label,style='',attrs='')=>'<button data-action="'+action+'" class="'+style+'" '+attrs+'>'+label+'</button>';
let live=start('GILD-24'), view=null, step=0, slot=0, pick='bb', alertText='', storageOK=true;
let saved;
try{saved=localStorage.getItem(STORAGE);}catch{storageOK=false;alertText='Local run could not be restored. A fresh bench is ready.';}
if(saved)try{live=decode(saved);}catch{alertText='Local run could not be restored. A fresh bench is ready.';}
const state=()=>view||live;
const narrate=(before,e)=>{
  const [t,i,m]=e;
  if(t==='roll'){const pair=current(before).casts[before.rolls];return 'Cast '+(before.rolls+1)+' · '+pair.map(k=>'F'+(k+1)+' '+FACES[before.faces[k]].name).join(' / ');}
  if(t==='give'){const amount=Math.min(FACES[before.faces[before.pair[i]]][m],current(before)[m]-before.given[m]);return 'Cast '+(i?'B':'A')+' supplied '+amount+' '+MATERIAL[m].toLowerCase()+'.';}
  if(t==='fit')return 'F'+(i+1)+' refitted with '+FACES[m].name.toLowerCase()+'.';
  return t==='melt'?'Cast melted into 1 shim.':'Die kept intact for the next order.';
};
function persist(){try{localStorage.setItem(STORAGE,encode(live));storageOK=true;}catch{storageOK=false;}}
function draw(){
  const s=state(),canvas=el('tray');
  if(canvas)tray(canvas,s.faces,s.pair||[0,5],!!s.pair);
  if(el('art'))instrument(el('art'),current(s).art);
}
function orderCard(s) {
  const o=current(s);
  return '<aside class="order" aria-label="Current commission"><div class="order-top"><div class="section-cap">COMMISSION DOCKET</div><span class="stamp">ORDER '+String(s.round+1).padStart(2,'0')+' / 05</span></div><canvas class="order-art" id="art" aria-hidden="true"></canvas><h2>'+o.name+'</h2>'+
  Object.keys(MATERIAL).map(m=>'<div class="material-row">'+sym(m)+MATERIAL[m]+'<b>'+s.given[m]+' / '+o[m]+'</b></div>').join('')+
  '<div class="summary"><span>Seals <strong>'+seals(s)+'</strong> · need 3</span><span>Completion odds <strong>'+percent(forecast(s))+'</strong></span></div></aside>';
}
function bench(s){
  let title='Cast the die twice',desc='Choose one result for this order, or melt the pair into a shim.';
  let moves=btn('roll','Roll the die twice →','amber');
  if(s.phase==='choose'){
    title='Choose a cast';desc='Use one material below. The other cast is discarded.';
    moves='';
    [0,1].forEach(i=>{const k=s.faces[s.pair[i]];for(const m of options(s,i)){const n=Math.min(FACES[k][m],current(s)[m]-s.given[m]);moves+=btn('give',(i?'B':'A')+' · +'+n+' '+MATERIAL[m],'amber','data-i="'+i+'" data-m="'+m+'"');}});
    if(!moves)desc='Neither cast supplies a missing material. Melt this pair for a shim.';
    moves+=btn('melt','Melt · +1 shim','melt');
  }
  const lights=Array.from({length:4},(_,i)=>'<i class="'+(i<s.rolls?'used':'')+'"></i>').join('');
  return '<div class="bench"><div class="bench-head"><span class="section-cap">CASTING TRAY</span><span class="lights">'+lights+' &nbsp; '+(4-s.rolls)+' pairs left</span></div><canvas class="tray" id="tray" aria-label="'+(s.pair?'Cast A '+FACES[s.faces[s.pair[0]]].name+', Cast B '+FACES[s.faces[s.pair[1]]].name:'Two views of your current die')+'" role="img"></canvas><div class="controls"><h2>'+title+'</h2><p>'+desc+'</p><div class="actions">'+moves+'</div></div></div>';
}
function tile(s,i,button=false){
  const f=s.faces[i],body=sym(f)+'<span><small class="rack-num">F'+(i+1)+'</small>'+FACES[f].name+'</span>';
  return button?btn('slot',body,'tile '+(i===slot?'on':''),'data-i="'+i+'" aria-pressed="'+(i===slot)+'" aria-label="Socket F'+(i+1)+', '+FACES[f].name+'"'):'<div class="tile">'+body+'</div>';
}
function rack(s){
  const hits=Object.keys(MATERIAL).map(m=>MATERIAL[m]+' '+s.faces.filter(f=>FACES[f][m]).length+'/6').join(' · ');
  return '<section class="rack"><div class="rack-head"><div><h2>Your die faces</h2><p>Each socket has a 1 in 6 chance on a single cast.</p></div><span class="inventory">'+s.shims+' shims</span></div><div class="rack-grid">'+s.faces.map((_,i)=>tile(s,i)).join('')+'</div><div class="rack-stats"><span>Single-cast material odds</span><b>'+hits+'</b></div></section>';
}
function manifest(s, proposed){
  const lines=s.orders.slice(s.round+1).map((o,i)=>{
    const keep=chance(s.faces,o.b,o.g,LIMIT), fit=chance(proposed,o.b,o.g,LIMIT);
    const direction=fit>keep+.000001?'up':fit<keep-.000001?'down':'flat';
    return '<tr><th scope="row">'+o.name+'<small>'+o.b+' brass · '+o.g+' glass</small></th><td>'+percent(keep)+'</td><td class="'+direction+'">'+percent(fit)+'</td></tr>';
  }).join('');
  return '<aside class="manifest"><div class="section-cap">ORDER BOOK</div><h3>Refit forecast</h3><p>Best seal chance for each remaining order, assuming you keep this die for all of them.</p><table><thead><tr><th>Commission</th><th>Current</th><th>Refitted</th></tr></thead><tbody>'+lines+'</tbody></table></aside>';
}
function shop(s){
  const next=s.orders[s.round+1],line=s.book.at(-1),before=chance(s.faces,next.b,next.g,LIMIT),after=s.faces.slice();
  after[slot]=pick;
  const can=s.shims>=2&&s.faces[slot]!==pick;
  return '<div class="refit-grid"><section class="shop"><div class="shop-head"><div class="section-cap">REFIT BENCH · ORDER '+(s.round+1)+' CLOSED</div><strong class="inventory">'+s.shims+' shims</strong></div><h2>'+line.name+(line.done?' sealed':' unfinished')+'</h2><p>'+(line.done?'Earned 1 shim. ':'')+'Fit one permanent face for 2 shims, or keep the die.</p><p><b>Next order · '+next.name+'</b> · '+next.b+' brass + '+next.g+' glass in 4 pairs.</p><div class="tiny">1 · CHOOSE A SOCKET</div><div class="rack-grid">'+s.faces.map((_,i)=>tile(s,i,true)).join('')+'</div><div class="tiny">2 · CHOOSE ITS REPLACEMENT</div><div class="chooser">'+REFITS.map(f=>btn('pick',sym(f)+' '+FACES[f].name,'choice '+(f===pick?'on':''),'data-m="'+f+'" aria-pressed="'+(f===pick)+'"')).join('')+'</div><p>'+({bb:'Twin brass delivers up to 2 brass.',gg:'Twin glass delivers up to 2 glass.',p:'Prism delivers 1 brass or 1 glass. Choose after rolling.'}[pick])+'</p><div class="fit-odds">Next-order completion odds &nbsp; <b>'+percent(before)+' → '+percent(chance(after,next.b,next.g,LIMIT))+'</b></div><div class="actions">'+btn('fit','Fit F'+(slot+1)+' · 2 shims','primary',!can?'disabled':'')+btn('hold','Keep die →')+'</div>'+(!can?'<p>'+(s.shims<2?'You need 2 shims to refit.':'This socket already has that face.')+'</p>':'')+'</section>'+manifest(s,after)+'</div>';
}
function ended(s){
  return '<section class="end"><div class="section-cap">CAMPAIGN CLOSED</div><h2>'+(seals(s)>=3?'Guild charter earned':'The guild defers your charter')+'</h2><p><b>'+seals(s)+' of 5 commissions sealed · '+tally(s)+' workshop points.</b> Earn a charter by sealing at least 3.</p><div class="end-list">'+s.book.map((l,i)=>'<span>'+l.name+' <b>'+(l.done?'Sealed':'Unfinished')+' · '+l.given.b+'B / '+l.given.g+'G</b></span>').join('')+'</div><div class="actions">'+btn('review','Replay decisions','primary')+btn('new','Start another run')+'</div></section>';
}
function render(focus=''){
  const s=state();el('seed-label').textContent=s.seed;el('notice').textContent=alertText;
  const bar=el('replay-bar');bar.hidden=!view;
  if(view){bar.innerHTML='<b>Replay '+step+' / '+live.events.length+'</b> '+btn('prev','← Previous','',step===0?'disabled':'')+btn('next','Next →','',step===live.events.length?'disabled':'')+btn('exit','Return to live run');}
  el('board').innerHTML=(s.phase==='shop'?shop(s):s.phase==='end'?ended(s):'<div class="grid">'+bench(s)+orderCard(s)+'</div>')+(s.phase==='shop'?'':rack(s));
  if(view)el('board').querySelectorAll('button').forEach(x=>x.disabled=true);
  el('save-status').textContent=!storageOK?'Local saving unavailable · export in Run ledger':view?'Viewing decision history':'Autosaves after each decision';
  draw();
  if(focus){const target=document.querySelector(focus);if(target)target.focus({preventScroll:true});}
}
function commit(e){
  if(view)return;
  const previous=live;
  try{live=act(live,e);alertText=narrate(previous,e);slot=0;pick='bb';persist();render('#board button:not(:disabled)');}
  catch(err){alertText=err.message;render();}
}
function review(n){
  step=Math.max(0,Math.min(n,live.events.length));view=live.events.slice(0,step).reduce(act,start(live.seed));
  alertText=step?narrate(live.events.slice(0,step-1).reduce(act,start(live.seed)),live.events[step-1]):'Opening bench before the first decision.';
  el('modal').close();render('#replay-bar button:not(:disabled)');
}
function modal(title,html){
  el('dialog-title').textContent=title;el('dialog-body').innerHTML=html;
  if(!el('modal').open)el('modal').showModal();
}
function guide(){modal('Field guide','<div class="guide"><h3>Earn the guild charter</h3><p>Seal at least three of five commissions. Each order gives you four pairs of casts. Complete both material lines to seal early and earn one shim.</p><h3>Cast, allocate, refit</h3><p>Roll the same six-sided die twice, independently. Choose A or B and deliver its face value. Extra units beyond the target are lost. Melt the whole pair instead to earn one shim.</p><p>Between orders, spend two shims to replace one face permanently. Twin faces supply two of a single material. A prism gives one of either material. Shims carry forward, materials do not.</p><h3>Read the odds</h3><p>The fraction on the rack is for a single roll. The commission percentage is the best chance of finishing with the remaining pairs if you always select for this order. After a roll it also accounts for the visible pair. Melting or planning ahead can give a different result.</p><h3>Score and replay</h3><p>Each delivered unit scores one point, each sealed commission adds three and each remaining shim adds one. Orders and roll slots are fixed by seed. Use the Run ledger to start another seed, review decisions or transfer a save.</p></div>');}
function ledger(){
  modal('Run ledger','<div class="ledger"><p><b>Seed <span id="ledger-seed"></span></b> · '+live.events.length+' decisions recorded. The ledger always holds the live run.</p><div class="actions">'+btn('review','Review decisions','primary')+'</div><label for="seed">New campaign seed</label><input id="seed" maxlength="40" autocomplete="off"><p>A new campaign replaces this bench. To keep it, copy the run file below.</p><div class="actions">'+btn('seeded','Start this seed')+btn('random','Generate seed')+'</div><details><summary>Transfer run file</summary><label for="file">Run JSON</label><textarea id="file" spellcheck="false"></textarea><p>Copy this file to save. Paste a run and restore to replace this bench.</p><div class="actions">'+btn('import','Restore pasted run')+btn('select','Select run text')+'</div></details><p class="dialog-error" id="dialog-error" role="status"></p></div>');
  el('ledger-seed').textContent=live.seed;el('seed').value=live.seed;el('file').value=encode(live);
}
function replace(s,msg){live=s;view=null;slot=0;pick='bb';alertText=msg;persist();el('modal').close();render();}
document.addEventListener('click',e=>{
  const target=e.target.closest('button');if(!target)return;
  const {action,i,m}=target.dataset;
  if(action==='roll'||action==='melt'||action==='hold')return commit([action]);
  if(action==='give')return commit(['give',Number(i),m]);
  if(action==='slot'){slot=Number(i);return render('[data-action="slot"][data-i="'+i+'"]');}
  if(action==='pick'){pick=m;return render('[data-action="pick"][data-m="'+m+'"]');}
  if(action==='fit')return commit(['fit',slot,pick]);
  if(action==='review')return review(0);
  if(action==='prev'||action==='next')return review(step+(action==='prev'?-1:1));
  if(action==='exit'){view=null;alertText='Returned to your live run.';return render('#log');}
  if(action==='new'||target.id==='log')return ledger();
  if(target.id==='rules')return guide();
  if(target.id==='close')return el('modal').close();
  if(action==='select'){el('file').select();return;}
  if(action==='random'){const bytes=new Uint32Array(1);crypto.getRandomValues(bytes);el('seed').value='GUILD-'+bytes[0].toString(36).toUpperCase();return;}
  try{
    if(action==='seeded')return replace(start(el('seed').value),'New campaign started.');
    if(action==='import')return replace(decode(el('file').value),'Run restored.');
  }catch(err){el('dialog-error').textContent=err.message;}
});
window.addEventListener('resize',draw);
render();
