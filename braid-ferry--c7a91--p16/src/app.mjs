import {levels} from './levels.mjs';
import {RULES,moveNoun,moveSize,moves,same,apply,trace,solve,makeCert,verifyCert,parsePracticeWord,createPractice,practiceSpec} from './engine.mjs';
import {chart,notation,wordText} from './chart.mjs';
const $=s=>document.getElementById(s), two=i=>String(i).padStart(2,'0');
const key='braid-ferry/v1', icons={slide:'≋',cancel:'∅',commute:'⇄',insert:'+'};
const saved={active:levels[0].id,paths:{},best:{},practice:null};
let practice=null;
let saveIssue='';
try{
  const raw=JSON.parse(localStorage.getItem(key)||'null');
  if(raw){
    try{if(raw.practice){practice=createPractice(raw.practice);saved.practice=practiceSpec(practice);}}catch{}
    const catalog=practice?[...levels,practice]:levels;
    if(catalog.some(l=>l.id===raw.active)) saved.active=raw.active;
    for(const l of catalog){
      try{trace(l,raw.paths?.[l.id]);saved.paths[l.id]=raw.paths[l.id];}catch{}
      try{const checked=verifyCert(levels,raw.best?.[l.id]);if(checked.level.id===l.id&&
          (l.id!=='practice'||JSON.stringify(practiceSpec(checked.level))===JSON.stringify(practiceSpec(l))))saved.best[l.id]=raw.best[l.id];}catch{}
    }
  }
}catch{saveIssue='Local save is unavailable or unreadable. You can still export a completed route.';}
let level=levels.find(l=>l.id===saved.active)||practice,path=saved.paths[level.id]||[],selected=0,hinted=null;
let states=trace(level,path),word=states.at(-1);
const won=()=>same(word,level.target);
const persist=()=>{
  saved.active=level.id;saved.paths[level.id]=path;
  if(won()&&(!saved.best[level.id]||saved.best[level.id].moves.length>path.length)) saved.best[level.id]=makeCert(level,path);
  try{localStorage.setItem(key,JSON.stringify(saved));}catch{saveIssue='Local save is unavailable. Export your certificate after arrival.';}
};
function note(msg){$('notice').textContent=msg||saveIssue;}
function slotRange(m){return m.rule==='insert'?'gap '+m.at:'crossing'+(moveSize[m.rule]===1?' ':'s ')+(m.at+1)+'–'+(m.at+moveSize[m.rule]);}
function open(kicker,body){
  $('dialog-kicker').textContent=kicker;$('dialog-body').innerHTML=body;
  if(!$('dialog').open) $('dialog').showModal();
}
function pick(i){selected=i;hinted=null;note('');render();}
function move(m){
  if(won()||path.length>=level.budget)return;
  const next=apply(level,word,m);
  path=[...path,m];states=[...states,next];word=next;
  selected=Math.min(m.at,Math.max(0,word.length-1));hinted=null;persist();render();
  note(won()?'Arrived in '+path.length+' '+moveNoun(path.length)+'. Your route certificate is ready.':RULES[m.rule]+' applied at '+slotRange(m)+'.');
  focusControl();
}
function focusControl(){
  const choices=[...$('actions').querySelectorAll('button')];
  const b=(hinted&&choices.find(c=>c.getAttribute('aria-label')===RULES[hinted.rule]+' at '+slotRange(hinted)))||choices[0]||$('undo');if(b)b.focus({preventScroll:true});
}
function available(){return moves(level,word,false).filter(m=>selected>=m.at&&selected<m.at+moveSize[m.rule]);}
function showWindow(m,enabled=true){
  const start=m?m.at:selected,span=m?moveSize[m.rule]:1;
  const rect=$('drawing').querySelector('.rewrite-span');
  if(rect){
    const grid=rect.ownerSVGElement.dataset;
    rect.setAttribute('x',Number(grid.origin)+start*Number(grid.cell));
    rect.setAttribute('width',span*Number(grid.cell));
    rect.dataset.start=start;rect.dataset.size=span;
  }
  $('word').querySelectorAll('button').forEach((b,k)=>b.classList.toggle('sel',enabled&&k>=start&&k<start+span));
}
$('drawing').addEventListener('click',event=>{
  const hit=event.target.closest('[data-slot]');if(hit)pick(+hit.dataset.slot);
});
function render(){
  const i=levels.indexOf(level),done=won(),over=path.length>=level.budget,opts=available();
  const active=hinted||opts[0];
  $('title').textContent=level.name;$('blurb').textContent=level.blurb;
  $('passage').textContent=i<0?'Practice · '+level.region:'Passage '+two(i+1)+' / '+two(levels.length)+' · '+level.region;
  $('progress').innerHTML='<div class="pips">'+levels.map((l,n)=>'<i class="'+(saved.best[l.id]?'done':i===n?'active':'')+'"></i>').join('')+'</div><span>'+levels.filter(l=>saved.best[l.id]).length+' of '+levels.length+' passages cleared</span>';
  $('word').innerHTML=word.map((g,k)=>'<button type="button" data-slot="'+k+'" aria-pressed="'+(k===selected)+'" aria-label="Crossing '+(k+1)+', '+notation(g)+'">'+notation(g)+'</button>').join('')||'identity';
  $('word').querySelectorAll('button').forEach(b=>{b.disabled=done||over;b.onclick=()=>{pick(+b.dataset.slot);$('word').querySelector('[data-slot="'+selected+'"]').focus({preventScroll:true});};});
  $('drawing').innerHTML=chart(word,{selected:done||over?-1:selected,interactive:!done&&!over});
  showWindow(active,!done&&!over);
  $('target-chart').innerHTML=chart(level.target,{mini:true});
  $('target-word').innerHTML=level.target.map(g=>'<span>'+notation(g)+'</span>').join('')||'identity';
  $('used').innerHTML=path.length+' <small>/ '+level.budget+'</small>';$('par').innerHTML=level.par+' <small>'+moveNoun(level.par)+'</small>';
  $('log-count').textContent=path.length+' '+moveNoun(path.length);
  $('log').innerHTML=path.length?'<ol>'+path.map((m,j)=>'<li><span class="log-no">'+two(j+1)+'</span>'+RULES[m.rule]+' · '+slotRange(m)+'</li>').join('')+'</ol>':'<p>Your first rewrite starts the log.</p>';
  $('log-actions').replaceChildren();
  if(path.length)addButton('log-actions','Replay moves',()=>replay(level,states,path,0));
  if(done)addButton('log-actions','Export certificate',()=>download(makeCert(level,path)));
  else if(saved.best[level.id])addButton('log-actions','Best certificate',()=>download(saved.best[level.id]));
  $('selected-label').textContent=done?'Arrived':over?'Budget reached':word.length?'Crossing '+two(selected+1):'Empty word';
  $('instruction').textContent=done?'The live word matches the destination.':over?'Undo a move or restart this passage.':'Select a crossing on the diagram or word, then apply a local move.';
  $('actions').replaceChildren();
  if(done){
    addButton('actions',i>=0&&i+1<levels.length?'Sail to '+levels[i+1].name+' →':'Open route book →',()=>i>=0&&i+1<levels.length?switchTo(levels[i+1]):showRoutes(),'primary');
  }else if(!over){
    for(const m of opts){
      const w=moveSize[m.rule],before=word.slice(m.at,m.at+w),after=apply(level,word,m).slice(m.at,m.at+(m.rule==='cancel'?0:w));
      const b=addButton('actions','',()=>move(m),'act');
      b.innerHTML='<span class="symbol" aria-hidden="true">'+icons[m.rule]+'</span><span>'+RULES[m.rule]+'<small class="act-loc">'+slotRange(m)+'</small></span><span class="formula">'+wordText(before)+' → '+(after.length?wordText(after):'∅')+'</span><b aria-hidden="true">→</b>';
      b.setAttribute('aria-label',RULES[m.rule]+' at '+slotRange(m));
      b.onfocus=b.onpointerenter=()=>showWindow(m);
      b.onblur=()=>showWindow(active);
      b.onpointerleave=()=>{
        const focused=$('actions').querySelector('button:focus');
        if(focused?.onfocus)focused.onfocus();else showWindow(active);
      };
    }
    if(!opts.length)$('actions').innerHTML='<div class="quiet">No slide, swap or cancellation touches this crossing.</div>';
    if(level.insert&&word.length+2<=level.max)addButton('actions','+ Insert inverse pair',()=>insertion(),'act alt');
  }
  $('undo').disabled=path.length===0;$('hint').disabled=done||over;$('reset').disabled=path.length===0;
}
function addButton(id,label,fn,cls=''){
  const b=document.createElement('button');b.textContent=label;b.className=cls;b.onclick=fn;$(id).append(b);return b;
}
function switchTo(l){
  level=l;path=saved.paths[l.id]||[];states=trace(l,path);word=states.at(-1);selected=0;hinted=null;
  $('dialog').close();persist();render();note('');window.scrollTo(0,0);
}
function insertion(gap=selected,gen=1){
  const positions=Array.from({length:word.length+1},(_,i)=>'<option value="'+i+'" '+(i===gap?'selected':'')+'>Gap '+i+' · '+(i===0?'before the first crossing':'after crossing '+i)+'</option>');
  const pairs=[1,-1,2,-2,3,-3].map(x=>'<option value="'+x+'" '+(x===gen?'selected':'')+'>'+wordText([x,-x])+'</option>');
  open('Local rewrite','<h2>Insert inverse pair</h2><p>A crossing and its inverse leave the braid unchanged. This move uses one step and two crossing slots.</p><div class="formpair"><label>Insertion point<select id="gap">'+positions.join('')+'</select></label><label>Signed pair<select id="pair">'+pairs.join('')+'</select></label></div><button class="primary" id="apply-pair">Insert pair</button>');
  $('apply-pair').onclick=()=>{const m={rule:'insert',at:+$('gap').value,gen:+$('pair').value};$('dialog').close();move(m);};
}
function showRoutes(){
  const rows=levels.map((l,i)=>'<button class="route" data-id="'+l.id+'"><span class="idx">'+two(i+1)+'</span><span><strong>'+l.name+'</strong><small>'+l.region+' · '+l.budget+' move budget</small></span><span class="arrow">'+(saved.best[l.id]?'✓':'→')+'</span></button>').join('');
  open('Passage directory','<h2>Route book</h2>'+rows+'<div class="practice-actions">'+(practice?'<button id="resume-practice" class="route"><span><strong>Resume practice</strong><small>'+wordText(practice.start)+' → '+wordText(practice.target)+'</small></span><span class="arrow">→</span></button>':'')+'<button id="author" class="primary">Design a practice passage</button></div>');
  document.querySelectorAll('.route[data-id]').forEach(b=>b.onclick=()=>switchTo(levels.find(l=>l.id===b.dataset.id)));
  if(practice)$('resume-practice').onclick=()=>switchTo(practice);
  $('author').onclick=authorPractice;
}
function authorPractice(){
  const draft=practice||{start:[1,3,-1],target:[3],budget:3,max:5,insert:false};
  const field=w=>w.length?w.join(' '):'∅';
  open('Practice studio','<h2>Design a passage</h2><p>Choose two four-strand words and the rules between them. Enter signed lane numbers ±1, ±2, ±3 or ∅ for an empty word.</p><form id="practice-form"><div class="formpair"><label>Departure word<input id="start-word" required maxlength="60" value="'+field(draft.start)+'"></label><label>Destination word<input id="end-word" required maxlength="60" value="'+field(draft.target)+'"></label><div class="limits"><label>Move budget<input type="number" required min="1" max="7" id="budget" value="'+draft.budget+'"></label><label>Crossing cap<input type="number" required min="2" max="8" id="cap" value="'+draft.max+'"></label></div><label class="check"><input id="allow-pair" type="checkbox" '+(draft.insert?'checked':'')+'> Allow inverse-pair insertion</label></div><p id="design-error" class="error" role="alert"></p><button class="primary">Check and start practice</button></form>');
  if(practice)$('design-error').textContent='Starting a new practice replaces the previous practice save.';
  $('practice-form').oninput=()=>{$('design-error').textContent='';};
  $('practice-form').onsubmit=event=>{
    event.preventDefault();
    try{
      const next=createPractice({start:parsePracticeWord($('start-word').value),target:parsePracticeWord($('end-word').value),budget:$('budget').valueAsNumber,max:$('cap').valueAsNumber,insert:$('allow-pair').checked});
      const spec=practiceSpec(next);
      if(JSON.stringify(spec)!==JSON.stringify(saved.practice)){delete saved.paths.practice;delete saved.best.practice;}
      practice=next;saved.practice=spec;switchTo(practice);
    }catch(e){$('design-error').textContent=e.message;}
  };
}
function framePanel(label,w,at=-1,size=0){
  const description=at<0?'':size?'Crossings '+(at+1)+'–'+(at+size):'Gap '+at;
  const tokens=w.map((g,i)=>(i===at&&!size?'<i class="gap-token" aria-label="gap">│</i>':'')+
    (i>=at&&i<at+size?'<mark>'+notation(g)+'</mark>':'<span>'+notation(g)+'</span>')).join('');
  return '<section class="proof-frame"><div class="proof-label"><b>'+label+'</b><span>'+description+'</span></div><div class="replay-chart">'+chart(w,{selected:at,span:size})+'</div><div class="proof-word">'+tokens+(at===w.length&&!size?'<i class="gap-token" aria-label="gap">│</i>':'')+(w.length?'':'identity')+'</div></section>';
}
function replay(l,frames,history,index,verified=false){
  const m=history[index-1];
  const panels=m?framePanel('Before',frames[index-1],m.at,moveSize[m.rule])+framePanel('After',frames[index],m.at,m.rule==='insert'?2:m.rule==='cancel'?0:moveSize[m.rule]):framePanel('Departure',frames[0]);
  open(verified?'Verified certificate':'Voyage replay','<h2>'+l.name+'</h2><p>Step '+index+' of '+history.length+' · '+(m?RULES[m.rule]+' at '+slotRange(m):'Departure')+'</p>'+panels+'<div class="replay-nav"><button id="prev">← Previous</button><button id="next">Next →</button></div>');
  $('prev').disabled=index===0;$('next').disabled=index===history.length;
  for(const [id,step] of [['prev',-1],['next',1]])$(id).onclick=()=>{replay(l,frames,history,index+step,verified);(document.getElementById(id).disabled?$(id==='prev'?'next':'prev'):$(id)).focus();};
}
function download(cert){
  const url=URL.createObjectURL(new Blob([JSON.stringify(cert,null,2)],{type:'application/json'})),a=document.createElement('a');
  a.href=url;a.download='braid-ferry-'+(cert.level||'practice')+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);note('Certificate exported.');
}
$('routes').onclick=showRoutes;$('close').onclick=()=>$('dialog').close();
$('manual').onclick=()=>open('Field guide','<h2>Reading a braid</h2><p>Follow each colored strand from left to right. The numeral in σᵢ names the upper lane of the crossing pair. For σᵢ that lane passes over its neighbor. For σᵢ⁻¹ it passes under. The unbroken strand is on top.</p><h3>Local rewrites</h3><p><b>Braid slide.</b> Three neighboring same-sign crossings i, j, i become j, i, j when their lane numbers differ by one.</p><p><b>Distant swap.</b> Adjacent symbols with lane numbers at least two apart may trade places, with either sign.</p><p><b>Cancel pair.</b> Remove adjacent crossings with the same lane number and opposite signs.</p><p><b>Insert pair.</b> Tidal Lock permits an inverse pair at any gap, up to five crossings. Other campaign passages close this operation. In practice, the author chooses the cap and insertion rule.</p><h3>Arrival &amp; proof</h3><p>Match the exact target word within the move budget. The shortest route is measured with the passage’s own rules. Use Tab and Enter to select a word symbol, apply a move, or replay a certificate. Progress saves on this browser.</p>');
$('undo').onclick=()=>{path=path.slice(0,-1);states=trace(level,path);word=states.at(-1);selected=0;hinted=null;persist();render();note('Last move undone.');focusControl();};
$('reset').onclick=()=>{
  open('Current passage','<h2>Restart this route?</h2><p>Return to departure. Your best completed certificate stays in the route book.</p><button id="confirm-reset" class="primary">Restart passage</button>');
  $('confirm-reset').onclick=()=>{saved.paths[level.id]=[];switchTo(level);note('Back at departure.');focusControl();};
};
$('hint').onclick=()=>{
  const r=solve(level,word,level.budget-path.length);
  if(r.status==='found'&&r.path.length){
    const m=r.path[0];if(m.rule==='insert'){insertion(m.at,m.gen);return;}
    selected=m.at;hinted=m;render();note('Hint: use '+RULES[m.rule]+' at '+slotRange(m)+'.');focusControl();
  }else note(r.status==='cap'?'Search limit reached. Undo a move to try a different route.':'No path remains within this budget. Undo a move to try another approach.');
};
$('import').onclick=()=>{
  open('Independent replay','<h2>Verify a certificate</h2><p>Open a Braid Ferry JSON certificate. Every signed move, intermediate word, step limit and target will be checked against the published passage or the embedded practice bounds.</p><input class="importer" type="file" id="cert-file" accept=".json,application/json"><p id="verify-error" class="error" role="alert"></p>');
  $('cert-file').onchange=async()=>{
    const f=$('cert-file').files[0];if(!f)return;
    try{if(f.size>100000)throw Error('Certificate exceeds 100 KB.');const c=verifyCert(levels,JSON.parse(await f.text()));replay(c.level,c.states,c.path,0,true);}
    catch(e){$('verify-error').textContent='Rejected. '+e.message;}
  };
};
render();note('');
