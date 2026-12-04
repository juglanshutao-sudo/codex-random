'use strict';
const G=Loans, $=id=>document.getElementById(id), slotNames=G.keys;
const STORE='museum-of-loans.993475da.v1';
let s, choice=0, pos=null, storageNote='Saved on this device', lastMessage='';
const cityNames={Flora:'Botanical studies',Form:'Objects in profile',Place:'Views from afar',Ensemble:'The ensemble'};
let urlSeed=new URLSearchParams(location.search).get('seed');
function signed(value){return value>=0?'+'+value:String(value);}
function showMonth(turn){return G.months[(turn-1)%12]+(turn>12?' next year':'');}
function shortMonth(turn){return G.months[(turn-1)%12].slice(0,3)+(turn>12?' +1y':'');}
function readSeason(){
  const text=localStorage.getItem(STORE);
  if(!text)return null;
  try{
    const data=JSON.parse(text);
    return {state:G.restore(data.season),choice:data.choice,pos:data.pos};
  }catch{return null;}
}
function load(){
  try{
    const data=readSeason();
    if(data&&(urlSeed===null||Number(urlSeed)===data.state.seed)){
      s=data.state;
      const menu=G.offers(s);
      if(data.choice===null||Number.isInteger(data.choice)&&menu[data.choice])choice=data.choice;
      if(choice!==null&&Number.isInteger(data.pos)&&data.pos>=0&&data.pos<6)pos=data.pos;
      return;
    }
    if(data)storageNote='Another edition is saved · use New edition to replace it';
  }catch{storageNote='Device storage unavailable · session only';}
  const seed=urlSeed!==null&&/^\d{1,6}$/.test(urlSeed)?Number(urlSeed):1847;
  s=G.initial(seed);
}
// Equal move counts are not equal seasons: drafts refer to exact seeded offers.
function sameSeason(a,b){return JSON.stringify(G.pack(a))===JSON.stringify(G.pack(b));}
function writeSeason(prior,next,draft,position,{replace=false}={}){
  try{
    const latest=readSeason();
    if(!replace&&(latest?!sameSeason(latest.state,prior):G.pack(prior).moves.length!==0)){
      storageNote='Another tab changed the saved season · reload before saving';
      return false;
    }
    const season=G.pack(!replace&&latest&&next===prior?latest.state:next);
    localStorage.setItem(STORE,JSON.stringify({season,choice:draft,pos:position}));
    storageNote='Saved on this device';
  }catch{storageNote='Device storage unavailable · session only';}
  return true;
}
function art(o){const w=G.works[o.work];return '<img src="assets/'+w.art+'.webp" alt="">';}
function desc(o){const w=G.works[o.work];return w.title+', '+w.family+', '+o.base+' prestige per month, due '+showMonth(o.due);}
function tallyText(p,fee=0){return 'Works +'+p.works+' · Neighbors +'+p.pairs+' · Brief +'+p.focus+(fee?' · Early return −'+fee:'');}
function wallRender(board,preview,done){
  const selected=preview&&choice!==null?pos:null;
  const links=G.tally(s,board).links;
  $('wall').innerHTML=board.map((o,i)=>{
    const isNew=i===selected, old=s.wall[i],label=o?G.works[o.work]:null;
    const linkClass=(links.some(([a,b])=>a===i&&b===i+1)?' link-right':'')+(links.some(([a,b])=>a===i&&b===i+3)?' link-down':'');
    const tip=done?(o?desc(o):'Empty position'):(old?'Replace '+desc(old)+' (2 prestige fee)':'Hang at '+slotNames[i]);
    const surface=o?'<span class="frame">'+art(o)+'</span>':done?'':'<span class="cross">+</span>';
    const caption=o?'<small class="plaque"><b>'+label.title+'</b><span>'+label.family+' · Due '+shortMonth(o.due)+'</span></small>':'<small>'+slotNames[i]+' · '+(done?'Empty':'Available')+'</small>';
    const classes='slot '+(o?'filled':'empty')+(done?' archived':'')+(isNew?' chosen':'')+linkClass;
    const content='<span class="surface">'+surface+(isNew?'<b class="proof">PROOF</b>':'')+'</span>'+caption;
    if(done)return '<div class="'+classes+'" aria-label="'+slotNames[i]+'. '+tip+'">'+content+'</div>';
    return '<button type="button" class="'+classes+'" data-pos="'+i+'" aria-pressed="'+isNew+'" aria-label="'+slotNames[i]+'. '+tip+'" title="'+tip+'">'+content+'</button>';
  }).join('');
}
function render(){
  const done=s.turn>12, month=done?'Season complete':G.months[s.turn-1],menu=G.offers(s);
  const preview=!done&&(choice===null||pos!==null)?G.project(s,choice,pos):null;
  const last=s.history.at(-1);
  const board=done?last.shown:preview?preview.wall:s.wall;
  $('month-name').textContent=month;
  $('season-label').textContent=done?'Closing exhibition':'Season calendar  /  Month '+String(s.turn).padStart(2,'0')+' of 12';
  const theme=G.focus(s);
  $('theme').textContent=done?'The year in review':cityNames[theme];
  $('theme-rule').textContent=done?'All loans have been returned.':theme==='Ensemble'?'+6 for all three families on view.':'+2 for each '+theme+' work on view.';
  $('total').textContent=s.total;
  $('occupied').textContent=done?'December hang':board.filter(Boolean).length+' / 6 on view';
  wallRender(board,preview,done);
  $('edition-num').textContent=String(s.seed).padStart(4,'0');
  $('edition-footer').textContent='Season edition '+String(s.seed).padStart(4,'0');
  $('save-status').textContent=storageNote;
  $('availability').textContent=done?'Season archive':menu.length+' available';
  $('offers').innerHTML=done?'<div class="end-panel"><h3>The closing catalogue</h3><p>Your twelve exhibitions earned <b>'+s.total+' prestige</b>. '+(s.total>=200?'You reached the 200-point season goal.':'The season goal was 200.')+' The register preserves every hang and return.</p><button class="primary" data-open="ledger">View season register →</button></div>':menu.map((o,i)=>{
    const w=G.works[o.work],on=choice===i;
    return '<button class="offer'+(on?' active':'')+'" data-choice="'+i+'" aria-pressed="'+on+'" aria-label="Select '+desc(o)+'">'+art(o)+'<span><span class="famil '+w.family.toLowerCase()+'">'+w.family+'</span><h3>'+w.title+'</h3><span class="terms">+'+o.base+' / month · Due '+shortMonth(o.due)+'</span></span><i class="selector" aria-hidden="true"></i></button>';
  }).join('');
  const coming=board.filter(Boolean).sort((a,b)=>a.due-b.due).slice(0,2);
  $('due-list').innerHTML=done?'':'<div class="kicker">Next returns</div>'+coming.map(o=>'<div class="due-line"><span>'+shortMonth(Math.min(12,o.due))+'</span><b>'+G.works[o.work].title+'</b></div>').join('');
  $('offer-foot').textContent=done?'':"Choose one loan, then a wall position.";
  $('pass').textContent=done?'New edition':choice===null?'Choose a loan':'Keep current hang';
  $('commit').disabled=!done&&!preview;
  $('commit').textContent=done?'Replay this edition ↻':'Open exhibition →';
  $('decision-title').textContent=done?'Final exhibition':preview?'Exhibition proof · '+month:'Plan your hang';
  if(done)$('decision').textContent='December earned '+last.gain+' prestige.';
  else if(!preview)$('decision').textContent='Choose a position for '+G.works[menu[choice].work].title+'.';
  else{
    const headline=choice===null?'Keep the current hang':G.works[menu[choice].work].title+' at '+slotNames[pos];
    $('decision').innerHTML=headline+' · <b>'+signed(preview.gain)+'</b><div class="breakdown">'+tallyText(preview.points,preview.fee)+(preview.early?' · Return '+G.works[preview.early.work].title+' early':'')+'</div>';
    if(choice!==null){
      const baseline=G.project(s,null,null).gain;
      $('decision').innerHTML+='<button class="compare-link" data-open="forecast">Compare with keeping the wall ('+signed(baseline)+') →</button>';
    }
  }
  $('receipt').textContent=lastMessage||(last?G.months[last.turn-1]+' closed at '+signed(last.gain)+'. '+last.returned.length+' loan'+(last.returned.length===1?'':'s')+' returned.':'');
  const link=document.querySelector('.mobile-link');
  link.textContent=done?'Season archive ↓':'Choose loan ↓';
  link.href='#desk';
}
function changeDraft(newChoice,newPos){
  choice=newChoice;pos=newPos;writeSeason(s,s,choice,pos);render();
}
function openDialog(label,html){
  $('dialog-label').textContent=label;
  $('dialog-content').innerHTML=html;
  const dialog=$('dialog');
  if(!dialog.open)dialog.showModal();
  dialog.scrollTop=0;
}
function rules(){
  openDialog('Curator’s handbook','<h2>How to play</h2><p>Earn 200 prestige over twelve exhibitions. Two loans are already on your wall.</p><ol><li><b>Choose a loan</b> at the desk and select one of six wall positions. You may keep the current hang instead.</li><li><b>Read the exhibition proof.</b> Every work earns its printed monthly rate. A pair from the same family sharing a horizontal or vertical edge earns 3 extra. The current brief adds its own bonus.</li><li><b>Open the exhibition.</b> The wall scores once. Loans due this month then go home. Replacing a work before opening returns it immediately for a 2-point fee, even in its final month.</li></ol><h3>Brief calendar</h3><p>Jan–Mar · Flora +2 each<br>Apr–Jun · Form +2 each<br>Jul–Sep · Place +2 each<br>Oct–Dec · All three families together +6</p><p style="margin-top:12px">The register lets you revisit each month. All remaining loans go home after the December exhibition.</p>');
}
function forecast(){
  if(choice===null||pos===null||s.turn>12)return;
  const forecast=G.compareHang(s,choice,pos);
  const loan=G.offers(s)[choice], prior=s.wall[pos];
  const name=G.works[loan.work].title;
  const caption=prior?'Replace '+G.works[prior.work].title+' at '+slotNames[pos]+' with '+name+' for a 2-point early return fee.':'Hang '+name+' at '+slotNames[pos]+'.';
  const rows=forecast.rows.map(row=>'<tr><th scope="row">'+G.months[row.turn-1]+'</th><td>'+row.keep.gain+'</td><td>'+row.draft.gain+'</td><td>'+signed(row.delta)+'</td></tr>').join('');
  function returns(event){
    return event.returned.map(o=>G.works[o.work].title+' ('+o.reason.toLowerCase()+')').join(', ')||'None';
  }
  const schedule=forecast.rows.map(row=>{
    const kept=returns(row.keep),drafted=returns(row.draft);
    return '<li><b>'+G.months[row.turn-1]+'</b> '+(kept===drafted?'Both · '+kept:'Keep · '+kept+'<br><span>Draft · '+drafted+'</span>')+'</li>';
  }).join('');
  openDialog('Exhibition planning','<h2>Compare hangs</h2><p>'+caption+' The keep column opens the current wall.</p><table class="forecast"><caption>Monthly prestige assuming no later acquisitions</caption><thead><tr><th scope="col">Month</th><th scope="col">Keep</th><th scope="col">Draft</th><th scope="col">Change</th></tr></thead><tbody>'+rows+'</tbody><tfoot><tr><th scope="row">Total</th><td>'+forecast.keep+'</td><td>'+forecast.draft+'</td><td>'+signed(forecast.delta)+'</td></tr></tfoot></table><h3>Loan returns</h3><ul class="return-forecast">'+schedule+'</ul><p class="forecast-note">An early replacement is returned before scoring. Scheduled due dates and seasonal briefs apply in both columns.</p><div class="modal-actions"><button class="primary" data-dismiss>Back to the wall</button></div>');
}
function ledger(){
  openDialog('Season edition '+s.seed,'<h2>Loan register</h2>'+(s.history.length?s.history.map(h=>'<div class="archive-row"><button data-history="'+(h.turn-1)+'">'+G.months[h.turn-1]+' →</button><span>'+h.returned.length+' returned · <b>'+signed(h.gain)+'</b></span></div>').join(''):'<p>Open your January exhibition to record the first hang and its returns.</p>'));
}
function historyPage(i){
  const h=s.history[i];
  if(!h)return;
  const returned=h.returned.map(r=>G.works[r.work].title+' · '+r.reason+' (due '+shortMonth(r.due)+')');
  openDialog('Loan register / '+String(h.turn).padStart(2,'0')+' of '+String(s.history.length).padStart(2,'0'),'<h2>'+G.months[i]+' · '+signed(h.gain)+'</h2><p>'+ (h.work===null?'Kept the current hang.':'Hung '+G.works[h.work].title+' at '+slotNames[h.at]+'.')+'</p><div class="mini-wall">'+h.shown.map(o=>o?'<img src="assets/'+G.works[o.work].art+'.webp" alt="'+G.works[o.work].title+'">':'<span aria-label="Empty"></span>').join('')+'</div><p>'+tallyText(h.points,h.fee)+'</p><h3>Return record</h3><p>'+(returned.length?returned.join('<br>'):'No loans returned this month.')+'</p><div class="history-nav"><button data-history="'+(i-1)+'" '+(i===0?'disabled':'')+'>← Earlier</button><button data-open="ledger">All months</button><button data-history="'+(i+1)+'" '+(i===s.history.length-1?'disabled':'')+'>Later →</button></div>');
}
function edition(replay=false){
  openDialog('Season editions',replay?'<h2>Replay edition '+s.seed+'?</h2><p>Return to January with the same opening wall and seeded offers. This replaces the current season register.</p><div class="modal-actions"><button class="primary" id="replay-confirm">Start replay →</button><button data-dismiss>Keep register</button></div>':'<h2>Open a new edition</h2><p>Each edition changes the loan offers. Starting again replaces this device’s current register.</p><form id="new-form"><label for="new-seed">Edition number (0–999999)</label><input id="new-seed" inputmode="numeric" required type="number" min="0" max="999999" step="1" value="'+Math.floor(Math.random()*1000000)+'"><div class="modal-actions"><button class="primary" type="submit">Start season →</button><button type="button" data-dismiss>Keep current season</button></div></form>');
}
function start(seed){
  const next=G.initial(seed);writeSeason(s,next,0,null,{replace:true});
  s=next;choice=0;pos=null;lastMessage='';
  if(urlSeed!==null){const u=new URL(location.href);u.searchParams.set('seed',seed);try{history.replaceState(null,'',u);urlSeed=String(seed);}catch{}}
  $('dialog').close();render();window.scrollTo(0,0);
}
const openers={rules,ledger,edition,forecast};
document.addEventListener('click',event=>{
  const el=event.target.closest('button');
  if(!el||el.disabled)return;
  if(el.hasAttribute('data-open'))return openers[el.dataset.open]();
  if(el.hasAttribute('data-history'))return historyPage(Number(el.dataset.history));
  if(el.hasAttribute('data-dismiss')||el.id==='close-dialog')return $('dialog').close();
  if(el.id==='replay-confirm')return start(s.seed);
  if(el.hasAttribute('data-choice')){
    const i=Number(el.dataset.choice);
    changeDraft(i,null);
    if(phoneLayout.matches){
      $('gallery').scrollIntoView({block:'start'});
      (document.querySelector('button.slot.empty')||document.querySelector('button.slot')).focus({preventScroll:true});
    }else document.querySelector('[data-choice="'+i+'"]').focus({preventScroll:true});
  }
  if(el.hasAttribute('data-pos')){
    const i=Number(el.dataset.pos);
    changeDraft(choice===null?0:choice,i);
    document.querySelector('[data-pos="'+i+'"]').focus({preventScroll:true});
  }
  if(el.id==='pass'){
    if(s.turn>12)return edition();
    changeDraft(choice===null?0:null,null);
  }
  if(el.id==='commit'){
    if(s.turn>12)return edition(true);
    const next=G.close(s,choice,pos);
    if(!writeSeason(s,next,0,null)){render();return;}
    s=next;choice=0;pos=null;lastMessage='';render();
    document.querySelector('#month-name').scrollIntoView({block:'nearest'});
    if(s.turn<=12)document.querySelector('.offer')?.focus({preventScroll:true});
  }
});
document.addEventListener('submit',event=>{
  if(event.target.id==='new-form'){event.preventDefault();start(Number($('new-seed').value));}
});
const phoneLayout=matchMedia('(max-width:700px)');
function placeConfirmation(){
  const anchor=document.querySelector(phoneLayout.matches?'.hang':'.workspace');
  anchor.after(document.querySelector('.dispatch'));
}
phoneLayout.addEventListener('change',placeConfirmation);
placeConfirmation();load();render();
