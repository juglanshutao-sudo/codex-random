import {levels} from './levels.mjs';
import {RULES,moveSize,moves,same,apply,trace,solve,makeCert,verifyCert} from './engine.mjs';
import {chart,notation,wordText} from './chart.mjs';
const $=s=>document.getElementById(s), two=i=>String(i).padStart(2,'0');
const key='braid-ferry/v1', icons={slide:'≋',cancel:'∅',commute:'⇄',insert:'+'};
const saved={active:levels[0].id,paths:{},best:{}};
let saveIssue='';
try{
  const raw=JSON.parse(localStorage.getItem(key)||'null');
  if(raw){
    if(levels.some(l=>l.id===raw.active)) saved.active=raw.active;
    for(const l of levels){
      try{trace(l,raw.paths?.[l.id]);saved.paths[l.id]=raw.paths[l.id];}catch{}
      try{const checked=verifyCert(levels,raw.best?.[l.id]);if(checked.level.id===l.id)saved.best[l.id]=raw.best[l.id];}catch{}
    }
  }
}catch{saveIssue='Local save is unavailable or unreadable. You can still export a completed route.';}
let level=levels.find(l=>l.id===saved.active),path=saved.paths[level.id]||[],selected=0,hinted=null;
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
  note(won()?'Arrived in '+path.length+' moves. Your route certificate is ready.':RULES[m.rule]+' applied at '+slotRange(m)+'.');
  focusControl();
}
function focusControl(){
  const b=$('actions').querySelector('button')||$('undo');if(b)b.focus({preventScroll:true});
}
function available(){return moves(level,word,false).filter(m=>selected>=m.at&&selected<m.at+moveSize[m.rule]);}
function render(){
  const i=levels.indexOf(level),done=won(),over=path.length>=level.budget,opts=available();
  const active=hinted||opts[0],start=active?active.at:selected,span=active?moveSize[active.rule]:1;
  $('title').textContent=level.name;$('blurb').textContent=level.blurb;
  $('passage').textContent='Passage '+two(i+1)+' / '+two(levels.length)+' · '+level.region;
  $('progress').innerHTML='<div class="pips">'+levels.map((l,n)=>'<i class="'+(saved.best[l.id]?'done':i===n?'active':'')+'"></i>').join('')+'</div><span>'+Object.keys(saved.best).length+' of '+levels.length+' passages cleared</span>';
  $('drawing').innerHTML=chart(word,{selected:done?-1:start,span,interactive:!done&&!over});
  $('drawing').querySelectorAll('[data-slot]').forEach(b=>b.onclick=()=>pick(+b.dataset.slot));
  $('word').innerHTML=word.map((g,k)=>'<button type="button" data-slot="'+k+'" aria-pressed="'+(k===selected)+'" aria-label="Crossing '+(k+1)+', '+notation(g)+'" class="'+(!done&&k>=start&&k<start+span?'sel':'')+'">'+notation(g)+'</button>').join('')||'identity';
  $('word').querySelectorAll('button').forEach(b=>{b.disabled=done||over;b.onclick=()=>{pick(+b.dataset.slot);$('word').querySelector('[data-slot="'+selected+'"]').focus({preventScroll:true});};});
  $('target-chart').innerHTML=chart(level.target,{mini:true});
  $('target-word').innerHTML=level.target.map(g=>'<span>'+notation(g)+'</span>').join('')||'identity';
  $('used').innerHTML=path.length+' <small>/ '+level.budget+'</small>';$('par').innerHTML=level.par+' <small>moves</small>';
  $('log-count').textContent=path.length+' '+(path.length===1?'move':'moves');
  $('log').innerHTML=path.length?'<ol>'+path.map((m,j)=>'<li><span class="log-no">'+two(j+1)+'</span>'+RULES[m.rule]+' · '+slotRange(m)+'</li>').join('')+'</ol>':'<p>Your first rewrite starts the log.</p>';
  $('log-actions').replaceChildren();
  if(path.length)addButton('log-actions','Replay moves',()=>replay(level,states,path,0));
  if(done)addButton('log-actions','Export certificate',()=>download(makeCert(level,path)));
  else if(saved.best[level.id])addButton('log-actions','Best certificate',()=>download(saved.best[level.id]));
  $('selected-label').textContent=done?'Arrived':over?'Budget reached':word.length?'Crossing '+two(selected+1):'Empty word';
  $('instruction').textContent=done?'The live word matches the destination.':over?'Undo a move or restart this passage.':'Select a crossing on the diagram or word, then apply a local move.';
  $('actions').replaceChildren();
  if(done){
    addButton('actions',i+1<levels.length?'Sail to '+levels[i+1].name+' →':'Open route book →',()=>i+1<levels.length?switchTo(levels[i+1]):showRoutes(),'primary');
  }else if(!over){
    for(const m of opts){
      const w=moveSize[m.rule],before=word.slice(m.at,m.at+w),after=apply(level,word,m).slice(m.at,m.at+(m.rule==='cancel'?0:w));
      const b=addButton('actions','',()=>move(m),'act');
      b.innerHTML='<span class="symbol" aria-hidden="true">'+icons[m.rule]+'</span><span>'+RULES[m.rule]+'</span><span class="formula">'+wordText(before)+' → '+(after.length?wordText(after):'∅')+'</span><b aria-hidden="true">→</b>';
      b.setAttribute('aria-label',RULES[m.rule]+' at '+slotRange(m));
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
  open('Passage directory','<h2>Route book</h2>'+levels.map((l,i)=>'<button class="route" data-id="'+l.id+'"><span class="idx">'+two(i+1)+'</span><span><strong>'+l.name+'</strong><small>'+l.region+' · '+l.budget+' move budget</small></span><span class="arrow">'+(saved.best[l.id]?'✓':'→')+'</span></button>').join(''));
  document.querySelectorAll('.route').forEach(b=>b.onclick=()=>switchTo(levels.find(l=>l.id===b.dataset.id)));
}
function replay(l,frames,history,index,verified=false){
  const m=history[index-1];
  open(verified?'Verified certificate':'Voyage replay','<h2>'+l.name+'</h2><p>Step '+index+' of '+history.length+' · '+(m?RULES[m.rule]+' at '+slotRange(m):'Departure')+'</p><div class="replay-chart">'+chart(frames[index])+'</div><span class="mini-word">'+wordText(frames[index])+'</span><div class="replay-nav"><button id="prev">← Previous</button><button id="next">Next →</button></div>');
  $('prev').disabled=index===0;$('next').disabled=index===history.length;
  for(const [id,step] of [['prev',-1],['next',1]])$(id).onclick=()=>{replay(l,frames,history,index+step,verified);(document.getElementById(id).disabled?$(id==='prev'?'next':'prev'):$(id)).focus();};
}
function download(cert){
  const url=URL.createObjectURL(new Blob([JSON.stringify(cert,null,2)],{type:'application/json'})),a=document.createElement('a');
  a.href=url;a.download='braid-ferry-'+cert.level+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);note('Certificate exported.');
}
$('routes').onclick=showRoutes;$('close').onclick=()=>$('dialog').close();
$('manual').onclick=()=>open('Field guide','<h2>Reading a braid</h2><p>Follow each colored strand from left to right. The numeral in σᵢ names the upper lane of the crossing pair. For σᵢ that lane passes over its neighbor. For σᵢ⁻¹ it passes under. The unbroken strand is on top.</p><h3>Local rewrites</h3><p><b>Braid slide.</b> Three neighboring same-sign crossings i, j, i become j, i, j when their lane numbers differ by one.</p><p><b>Distant swap.</b> Adjacent symbols with lane numbers at least two apart may trade places, with either sign.</p><p><b>Cancel pair.</b> Remove adjacent crossings with the same lane number and opposite signs.</p><p><b>Insert pair.</b> Tidal Lock permits an inverse pair at any gap, up to five crossings. Other passages close this operation.</p><h3>Arrival &amp; proof</h3><p>Match the exact target word within the move budget. The shortest route is measured with the passage’s own rules. Use Tab and Enter to select a word symbol, apply a move, or replay a certificate. Progress saves on this browser.</p>');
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
  open('Independent replay','<h2>Verify a certificate</h2><p>Open a Braid Ferry JSON certificate. Every signed move, intermediate word, step limit and target will be checked against the published passage.</p><input class="importer" type="file" id="cert-file" accept=".json,application/json"><p id="verify-error" class="error" role="alert"></p>');
  $('cert-file').onchange=async()=>{
    const f=$('cert-file').files[0];if(!f)return;
    try{if(f.size>100000)throw Error('Certificate exceeds 100 KB.');const c=verifyCert(levels,JSON.parse(await f.text()));replay(c.level,c.states,c.path,0,true);}
    catch(e){$('verify-error').textContent='Rejected. '+e.message;}
  };
};
render();note('');
