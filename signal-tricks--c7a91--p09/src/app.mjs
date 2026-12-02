import {readTicket,writeTicket,makeCertificate} from './exchange.mjs';
import {DEALS} from './deals.mjs';
import {SUITS,suit,rank,cardName,legalCards,outcome,replay,analyze,compatible,bits} from './solver.mjs';
import {fresh,restore,books,officialMask,recordContract} from './state.mjs';
const root=document.querySelector('#game'), announce=document.querySelector('#announce'), dialog=document.querySelector('#guide');
const key='signal-tricks.coastal.v1';
let state=fresh(),storageOK=true,replayView=null,message='';
try {state=restore(JSON.parse(localStorage.getItem(key)));} catch {message='Saved data could not be read. A fresh station is ready.';}
const fmt=n=>String(n).padStart(2,'0');
const exchange=document.querySelector('#exchange'),ticketCode=document.querySelector('#ticket-code');
const sharedPlay=()=>state.mode==='play' && state.shared;
function routeFor(s,free) {return free?s.draft:sharedPlay()?state.shared.route:s.route;}
function targetFor(d) {return sharedPlay()?state.shared.target:d.target;}
function maskFor(d) {return sharedPlay()?state.shared.mask:officialMask(d);}
function showExchange(sending) {
 const heading=document.querySelector('#exchange-heading'),help=document.querySelector('#exchange-help');
 heading.textContent=sending?'Share this ticket':'Open a ticket';
 help.textContent=sending?'Send this code to a player with Signal Tricks. The optional answer sheet contains the full solution and removal proofs.':'Paste a player’s code to solve their contract. Your station progress is saved separately.';
 ticketCode.readOnly=sending;
 ticketCode.value=sending?writeTicket(dNow(),sNow().target,sNow().mask):'';
 ticketCode.placeholder='ST1-NORTH-WL...';
 document.querySelector('#receive-submit').hidden=sending;
 document.querySelector('#copy-code').hidden=!sending;
 document.querySelector('#proof-download').hidden=!sending;
 document.querySelector('#exchange-status').textContent='';
 exchange.showModal();ticketCode.focus();if(sending)ticketCode.select();
}
document.querySelector('#exchange-form').addEventListener('submit',e=>{
 e.preventDefault();if(ticketCode.readOnly)return;
 try {
   const ticket=readTicket(ticketCode.value);
   if(state.shared?.code!==ticket.code)state.shared={...ticket,route:[],solved:null};
   state.id=ticket.id;state.mode='play';replayView=null;
   exchange.close();note('Received ticket '+ticket.code+'.');persist();render('.card:not(:disabled)');
 } catch(err){document.querySelector('#exchange-status').textContent=err.message;ticketCode.focus();}
});
document.querySelector('#copy-code').addEventListener('click',async()=>{
 ticketCode.select();
 try {await navigator.clipboard.writeText(ticketCode.value);document.querySelector('#exchange-status').textContent='Ticket code copied.';}
 catch {document.querySelector('#exchange-status').textContent='Code selected. Copy it with your device’s copy command.';}
});
document.querySelector('#proof-download').addEventListener('click',()=>{
 const proof=makeCertificate(ticketCode.value);
 const url=URL.createObjectURL(new Blob([JSON.stringify(proof,null,2)+'\n'],{type:'application/json'}));
 const link=document.createElement('a');link.href=url;link.download=proof.ticket+'-answer.json';link.click();
 setTimeout(()=>URL.revokeObjectURL(url),1000);
});
const icon=(s)=>({
 F:'<path d="m30 3 4.6 14.7 12.6-8.4-7.8 13.5 15.6 3.4-15.1 5.2 8.6 13.2-13.3-7.9L30 53l-5.2-16.3-13.3 7.9 8.6-13.2L5 26.2l15.6-3.4-7.8-13.5 12.6 8.4Z" fill="currentColor"/><circle cx="30" cy="28" r="5" fill="var(--stock)"/>',
 T:'<g fill="none" stroke="currentColor" stroke-width="4.6" stroke-linecap="round"><path d="M6 18q8-9 16 0t16 0t16 0M6 29q8-9 16 0t16 0t16 0M6 40q8-9 16 0t16 0t16 0"/></g>',
 R:'<g fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"><path d="M28 50V12m2 32 13-27m-14 23L16 17"/></g><g fill="currentColor"><ellipse cx="28" cy="12" rx="4" ry="9"/><ellipse cx="43" cy="17" rx="4" ry="9" transform="rotate(26 43 17)"/><ellipse cx="16" cy="17" rx="4" ry="9" transform="rotate(-25 16 17)"/></g>'
})[s];
const glyph=s=>'<svg aria-hidden="true" viewBox="0 0 60 56">'+icon(s)+'</svg>';
const dNow=()=>DEALS.find(x=>x.id===state.id), sNow=()=>state.deals[state.id];
const btn=(act,label,cls='',extra='')=>'<button class="'+cls+'" data-action="'+act+'" '+extra+'>'+label+'</button>';
function persist(){try{localStorage.setItem(key,JSON.stringify(state));storageOK=true;}catch{storageOK=false;}}
function note(msg){message=msg;announce.textContent=msg;}
function ticket(d,target,mask,pattern,editing=false){
 const current=pattern.length, isCompose=state.mode==='compose';
 let rows=d.leads.map((lead,i)=>{
   const shown=!!(mask&(1<<i)),actual=pattern[i],cue=shown?target[i]:'';
   const verdict=cue==='W'?'Win':cue==='L'?'Lose':'Open';
   const label=actual?'Played '+(actual==='W'?'win':'loss'):'Awaiting card';
   return '<tr class="'+(i===current?'current':'')+'"><td class="num">'+fmt(i+1)+'</td><td><span class="table-suit '+suit(lead)+'">'+glyph(suit(lead))+'</span> '+cardName(lead)+'</td><td><span class="pill '+(cue||'open')+'">'+(shown?(cue==='W'?'↑ ':'↓ '):'· ')+verdict+'</span></td><td aria-label="'+label+'">'+(actual?'<b class="actual">'+actual+'</b>':'—')+'</td></tr>';
 }).join('');
 return '<aside class="ticket"><div class="ticket-inside"><div class="ticket-kicker"><span>STATION TICKET</span><span>ST–'+fmt(DEALS.indexOf(d)+1)+'</span></div><h2>Signal contract</h2><p>'+(editing?'Record a free route. All outcomes count.':isCompose?'Your selected clues on the public lead queue.':'Match each marked result as the leads arrive.')+'</p><table><thead><tr><th scope="col">№</th><th scope="col">Lead</th><th scope="col">Clue</th><th scope="col">You</th></tr></thead><tbody>'+rows+'</tbody></table><div class="ticket-foot"><span class="punch"></span><span>'+bits(mask)+' marked / '+d.hand.length+' tricks</span></div></div></aside>';
}
function hero(d,route,free){
 const {hand,pattern}=replay(d,route),i=route.length,complete=i===d.hand.length,lead=d.leads[i];
 let title=complete?(free?'Route recorded':pattern===targetFor(d)?'Contract met':'Signal missed'):cardName(lead);
 let hint=complete?(pattern===targetFor(d)?'All marked results match.':'Review the sequence or undo a card.'):(hand.some(c=>suit(c)===suit(lead))?'Follow '+SUITS[suit(lead)]+'. Select a card below.':'No '+SUITS[suit(lead)]+' left. Play any card.');
 return '<section class="hero"><div class="hero-art"></div><div class="hero-copy"><div class="hero-label"><i></i> '+(complete?'TRANSMISSION CLOSED':'INCOMING LEAD'+(free?'':(maskFor(d)&(1<<i))?' · '+(targetFor(d)[i]==='W'?'WIN REQUIRED':'LOSS REQUIRED'):' · OPEN RESULT'))+'</div><h2>'+title+'</h2><p>'+hint+'</p><div class="ticks" aria-label="Trick '+Math.min(i+1,d.hand.length)+' of '+d.hand.length+'">'+d.hand.map((_,j)=>'<i class="'+(j<=i?'lit':'')+'"></i>').join('')+'<span>'+fmt(Math.min(i+1,d.hand.length))+' / '+fmt(d.hand.length)+'</span></div></div></section>';
}
function playBoard(d,s,free){
 const route=routeFor(s,free), {hand,pattern}=replay(d,route),i=route.length,lead=d.leads[i],complete=i===d.hand.length;
 let legal=complete?[]:legalCards(lead,hand);
 const cards=hand.map((c,j)=>'<button class="card '+suit(c)+'" data-card="'+c+'" aria-label="Play '+cardName(c)+'" '+(legal.includes(c)?'':'disabled')+'><span class="rank">'+rank(c)+'</span>'+glyph(suit(c))+'<span class="suitname">'+SUITS[suit(c)]+'</span><span class="corner" aria-hidden="true">'+rank(c)+'</span></button>').join('');
 let log=route.map((c,i)=>'<li><span>'+fmt(i+1)+' · '+cardName(d.leads[i])+'</span><b>'+cardName(c)+'</b><span>'+(pattern[i]==='W'?'↑ Win':'↓ Lose')+'</span></li>').join('');
 let tools=btn('undo','↶ Undo','subtle',!route.length?'disabled':'')+btn('restart','Restart','subtle',!route.length?'disabled':'');
 return hero(d,route,free)+'<section class="hand"><div class="sectionhead"><h2>'+(complete?'Transmission log':'Your hand')+'</h2><div class="actions">'+tools+'</div></div>'+(complete?'<ol class="log">'+log+'</ol>'+btn('use-route','Compose this route →','primary'):('<div class="cards">'+cards+'</div><p class="hand-foot"><span class="keycap">1–'+hand.length+'</span> Select a playable card · '+legal.length+' available</p>'))+(route.length&&!complete?'<details><summary>Trick log ('+i+')</summary><ol class="log">'+log+'</ol></details>':'')+(free?btn('cancel-draft','Return to clue editor','subtle'):'')+'</section>';
}
function sequence(p){return [...p].map(c=>'<span class="sequence '+c+'">'+c+'</span>').join('');}
function composer(d,s) {
 const book=books.get(d.id),analysis=analyze(book,s.target),compatibleSet=compatible(book,s.target,s.mask),unique=compatibleSet.length===1;
 const mask=s.mask,alt=compatibleSet.find(x=>x!==s.target);
 const toggles=[...s.target].map((v,i)=>'<button class="clue '+(mask&(1<<i)?'kept':'dropped')+'" data-toggle="'+i+'" aria-label="Trick '+(i+1)+' '+(v==='W'?'win':'lose')+' clue" aria-pressed="'+!!(mask&(1<<i))+'"><small>'+fmt(i+1)+'</small><strong>'+v+'</strong><span>'+(mask&(1<<i)?'Kept':'Open')+'</span></button>').join('');
 let proofs=[];
 for(let i=0;i<s.target.length;i++)if(mask&(1<<i)){
    const alt=compatible(book,s.target,mask^(1<<i)).find(p=>p!==s.target);
    if(alt && unique)proofs.push(btn('witness','Remove '+fmt(i+1)+' → '+alt,'proof','data-pattern="'+alt+'" data-removed="'+i+'"'));
 }
 const recorded=s.records[s.target];
 return '<section class="editor"><small>CONTRACT WORKSHOP</small><h2>Clue composer</h2><p>Remove clues until your target is the only possible sequence. Tap a position to toggle it.</p><div class="clue-row">'+toggles+'</div><div class="metrics"><div><strong>'+compatibleSet.length+'</strong><span>matching sequences</span></div><div><strong>'+bits(mask)+' <em>/ '+analysis.minimum+'</em></strong><span>clues / proven minimum</span></div></div><p class="result">'+(unique?(bits(mask)===analysis.minimum?'Minimum reached. ':'Unique sequence. '):'Several sequences fit. ')+(recorded!==undefined?'Filed best: '+bits(recorded)+' clues.':'')+'</p><div class="wrap-actions">'+btn('file','File contract','primary',!unique?'disabled':'')+btn('share','Share ticket','subtle',!unique?'disabled':'')+btn('draft','Play a new target','subtle')+btn('preset','Station target','subtle')+'</div></section><section class="proofs"><div class="sectionhead"><h2>Replay desk</h2></div><p>'+(alt?'This alternative obeys every clue you kept.':proofs.length?'Each row removes one clue, revealing a playable alternative.':'The target is the only sequence even with no clues.')+'</p><div class="proof-list">'+btn('witness','Target → '+s.target,'proof','data-pattern="'+s.target+'"')+(alt?btn('witness','Alternative → '+alt,'proof','data-pattern="'+alt+'"'):proofs.join(''))+'</div></section>';
}
function replayDesk(d,s){
 const r=replayView,book=books.get(d.id),witness=book.get(r.pattern),path=witness.route.slice(0,r.index),trace=replay(d,path);
 let steps=path.map((c,i)=>'<li><span>'+fmt(i+1)+' · '+cardName(d.leads[i])+'</span><b>'+cardName(c)+'</b><span>'+ (trace.pattern[i]==='W'?'↑ Win':'↓ Lose')+'</span></li>').join('');
 const removed=Number.isInteger(r.removed)?' · clue '+fmt(r.removed+1)+' removed':'';
 return '<section class="editor"><small>REPLAY DESK</small><h2>'+(r.pattern===s.target?'Target witness':'Counterexample')+'</h2><p>Step through a legal hand for this sequence'+removed+'.</p><div class="sequence-row">'+sequence(r.pattern)+'</div><p>Played '+r.index+' of '+d.hand.length+'</p><div class="wrap-actions">'+btn('step','Next trick →','primary',r.index===d.hand.length?'disabled':'')+btn('backstep','Previous','subtle',r.index===0?'disabled':'')+btn('exit-replay','Clue editor','subtle')+'</div></section><section class="proofs"><h2>Witness log</h2><ol class="log">'+(steps||'<li>Advance to play the first card.</li>')+'</ol></section>';
}
function render(focus){
 const d=dNow(),s=sNow(),free=state.mode==='compose' && s.editing,compose=state.mode==='compose',replaying=compose && replayView;
 const route=replaying?books.get(d.id).get(replayView.pattern).route.slice(0,replayView.index):!compose||free?routeFor(s,free):[];
 const {pattern}=replay(d,route);
 let target=compose?s.target:targetFor(d), mask=free?0:compose?s.mask:maskFor(d);
 if(replaying && Number.isInteger(replayView.removed))mask &= ~(1<<replayView.removed);
 document.querySelectorAll('nav button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.action===state.mode)));
 const received=sharedPlay();
 const sharedOption=received?'<option value="received" selected>'+d.name+' · received</option>':'';
 const station='<div class="stationbar"><div><span class="station-index">'+fmt(DEALS.indexOf(d)+1)+'</span><label for="station">Station</label><select id="station">'+sharedOption+DEALS.map(item=>'<option value="'+item.id+'" '+(item.id===d.id&&!received?'selected':'')+'>'+item.name+'</option>').join('')+'</select></div><span class="station-note">'+((received?received.solved:s.solved)?'Solved · ':'')+d.hand.length+'-trick deal</span></div>';
 root.innerHTML=station+'<div class="board"><div class="bench">'+(replaying?replayDesk(d,s):compose&&!free?composer(d,s):playBoard(d,s,free))+'</div>'+ticket(d,target,mask,pattern,free)+'</div>'+(message?'<p class="feedback">'+message+'</p>':'')+(!storageOK?'<p>Browser storage unavailable. This session will last until the tab closes.</p>':'');
 if(focus)root.querySelector(focus)?.focus({preventScroll:true});
}
function setTarget(d,s,p){s.target=p;s.mask=(1<<d.hand.length)-1;s.editing=false;replayView=null;}
function act(action,button){
 const d=dNow(),s=sNow(),free=state.mode==='compose' && s.editing,route=routeFor(s,free);
 let focus;
 message='';
 switch(action){
 case 'rules':dialog.showModal();return;
 case 'share':showExchange(true);return;
 case 'receive':showExchange(false);return;
 case 'play':case 'compose':state.mode=action;replayView=null;break;
 case 'undo':if(route.length){route.pop();note('Last card returned to your hand.');focus='.card:not(:disabled)';}break;
 case 'restart':route.length=0;note('Hand restored for this station.');break;
 case 'draft':s.editing=true;s.draft=[];note('Play a complete hand to set a target.');focus='.card:not(:disabled)';break;
 case 'cancel-draft':s.editing=false;break;
 case 'preset':setTarget(d,s,d.target);break;
 case 'use-route':if(route.length===d.hand.length){state.mode='compose';setTarget(d,s,replay(d,route).pattern);}break;
 case 'file':if(recordContract(d,s))note('Verified contract filed in this browser.');break;
 case 'witness':replayView={pattern:button.dataset.pattern,index:0,removed:button.hasAttribute('data-removed')?Number(button.dataset.removed):null};focus='[data-action=step]';break;
 case 'step':replayView.index=Math.min(d.hand.length,replayView.index+1);focus=replayView.index===d.hand.length?'[data-action=backstep]':'[data-action=step]';break;
 case 'backstep':replayView.index=Math.max(0,replayView.index-1);focus='[data-action=step]';break;
 case 'exit-replay':replayView=null;focus='[data-toggle]';break;
 }
 persist();render(focus);
}
function playCard(c){
 const d=dNow(),s=sNow(),free=state.mode==='compose' && s.editing;
 if(state.mode!=='play'&&!free)return;
 const route=routeFor(s,free),{hand}=replay(d,route),i=route.length;
 if(!hand.includes(c)||!legalCards(d.leads[i],hand).includes(c))return;
 route.push(c);
 note(cardName(c)+' played. '+(outcome(d.leads[i],c)==='W'?'Won':'Lost')+' trick '+(i+1)+'.');
 if(route.length===d.hand.length) {
   const p=replay(d,route).pattern;
   if(free){setTarget(d,s,p);note('New target recorded. Remove clues to compose its contract.');}
   else if(p===targetFor(d))(sharedPlay()||s).solved=[...route];
 }
 persist();render(free && !s.editing?'[data-toggle]':route.length===d.hand.length?'[data-action=use-route]':'.card:not(:disabled)');
}
document.addEventListener('click',e=>{
 const b=e.target.closest('button');if(!b||b.disabled)return;
 if(b.matches('.close,.close-bottom')){b.closest('dialog').close();return;}
 if(b.dataset.card){playCard(b.dataset.card);return;}
 if(b.dataset.toggle!==undefined){
   const i=Number(b.dataset.toggle);sNow().mask^=1<<i;
   note('Trick '+(i+1)+' clue '+(sNow().mask&(1<<i)?'kept.':'removed.'));persist();render('[data-toggle="'+i+'"]');return;
 }
 if(b.dataset.action)act(b.dataset.action,b);
});
root.addEventListener('change',e=>{
 if(e.target.id!=='station')return;
 state.shared=null;state.id=e.target.value;message='';replayView=null;persist();render('#station');
});
document.addEventListener('keydown',e=>{
 if(dialog.open||exchange.open||e.ctrlKey||e.altKey||e.metaKey||e.repeat||e.target.tagName==='SELECT'||!/^([1-7])$/.test(e.key))return;
 const card=root.querySelectorAll('.card')[Number(e.key)-1];
 if(card&&!card.disabled){e.preventDefault();playCard(card.dataset.card);}
});
render();
