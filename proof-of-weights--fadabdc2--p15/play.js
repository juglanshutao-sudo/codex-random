'use strict';
const C=Council, key='proof-of-weights.campaign.v1', app=document.getElementById('app');
const labels=['Returned','Narrow charter','Strong charter'], roman=['I','II','III'];
const seedFromURL=new URL(location.href).searchParams.get('folio');
const givenSeed=seedFromURL!==null && /^\d{1,10}$/.test(seedFromURL) && Number(seedFromURL)<=4294967295 ? Number(seedFromURL) : null;
let state, saving=true, page=0, confirming=false;
try{const loaded=JSON.parse(localStorage.getItem(key));if(C.saveValid(loaded) && (givenSeed===null || loaded.seed===givenSeed))state=loaded;}catch{}
if(!state)state=C.newState(givenSeed??3179);
let inspecting=false, counterIndex=0, rehearsal=null;
function scene(){return C.scenes[state.act];}
function save(){
  try{localStorage.setItem(key,JSON.stringify(state));saving=true;}catch{saving=false;}
  document.getElementById('seed').textContent='Folio '+state.seed+' · '+(saving?'Saved on this device':'In memory only');
}
function note(s){document.getElementById('notice').textContent=s;}
function pairName(pair,names,join=' + '){return C.pairs[pair].map(k=>names[k]).join(join);}
function motionDefault(){
  const used=C.evidence(state).map(q=>q.id);
  const current=3*state.picked[0]+state.picked[1];
  if(!used.includes(current))return;
  const free=Array.from({length:9},(_,i)=>i).find(i=>!used.includes(i));
  if(free!==undefined)state.picked=[Math.floor(free/3),free%3];
}
function hero(){
  const s=scene(), names=['The ferry landing','The floodworks','Assembly at dusk'];
  return '<section class="hero"><div class="intro"><div class="eyebrow crest"><i></i> Hearing '+roman[state.act]+' of III <em></em> '+s.time+'</div><h1>'+s.title+'</h1><p>'+s.intro+'</p></div><figure><canvas id="plate" role="img" aria-label="Original engraved view of '+s.site.toLowerCase()+'"></canvas><figcaption><span>Plate '+roman[state.act]+'</span><span>'+names[state.act]+'</span></figcaption></figure></section>';
}
function nav(){
  return '<nav class="sections" aria-label="Council pages">'+[['hearing','Hearing floor'],['evidence','Evidence book'],['draft','Draft charter']].map(([id,t])=>'<button id="nav-'+id+'" data-nav="'+id+'" '+(state.tab===id?'aria-current="page"':'')+'>'+t+'</button>').join('')+'<span class="budget">'+C.remaining(state)+' motions left</span></nav>';
}
function groupLine(id,story=scene()){
  return pairName(Math.floor(id/3),C.wards,' & ')+' · '+pairName(id%3,story.works,' / ');
}
function recent(){
  const all=C.evidence(state), q=all.at(-1), size=C.candidates(all).length;
  if(!q)return '<aside class="division"><small class="eyebrow">The public record</small><h2>No votes on record</h2><p>This assembly comes with blank minutes. A comparison enters both wards’ votes as a single public tally.</p><button class="textlink" data-nav="evidence">Open the evidence book →</button></aside>';
  const [a,b]=C.pairs[q.id%3], names=scene().works, left=q.left, diff=C.candidates(all.slice(0,-1)).length-size;
  const desc=left===1?'The wards split their vote. The tally keeps their individual choices secret.':'Both wards ranked '+names[left===2?a:b]+' above '+names[left===2?b:a]+'.';
  return '<aside class="division"><div class="section-meta"><small class="eyebrow">Latest division</small><span class="index">Minute '+String(all.length).padStart(2,'0')+'</span></div><h2>'+pairName(Math.floor(q.id/3),C.wards,' & ')+'</h2><div class="tallies"><div><b>'+left+'</b><span>'+names[a]+'</span></div><i>:</i><div><b>'+(2-left)+'</b><span>'+names[b]+'</span></div></div><p>'+desc+'</p><button class="textlink" data-nav="evidence">Evidence book · '+size+' profiles →</button><span class="sr">'+diff+' profiles eliminated.</span></aside>';
}
function choiceGroup(g,title,names){
  const options=C.pairs.map((p,i)=>'<button class="segment" id="pick-'+g+'-'+i+'" data-group="'+g+'" data-value="'+i+'" aria-pressed="'+(state.picked[g]===i)+'">'+pairName(i,names,g===0?' + ':' / ')+'</button>').join('');
  return '<fieldset><legend>'+title+'</legend><div class="options">'+options+'</div></fieldset>';
}
function hearing(){
  const left=C.remaining(state), id=state.picked[0]*3+state.picked[1], asked=C.evidence(state).some(q=>q.id===id);
  return '<div class="columns"><section class="working"><small class="eyebrow">Floor motion</small><h2>Call a comparison</h2><p>Two wards vote on two works. Use their combined count to give everyone a first or second choice, including at least two first choices.</p>'+choiceGroup(0,'Choose the two wards',C.wards)+choiceGroup(1,'Choose the two works',scene().works)+'<div class="actionrow"><button id="ask" class="action" '+(!left||asked?'disabled':'')+'>Call the vote <b aria-hidden="true">→</b></button><span>'+(!left?'The floor is closed.':asked?'On record. Choose a new pair.':'Costs one motion.')+'</span></div>'+(!left?'<button class="textlink" data-nav="draft">Go to the draft charter →</button>':'')+'</section>'+recent()+'</div>';
}
function book(){
  const log=C.evidence(state), accepted=C.candidates(log), s=scene();
  const rows=log.map((q,i)=>{
    const before=C.candidates(log.slice(0,i)).length, after=C.candidates(log.slice(0,i+1)).length;
    return '<li><span class="index">'+String(i+1).padStart(2,'0')+'</span><div><b>'+groupLine(q.id)+'</b><small>'+q.left+'–'+(2-q.left)+' in the listed order · '+(i<s.opening.length?'opening record':'floor motion')+'</small></div><span>'+before+' → '+after+'</span></li>';
  }).join('');
  const marginals=C.wards.map((w,i)=>{
    const counts=C.orders.map((_,j)=>accepted.filter(p=>p[i]===j).length);
    return '<section><h3>'+w+'</h3><ul>'+counts.map((n,j)=>n?'<li>'+C.orders[j].map(k=>s.works[k]).join(' › ')+' <span>×'+n+'</span></li>':'').join('')+'</ul></section>';
  }).join('');
  page=Math.min(Math.max(page,0),Math.ceil(accepted.length/6)-1);
  const joint=accepted.slice(page*6,page*6+6).map(w=>'<tr>'+w.map(r=>'<td>'+C.orders[r].map(k=>s.works[k]).join(' › ')+'</td>').join('')+'</tr>').join('');
  return '<section class="paper"><div class="section-meta"><small class="eyebrow">The minutes</small><span class="index">'+accepted.length+' of '+C.pool.length+' profiles</span></div><h2>Evidence book</h2><p>Every surviving profile agrees with all public tallies. A profile gives one ranking for each ward.</p><ol class="log">'+(rows||'<li>No minutes recorded yet.</li>')+'</ol><section id="challenge" class="challenge" aria-label="Draft challenge">'+challengeView()+'</section><h3>Possible rankings by ward</h3><p>Read each line from first to last. The number counts surviving profiles with that ranking.</p><div class="rankgrid">'+marginals+'</div><details id="profiles"><summary>Inspect complete profiles ('+accepted.length+')</summary><div class="tablewrap"><table><thead><tr>'+C.wards.map(w=>'<th>'+w+'</th>').join('')+'</tr></thead><tbody>'+joint+'</tbody></table></div><div class="pager"><button id="prev-page" '+(!page?'disabled':'')+'>← Previous</button><span>Page '+(page+1)+' of '+Math.ceil(accepted.length/6)+'</span><button id="next-page" '+((page+1)*6>=accepted.length?'disabled':'')+'>Next →</button></div></details></section>';
}
function challengeView(){
  const works=scene().works;
  const allocation=C.wards.map((w,i)=>w+' · '+works[state.draft[i]]).join(' / ');
  const header='<small class="eyebrow">Draft challenge</small><h3 id="case-title" tabindex="-1">Can the wards overturn this draft?</h3><p class="allocation">'+allocation+'</p>';
  const edit='<button class="textlink" data-nav="draft">Edit this allocation →</button>';
  if(!inspecting)return header+'<p>Test your own allocation against the profiles still consistent with the minutes.</p><div class="actionrow"><button id="audit-open" class="action">Test this draft</button>'+edit+'</div>';
  const log=C.evidence(state);
  const {supports,counters}=C.challenge(log,state.draft);
  const total=supports.length+counters.length;
  const score='<p id="case-count"><b>'+supports.length+' of '+total+' profiles</b> give this draft a strong charter.</p>';
  if(!counters.length)return header+score+'<p id="case-proof">Every remaining profile gives all three wards a first or second choice, including at least two first choices. The minutes prove your draft.</p>'+edit;
  const world=counters[counterIndex], outcome=C.result(world,state.draft);
  const chooser=counters.length>1?'<label>Counterexample <select id="counter-index">'+counters.map((_,i)=>'<option value="'+i+'" '+(i===counterIndex?'selected':'')+'>'+(i+1)+' of '+counters.length+'</option>').join('')+'</select></label>':'<b>One counterexample remains</b>';
  const witness='<ul class="witness">'+world.map((order,i)=>'<li><b>'+C.wards[i]+'</b><span>'+C.orders[order].map(j=>works[j]).join(' › ')+'</span><small>'+works[state.draft[i]]+' ranks '+outcome.ranks[i]+' of 3</small></li>').join('')+'</ul>';
  const why='<p id="case-why"><b>'+labels[outcome.level]+'.</b> Signatures: '+outcome.signatures+' of 3. First choices: '+outcome.first+'. A strong charter needs all three signatures and two first choices.</p>';
  const receipts=log.length?'<details><summary>Check this example against the minutes</summary><ul class="receipts">'+log.map((item,i)=>{
    const predicted=C.tally(world,item.id);
    return '<li><b>'+String(i+1).padStart(2,'0')+' · '+groupLine(item.id)+'</b> Example '+predicted+'–'+(2-predicted)+' · recorded '+item.left+'–'+(2-item.left)+'</li>';
  }).join('')+'</ul></details>':'<p>The book has no minutes yet. The public feasibility rule admits this example.</p>';
  const unasked=Array.from({length:9},(_,i)=>i).filter(id=>!log.some(item=>item.id===id));
  let experiment='';
  if(supports.length && unasked.length && C.remaining(state)>0){
    const options=unasked.map(id=>'<option value="'+id+'" '+(id===rehearsal?'selected':'')+'>'+groupLine(id)+'</option>').join('');
    experiment='<div class="rehearse"><h4>Try a possible comparison</h4><p>Compare this counterexample with one surviving profile that supports your draft. Choose a question to predict their tallies. Other profiles can give a different count.</p><label>Two wards and two works <select id="rehearsal"><option value="">Choose a comparison</option>'+options+'</select></label>';
    if(rehearsal!==null){
      const supporting=supports[0], a=C.tally(world,rehearsal), b=C.tally(supporting,rehearsal);
      const ranks=supporting.map((o,i)=>C.wards[i]+': '+C.orders[o].map(v=>works[v]).join(' › ')).join('. ');
      experiment+='<p id="rehearsal-result">Counterexample <b>'+a+'–'+(2-a)+'</b> · Supporting example <b>'+b+'–'+(2-b)+'</b>. '+(a===b?'These two profiles predict the same vote.':'These two profiles predict different votes.')+'</p><details><summary>Read the supporting example</summary><p>'+ranks+'.</p></details><button class="textlink" id="prepare-motion">Prepare this comparison on the floor →</button>';
    }
    experiment+='</div>';
  } else if(!supports.length){experiment='<p>Every surviving profile defeats this allocation. Changing the allocation can change the result.</p>';}
  return header+score+chooser+witness+why+receipts+experiment+edit;
}
function draft(){
  const s=scene(), works=s.works, selectors=C.wards.map((w,i)=>'<label class="assignment"><span><small>Ward '+roman[i]+'</small><b>'+w+'</b></span><select id="ward-'+i+'" data-ward="'+i+'" aria-label="Work for '+w+'">'+works.map((v,j)=>'<option value="'+j+'" '+(state.draft[i]===j?'selected':'')+'>'+v+'</option>').join('')+'</select></label>').join('');
  const controls=confirming?'<div class="confirm"><b>Read this allocation into the permanent minutes?</b><div class="actionrow"><button class="action" id="confirm-file">File this charter</button><button class="textlink" id="revise">Keep editing</button></div></div>':'<button class="action" id="file">Review filing <b>→</b></button>';
  return '<div class="columns"><section class="working"><small class="eyebrow">Binding proposal</small><h2>Draft the charter</h2><p>Give each ward one work. Changing a selection swaps it with the ward currently holding that work.</p><div class="assignments">'+selectors+'</div>'+controls+'</section><aside class="division"><small class="eyebrow">Terms of passage</small><h2>Three signatures</h2><p>All wards sign for a first or second choice. A strong charter also gives at least two wards their first choice.</p><ul class="works">'+works.map((w,i)=>'<li><b>'+w+'</b><span>'+s.uses[i]+'</span></li>').join('')+'</ul><button class="textlink" id="audit-draft">Challenge this draft →</button></aside></div>';
}
function verdict(){
  const r=state.history.at(-1), s=scene();
  const ballots=C.wards.map((w,i)=>'<section class="ballot"><small class="eyebrow">'+w+' ballot</small><ol>'+C.orders[r.profile[i]].map(v=>'<li class="'+(r.charter[i]===v?'awarded':'')+'">'+s.works[v]+(r.charter[i]===v?' <b>assigned</b>':'')+'</li>').join('')+'</ol><div>'+['First choice · signed','Second choice · signed','Last choice · declined'][r.ranks[i]-1]+'</div></section>').join('');
  return '<section class="paper verdict"><small class="eyebrow">The ballots are open</small><h2>'+labels[r.level]+'</h2><p>'+s.outcomes[r.level]+'</p><div class="rankgrid">'+ballots+'</div><p class="proof"><b>'+r.signatures+'/3 signed · '+r.first+' first '+(r.first===1?'choice':'choices')+'.</b> '+r.strong+' of '+r.compatible+' profiles supported a strong charter for this allocation.'+(r.strong===r.compatible?' The charter was proven before filing.':'')+'</p><button class="action" id="next">'+(state.act===2?'Close the assembly':'Open the next hearing')+' <b>→</b></button></section>';
}
function archive(){
  const total=state.history.filter(h=>h.level===2).length, proven=state.history.filter(h=>h.strong===h.compatible).length;
  const ending=['The unfinished record','A divided house','A working settlement','A town in agreement'][total];
  return '<section class="archive paper"><small class="eyebrow">End of the assembly · Folio '+state.seed+'</small><h1>'+ending+'</h1><p>You filed '+total+' strong '+(total===1?'charter':'charters')+' across three hearings. '+proven+' of your filings secured a strong charter under every profile still on record.</p><div class="archive-list">'+state.history.map(h=>'<details><summary><span>'+roman[h.act]+' · '+C.scenes[h.act].title+'</span><b>'+labels[h.level]+'</b></summary><p>'+C.scenes[h.act].outcomes[h.level]+'</p><ul>'+C.wards.map((w,i)=>'<li>'+w+' received '+C.scenes[h.act].works[h.charter[i]]+' (choice '+h.ranks[i]+').</li>').join('')+'</ul><p>'+h.spent+' motions used · '+h.strong+'/'+h.compatible+' possible profiles gave a strong charter.</p></details>').join('')+'</div><div class="actionrow"><button id="new" class="action">Deal a new folio <b>→</b></button><button id="replay" class="textlink">Replay folio '+state.seed+'</button><button id="download" class="textlink">Save minutes ↓</button></div></section>';
}
function render(resetFocus){
  const active=document.activeElement?.id, opened=app.querySelector('details[open]')!==null;
  if(state.ended)app.innerHTML=archive();
  else app.innerHTML=hero()+(state.filed?verdict():nav()+({hearing,evidence:book,draft}[state.tab])());
  drawHarbour(document.getElementById('plate'),state.act);
  if(resetFocus==='profiles')document.getElementById('profiles').open=true;
  if(resetFocus==='keep'&&active)document.getElementById(active)?.focus({preventScroll:true});
  if(resetFocus==='profiles'&&opened){
    const pressed=document.getElementById(active);
    const nextFocus=pressed?.matches('.pager button:enabled')?pressed:document.querySelector('.pager button:enabled');
    nextFocus?.focus({preventScroll:true});
  }
  save();
}
function start(seed){
  const url=new URL(location.href);url.searchParams.set('folio',seed);
  try{history.replaceState(null,'',url);}catch{}
  state=C.newState(seed);motionDefault();page=0;confirming=false;render();window.scrollTo(0,0);note('A new folio is open.');
}
app.addEventListener('click',e=>{
  const b=e.target.closest('button');if(!b||b.disabled)return;
  if(b.dataset.nav){
    state.tab=b.dataset.nav;page=0;confirming=false;inspecting=false;render();
    const navBtn=document.getElementById('nav-'+state.tab);navBtn.focus({preventScroll:true});navBtn.scrollIntoView({block:'nearest'});return;
  }
  if(b.dataset.group!==undefined){state.picked[Number(b.dataset.group)]=Number(b.dataset.value);render('keep');return;}
  switch(b.id){
    case 'ask':{const q=3*state.picked[0]+state.picked[1];if(C.ask(state,q)){
      const before=C.candidates(C.evidence(state).slice(0,-1)).length;
      const after=C.candidates(C.evidence(state)).length;
      const item=C.evidence(state).at(-1);
      render();note(groupLine(q)+', '+item.left+' to '+(2-item.left)+'. '+(before-after)+' profiles eliminated.');
      document.querySelector('.division').setAttribute('tabindex','-1');document.querySelector('.division').focus({preventScroll:true});
      if(matchMedia('(max-width:780px)').matches)document.querySelector('.division').scrollIntoView({block:'start'});
    }break;}
    case 'audit-draft':
    case 'audit-open':
      inspecting=true;counterIndex=0;rehearsal=null;state.tab='evidence';confirming=false;
      render();
      document.getElementById('case-title').focus({preventScroll:true});
      document.getElementById('challenge').scrollIntoView({block:'start'});
      break;
    case 'prepare-motion':
      if(rehearsal!==null && C.remaining(state)>0 && !C.evidence(state).some(v=>v.id===rehearsal)){
        state.picked=[Math.floor(rehearsal/3),rehearsal%3];state.tab='hearing';inspecting=false;render();
        document.getElementById('ask').focus();note('Comparison prepared. Calling it costs one motion.');
      }
      break;
    case 'next-page':page++;render('profiles');break;
    case 'prev-page':page--;render('profiles');break;
    case 'file':confirming=true;render();document.getElementById('confirm-file').focus();break;
    case 'revise':confirming=false;render();document.getElementById('file').focus();break;
    case 'confirm-file':if(C.file(state)){confirming=false;render();document.querySelector('.verdict').scrollIntoView({block:'start'});document.getElementById('next').focus({preventScroll:true});}break;
    case 'next':if(C.next(state)){if(!state.ended)motionDefault();page=0;render();window.scrollTo(0,0);note(state.ended?'Assembly complete.':'Next hearing opened.');}break;
    case 'replay':start(state.seed);break;
    case 'new':{const buf=new Uint32Array(1);crypto.getRandomValues(buf);start(buf[0]===state.seed?(buf[0]+1)>>>0:buf[0]);break;}
    case 'download':{const url=URL.createObjectURL(new Blob([JSON.stringify({game:'Proof of Weights',folio:state.seed,wards:C.wards,hearings:state.history.map(h=>({...h,works:C.scenes[h.act].works,minutes:h.minutes.map(q=>({comparison:groupLine(q.id,C.scenes[h.act]),votes:[q.left,2-q.left]}))}))},null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='council-folio-'+state.seed+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);break;}
  }
});
app.addEventListener('change',e=>{
  if(e.target.id==='counter-index'||e.target.id==='rehearsal'){
    const id=e.target.id;
    if(id==='counter-index') counterIndex=Number(e.target.value);
    else rehearsal=e.target.value===''?null:Number(e.target.value);
    document.getElementById('challenge').innerHTML=challengeView();
    document.getElementById(id)?.focus({preventScroll:true});
    note('Draft challenge updated.');
    return;
  }
  if(e.target.dataset.ward!==undefined){C.assign(state,Number(e.target.dataset.ward),Number(e.target.value));confirming=false;render('keep');note('Draft updated.');}
});
const rules=document.getElementById('rules');
document.getElementById('show-rules').onclick=()=>rules.showModal();
document.getElementById('close-rules').onclick=()=>rules.close();
if(!state.filed&&!state.asked.length&&state.picked.every(x=>x===0))motionDefault();
render();
