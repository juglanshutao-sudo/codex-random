'use strict';
const E=Yard, $=id=>document.getElementById(id);
const pauseKey='cantilever.club.session.1', medalsKey='cantilever.club.stamps.1';
let state=E.first(), move=[0,8,-1], stamps={}, saveOK=true, tab='support', cursor=null, replayData=null;
let selectedJoint=null,compareBallast=false;
function readPause(){
  const text=localStorage.getItem(pauseKey);
  try{
    const data=JSON.parse(text);
    return data?{state:E.replay(data.record),move:data.move}:null;
  }catch{return null;}
}
function readStamps(){
  const text=localStorage.getItem(medalsKey);
  let raw;
  try{raw=JSON.parse(text)||{};}catch{raw={};}
  const out={};
  for(const [stamp,value] of Object.entries(raw))
    if(/^\d+:\d+$/.test(stamp)&&Number.isInteger(value)&&value>0)out[stamp]=value;
  return out;
}
try{
  const stored=readPause();
  if(stored){
    state=stored.state;
    try{E.candidate(state,stored.move);move=stored.move;}catch{}
  }
  stamps=readStamps();
}catch{saveOK=false;}
const sign=n=>(n>0?'+':'')+(Number.isInteger(n)?n:n.toFixed(1));
const fmt=n=>Number.isInteger(n)?String(n):n.toFixed(2).replace(/0$/,'');
const score=E.points;
const key=s=>s.site+':'+s.seed;
// A preview is meaningful only for the exact lift history it was planned on.
function sameRun(a,b){return JSON.stringify(E.record(a))===JSON.stringify(E.record(b));}
function writePause(prior,next,draft,{replace=false}={}){
  try{
    const latest=readPause();
    if(!replace && (latest?!sameRun(latest.state,prior):prior.moves.length!==0))return false;
    const record=E.record(!replace && latest && next===prior?latest.state:next);
    localStorage.setItem(pauseKey,JSON.stringify({record,move:draft}));
    saveOK=true;
  }catch{saveOK=false;}
  return true;
}
function award(s){
  const id=key(s), points=score(s);
  stamps[id]=Math.max(stamps[id]||0,points);
  try{
    const latest=readStamps();
    latest[id]=Math.max(latest[id]||0,points);
    localStorage.setItem(medalsKey,JSON.stringify(latest));
    stamps=latest;
  }catch{saveOK=false;}
}
const conflict='Another tab changed this run. Reload it before saving or lowering a beam.';
function ping(s){$('announce').textContent=s;}
function dialog(kicker,html){$('modalKicker').textContent=kicker;$('dialogBody').innerHTML=html;if(!$('modal').open)$('modal').showModal();}
function closeDialog(){$('modal').close();}
$('close').onclick=closeDialog;
$('modal').addEventListener('click',e=>{if(e.target===$('modal')){const r=$('modal').getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)closeDialog();}});
function guide(n=0){
 const pages=[
 ['Pick a beam','The mark measures how far any standing beam reaches past the quay edge. You have a limited number of lifts. Each beam lists its length and mass. Taking a beam replaces just that slot in the rack.'],
 ['Move its weight','Offset slides the new beam from the center of the beam below. A dark collar marks its center of mass. Flip the ballast to pull the load back toward the quay while the tip reaches right.'],
 ['Read the contacts','The dashed outline shows where the suspended beam will land. The amber triangle marks the load center at the weakest support. A negative margin there means the run will tip. Inspect every contact below the board.'],
 ['Make your first lift','On North Quay, choose Girder, set +16 cm and put the ballast on the left. Lower it. Then compare the Lattice beam against the 38 cm contract mark. Restart always restores the original rack.']
 ];
 dialog('FIELD GUIDE  /  '+(n+1)+' OF 4',`<h2>${pages[n][0]}</h2><p>${pages[n][1]}</p><p><b>Keyboard</b><br>1–3 select · ← → slide · F flips · Space lowers from the board or page. Tab and Enter operate every button.</p><div class="dialog-actions">${n?'<button id="backGuide">← Back</button>':''}<button id="nextGuide">${n===3?'Return to the quay':'Next →'}</button></div>`);
 if(n===2){
  const study=document.createElement('button');study.textContent='Study a failed joint';study.onclick=()=>{closeDialog();startReplay({v:1,site:0,seed:117,moves:[[0,6,-1],[2,10,1]]},2);};
  $('dialogBody').querySelector('.dialog-actions').append(study);
 }
 if(n)$('backGuide').onclick=()=>guide(n-1);$('nextGuide').onclick=()=>n===3?closeDialog():guide(n+1);
}
$('rules').onclick=()=>guide();
function contracts(){
 const options=E.sites.map((s,i)=>`<button class="siteButton" data-site="${i}"><span>0${i+1}</span><b>${s.name}</b><small>${s.target} cm · ${s.limit} lifts</small></button>`).join('');
 dialog('HARBOUR TRIALS','<h2>Choose a contract</h2><p>Start with a fresh stack. The seed fixes the replacement beams.</p>'+options+'<label class="seedrow">Custom seed (optional) <input id="seed" type="number" min="0" max="999999" step="1" placeholder="Default"></label><p id="choiceError" role="alert"></p><label class="seedrow">Open a saved replay <input id="file" type="file" accept=".json,application/json" style="width:100%"></label>');
 document.querySelectorAll('[data-site]').forEach(b=>b.onclick=()=>{
   const site=Number(b.dataset.site),seed=$('seed').value===''?E.sites[site].seed:Number($('seed').value);
   if(!$('seed').checkValidity()||!Number.isInteger(seed)){ $('choiceError').textContent='Enter a whole seed from 0 to 999999.';return;}
   const next=E.first(site,seed),draft=[0,8,-1];writePause(state,next,draft,{replace:true});
   selectedJoint=null;state=next;move=draft;cursor=null;replayData=null;tab='support';closeDialog();render();ping('Opened '+E.sites[site].name);
 });
 $('file').onchange=async e=>{try{
   const f=e.target.files[0];if(!f)return;if(f.size>16384)throw Error();
   const data=JSON.parse(await f.text());const s=E.replay(data);
   closeDialog();startReplay(E.record(s));
 }catch{ $('choiceError').textContent='Invalid replay. Choose a Cantilever Club JSON lift record.';}};
}
$('contracts').onclick=contracts;
$('restart').onclick=()=>{dialog('SAME CONTRACT · SAME SEED','<h2>Restart this run?</h2><p>The lift log will clear. Your best completed score stays on this device.</p><div class="dialog-actions"><button id="again">Restart contract</button><button id="cancel">Keep playing</button></div>');$('again').onclick=()=>{const next=E.first(state.site,state.seed),draft=[0,8,-1];if(!writePause(state,next,draft)){closeDialog();ping(conflict);return;}selectedJoint=null;state=next;move=draft;cursor=null;replayData=null;tab='support';closeDialog();render();ping('Contract restarted');};$('cancel').onclick=closeDialog;};
function startReplay(data,frame=0){compareBallast=false;selectedJoint=null;replayData=data;cursor=frame;tab='log';render();ping('Replay opened');}
function exportLog(data,forces=false){
 const blob=new Blob([forces?E.forceCSV(data):JSON.stringify(data,null,2)+'\n'],{type:forces?'text/csv':'application/json'});
 const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='cantilever-'+data.site+'-'+data.seed+(forces?'-forces.csv':'.json');a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function previewMove(m){
 if(cursor!==null || state.status!=='playing')return;
 selectedJoint=null;move=m;const persisted=writePause(state,state,m);render();
 if(!persisted)ping(conflict);
}
function place(){
 if(cursor!==null)return;
 if(state.status!=='playing'){startReplay(E.record(state));return;}
 const next=E.place(state,move),draft=[move[0],4,-1];
 if(!writePause(state,next,draft)){ping(conflict);return;}
 selectedJoint=null;state=next;move=draft;
 if(state.status==='won')award(state);
 render();
 const s=state.status==='playing'?'Lift settled. '+state.best+' cm standing reach.':({won:'Contract met.',tipped:'Stack tipped.',out:'Lift budget spent.'})[state.status];ping(s);
}
$('left').onclick=()=>previewMove([move[0],Math.max(-20,move[1]-2),move[2]]);
$('right').onclick=()=>previewMove([move[0],Math.min(24,move[1]+2),move[2]]);
$('port').onclick=()=>previewMove([move[0],move[1],-1]);$('starboard').onclick=()=>previewMove([move[0],move[1],1]);$('lower').onclick=place;
function changeTab(t){tab=t;render();}
$('supporttab').onclick=()=>changeTab('support');$('logtab').onclick=()=>changeTab('log');
document.addEventListener('keydown',e=>{
 if($('modal').open || e.altKey || e.metaKey || e.ctrlKey)return;
 if(e.target.getAttribute('role')==='tab'&&['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();changeTab(tab==='support'?'log':'support');$(tab+'tab').focus();return;}
 if(cursor!==null||state.status!=='playing')return;
 if(['1','2','3'].includes(e.key))previewMove([Number(e.key)-1,move[1],move[2]]);
 else if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();$(e.key==='ArrowLeft'?'left':'right').click();}
 else if(e.key.toLowerCase()==='f')previewMove([move[0],move[1],-move[2]]);
 else if(e.code==='Space'&&!e.target.closest('button,a,summary,input')){e.preventDefault();if(!e.repeat)place();}
});
function support(rows,preview){
 const c=rows.reduce((a,b)=>a.margin<=b.margin?a:b),at=c.i===0?'quay edge':'joint '+c.i;
 const marker=rows.find(r=>r.i===selectedJoint)||c;
 const summary=`${preview?'Preview':'Standing stack'} · ${!c.stable?'failure':c.margin===0?'exactly on the boundary':'tightest margin'} at ${at}`;
 return `<p class="support-summary"><strong>${summary}.</strong> ${fmt(Math.abs(c.margin))} cm ${c.stable?'inside':'outside'} the support.</p><div class="contactgrid">${rows.map(r=>`<button data-joint="${r.i}" aria-pressed="${r.i===marker.i}" aria-label="Show ${r.i?'joint '+r.i:'quay joint'} on drawing, ${fmt(r.margin)} cm margin" class="chip ${r.stable?'':'bad'}">${r.i?'J'+r.i:'QUAY'} · ${sign(r.margin)} cm</button>`).join('')}</div><details><summary>Inspect load and contact geometry</summary><table class="bearing-table"><thead><tr><th>Joint</th><th>Load kg</th><th>Center cm</th><th>Contact cm</th></tr></thead><tbody>${rows.map(r=>`<tr><td>${r.i||'Quay'}</td><td>${r.mass}</td><td>${fmt(r.center)}</td><td>${r.left<r.right?r.left+' … '+r.right:'none'}</td></tr>`).join('')}</tbody></table></details>`;
}
function logPanel(s){
 const data=cursor!==null?replayData:E.record(s);
 let current=E.first(data.site,data.seed);
 const lines=data.moves.map((m,i)=>{
  const p=E.inspect(current,m);current=E.place(current,m);
  return `<li>${E.types[p.block.type].name} · ${sign(m[1])} cm · ballast ${m[2]<0?'left':'right'} · ${p.stable?p.reach+' cm standing':'tipped at '+(p.critical.i?'joint '+p.critical.i:'quay')}</li>`;
 });
 return `<div class="logbody"><div class="archive-line">${compareBallast&&cursor!==null?'Recorded lifts · ':''}Seed <b>${data.seed}</b> · ${E.sites[data.site].name}</div>${lines.length?'<ol>'+lines.join('')+'</ol>':'<p>The first lift will appear here. Three foundation beams are already in place.</p>'}<div class="dialog-actions">${cursor===null&&lines.length?'<button id="watch">Replay lifts</button>':''}<button id="export">Save replay file</button>${lines.length?'<button id="forces">Export force table</button>':''}</div></div>`;
}
function render(){
 let s=cursor===null?state:E.replay(replayData,cursor);
 if(cursor>0&&compareBallast){
   const [slot,offset,flip]=replayData.moves[cursor-1];
   s=E.place(E.replay(replayData,cursor-1),[slot,offset,-flip]);
 }
 const d=E.sites[s.site],playing=cursor===null&&s.status==='playing';
 const p=playing?E.inspect(s,move):null, rows=p?.rows||E.contacts(s.blocks);
 const active=document.activeElement?.dataset.slot,focusJoint=document.activeElement?.dataset.joint,detailsOpen=$('inspection').querySelector('details')?.open;
 $('site').textContent=d.name;$('number').textContent='0'+(s.site+1);
 $('brief').innerHTML=`Reach <b>${d.target} cm</b> past the quay edge in <b>${d.limit} lifts</b>. Keep every joint in balance.`;
 $('live').textContent=cursor!==null?(compareBallast?'BALLAST COMPARISON':'LIFT REPLAY'):s.status==='playing'?'LIVE ELEVATION':'FINAL ELEVATION';
 $('liftlabel').textContent=cursor!==null?`FRAME ${cursor} / ${replayData.moves.length}`:`LIFT ${String(Math.min(d.limit,s.moves.length+Number(playing))).padStart(2,'0')} / ${String(d.limit).padStart(2,'0')}`;
 Harbour.render($('scene'),s,p,matchMedia('(max-width:720px)').matches,selectedJoint);
 $('reach').textContent=s.best;$('target').textContent=d.target;$('remaining').textContent=d.limit-s.moves.length;$('budget').textContent='/ '+d.limit;
 $('stock').innerHTML=s.stock.map((idx,i)=>{const t=E.types[idx];return `<button class="tile" aria-pressed="${playing&&move[0]===i}" data-slot="${i}" ${playing?'':'disabled'}>${Harbour.specimen(idx)}<span class="name">${t.name}</span><small>${t.w} cm · ${t.m} kg</small><span class="mark"></span></button>`;}).join('');
 document.querySelectorAll('[data-slot]').forEach(b=>b.onclick=()=>previewMove([Number(b.dataset.slot),move[1],move[2]]));
 if(active!==undefined)document.querySelector('[data-slot="'+active+'"]')?.focus({preventScroll:true});
 $('offset').textContent=playing?sign(move[1])+' cm':'—';$('port').setAttribute('aria-pressed',playing&&move[2]===-1);$('starboard').setAttribute('aria-pressed',playing&&move[2]===1);
 $('left').disabled=!playing||move[1]===-20;$('right').disabled=!playing||move[1]===24;$('port').disabled=$('starboard').disabled=!playing;
 $('prediction').textContent=p?(p.stable?'Stable preview':'Will tip'):(cursor!==null?(s.status==='tipped'?'Tipped replay':'Replay paused'):s.status==='tipped'?'Stack tipped':s.status==='won'?'Contract met':'Lifts spent');$('prediction').parentElement.classList.toggle('warning',p?!p.stable:s.status==='tipped');$('previewreach').textContent=p?'Stack reach '+p.reach+' cm':'';
 $('lower').innerHTML=playing?(p.stable?'Lower beam <span>↓</span>':'Lower anyway <span>↓</span>'):cursor!==null?'Return to run <span>←</span>':'Review lifts <span>→</span>';
 $('lower').onclick=cursor===null?place:exitReplay;
 $('restart').disabled=cursor!==null;
 const term=$('terminal');term.hidden=playing;term.classList.toggle('failed',s.status==='tipped');
 if(cursor!==null){
  const r=rows.reduce((a,b)=>a.margin<=b.margin?a:b);
  const reading=cursor>0?` · ${rows.every(q=>q.stable)?'Stable':'Tipped'} · ${r.i?'J'+r.i:'QUAY'} margin ${fmt(r.margin)} cm · ${score(s)} points`:'';
  term.innerHTML=`<h2>${compareBallast?'Opposite ballast':'Lift replay'}</h2><p>Frame ${cursor} of ${replayData.moves.length} · ${cursor?'After lift '+cursor:'Starting foundation'}${reading}</p><button id="prev" ${cursor===0?'disabled':''}>← Previous lift</button><button id="next" ${cursor===replayData.moves.length?'disabled':''}>Next lift →</button>${cursor>0?'<button id="compare">'+(compareBallast?'Restore recorded ballast':'Compare opposite ballast')+'</button>':''}<button id="exit">Return to run</button>`;
  $('prev').onclick=()=>{compareBallast=false;selectedJoint=null;cursor--;render();$('prev').disabled?$('next').focus():$('prev').focus();};$('next').onclick=()=>{compareBallast=false;selectedJoint=null;cursor++;render();$('next').disabled?$('prev').focus():$('next').focus();};$('exit').onclick=exitReplay;if($('compare'))$('compare').onclick=()=>{compareBallast=!compareBallast;selectedJoint=null;render();$('compare').focus({preventScroll:true});};
 }else if(!playing){
  const message={won:'Contract met.',tipped:'The stack tipped.',out:'No lifts left.'}[s.status];
  term.innerHTML=`<h2>${message}</h2><p>${s.best} cm best standing reach · ${score(s)} points. ${s.status==='won'?'Best completed score for this seed: '+stamps[key(s)]+'.':'The mark was '+d.target+' cm.'} ${s.status==='tipped'?'Load passed the support at '+(rows.find(r=>!r.stable).i?'joint '+rows.find(r=>!r.stable).i:'the quay edge')+'.':''}</p><button id="retry">Try again</button><button id="listcontracts">Choose contract</button>`;
  $('retry').onclick=()=>$('restart').click();$('listcontracts').onclick=contracts;
 }
 $('count').textContent=cursor!==null?replayData.moves.length:s.moves.length;
 $('supporttab').setAttribute('aria-selected',tab==='support');$('logtab').setAttribute('aria-selected',tab==='log');
 $('inspection').setAttribute('aria-labelledby',tab+'tab');$('inspection').innerHTML=tab==='support'?support(rows,!!p):logPanel(s);
 document.querySelectorAll('[data-joint]').forEach(b=>b.onclick=()=>{selectedJoint=Number(b.dataset.joint);render();ping('Marked '+(selectedJoint?'joint '+selectedJoint:'the quay edge')+' on the elevation');});
 if(focusJoint!==undefined)document.querySelector('[data-joint="'+focusJoint+'"]')?.focus({preventScroll:true});
 if(detailsOpen&&tab==='support')$('inspection').querySelector('details').open=true;
 if($('forces'))$('forces').onclick=()=>exportLog(cursor!==null?replayData:E.record(state),true);
 if($('watch'))$('watch').onclick=()=>startReplay(E.record(state));if($('export'))$('export').onclick=()=>exportLog(cursor!==null?replayData:E.record(state));
 $('save').textContent=saveOK?'Saved on this device':'Device storage unavailable · use a replay file';
}
function exitReplay(){compareBallast=false;selectedJoint=null;cursor=null;replayData=null;render();ping('Returned to your run');}
matchMedia('(max-width:720px)').addEventListener('change',render);render();
