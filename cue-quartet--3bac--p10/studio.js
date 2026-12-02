'use strict';
const {moves,colors,dancers,study,validate,resolve,describe}=Quartet;
const {xml}=Stage,$=id=>document.getElementById(id);
const storeKey='cue-quartet.score.v1';
let score=study(),notice='',draftChanged=false;
try {
  const stored=localStorage.getItem(storeKey);
  if(stored){
    const saved=JSON.parse(stored);
    if(saved?.draftVersion===1){
      score=validate(saved.score);
      draftChanged=saved.dirty!==false;
    }else{
      // Earlier releases stored just the score, with no record of a file export.
      score=validate(saved);
      draftChanged=true;
    }
  }
}catch {notice='Local draft unavailable. Open a saved JSON score to recover it.'}
let plan=resolve(score),selected=score.cues[0]?.id,beat=3,view='front',playing=false,epoch=0,frame=0,placing=false;
const option=(value,label,current)=>'<option value="'+xml(value)+'"'+(value===current?' selected':'')+'>'+xml(label)+'</option>';
const selectedCue=()=>plan.byId.get(selected);
const dot=(i)=>'<span class="dot" style="background:'+colors[i]+'">'+dancers[i]+'</span>';
function say(message){$('status').textContent=message}
function saveDraft(dirty=true){
  draftChanged=dirty;
  try{localStorage.setItem(storeKey,JSON.stringify({draftVersion:1,score,dirty}));$('saveState').textContent='Draft saved in this browser'}
  catch{$('saveState').textContent='Use Save score to keep a copy'}
}
function stop(){
  playing=false;cancelAnimationFrame(frame);$('play').textContent='Play';$('play').classList.remove('running');
}
function stage(){
  $('actors').innerHTML=Stage.figures(score,plan,beat,view==='top');
  let marker='';
  const c=selectedCue();
  if(view==='top' && c){
    const [x,y]=Stage.project(c.x,c.y,true);
    marker='<circle cx="'+x+'" cy="'+y+'" r="20" fill="none" stroke="white" stroke-width="2" stroke-dasharray="5 4"><title>Destination of '+xml(c.id)+'</title></circle>';
  }
  const signals=score.cues.filter(c=>c.source!==null && plan.starts.has(c.id) && beat>=plan.starts.get(c.id) && beat<plan.starts.get(c.id)+1);
  $('signal').textContent=signals.map(c=>c.dancer+' follows '+plan.byId.get(c.source).dancer+(c.count?' (+'+c.count+')':'')).join(' · ');
  if(view==='top'&&c){
    const i=dancers.indexOf(c.dancer);
    const origin=plan.starts.has(c.id)?Quartet.sample(score,plan,i,plan.starts.get(c.id)):{x:score.home[i][0],y:score.home[i][1]};
    const [a,b]=Stage.project(origin.x,origin.y,true),[x,y]=Stage.project(c.x,c.y,true);
    marker='<path d="M'+a+' '+b+'L'+x+' '+y+'" stroke="white" stroke-dasharray="4 5" opacity=".7"/>'+marker;
  }
  $('target').innerHTML=marker;
  $('time').value=Math.min(16.875,beat);
  $('count').textContent=String(Math.floor(beat)).padStart(2,'0')+' / 16';
  for(const b of document.querySelectorAll('.beats button')) b.classList.toggle('now',Number(b.dataset.beat)===Math.floor(beat));
}
function setView(which){
  view=which;$('front').setAttribute('aria-pressed',view==='front');$('top').setAttribute('aria-pressed',view==='top');
  $('bg').innerHTML=Stage.backdrop(view==='top');$('viewcaption').textContent=view==='top'?(placing?'Click the destination':'Floor plan · dashed ring is destination'):'Audience view';
  $('stage').parentNode.classList.toggle('placing',placing);stage();
}
function inspect(){
  const c=selectedCue();
  $('cueid').textContent=c?c.id:'';
  if(!c){$('fields').innerHTML='<p class="empty">Add a cue to begin a movement phrase.</p>';return}
  const i=dancers.indexOf(c.dancer),start=plan.starts.get(c.id);
  const from=score.cues.filter(p=>p.id!==c.id).map(p=>option(p.id,p.id.toUpperCase()+' · '+p.dancer+' / '+moves[p.move].accent,c.source)).join('');
  const currentMissing=c.source!==null && (!plan.byId.has(c.source)||c.source===c.id)?option(c.source,'Unresolved · '+c.source,c.source):'';
  const field=(name,id,control)=>'<label class="field" for="'+id+'">'+name+control+'</label>';
  const select=(id,values)=>'<select id="'+id+'">'+values+'</select>';
  const num=(id,n,min,max)=>'<input id="'+id+'" type="number" min="'+min+'" max="'+max+'" step="1" value="'+n+'">';
  $('fields').innerHTML='<div class="selected">'+dot(i)+'<strong>Dancer '+c.dancer+'</strong></div>'+
    '<div class="fieldrow">'+field('Performer','performer',select('performer',dancers.map(d=>option(d,d,c.dancer)).join('')))+field('Movement','move',select('move',Object.entries(moves).map(([k,v])=>option(k,v.name,c.move)).join('')))+'</div>'+
    field('Start from','source',select('source',option('','Score clock',c.source??'')+from+currentMissing))+
    field(c.source===null?'Entry count':'Wait after signal (counts)','entry',num('entry',c.count,c.source===null?1:0,c.source===null?16:4))+
    '<p class="outcome">'+(start===undefined?'Unresolved entry':('Enters on <b>'+start+'</b> · '+xml(moves[c.move].accent)+' on <b>'+(start+moves[c.move].beat)+'</b>'))+'</p>'+
    '<div class="fieldrow">'+field('Destination X','x',num('x',c.x,0,100))+field('Depth Y','y',num('y',c.y,0,100))+'</div>'+
    '<div class="tools"><button id="place">'+(placing?'Cancel placement':'Place on floor')+'</button><button class="remove" id="delete">Delete cue</button></div>';
}
function lanes(){
  const head='<div class="ruler"><span class="label">Performer</span><div class="beats">'+Array.from({length:16},(_,i)=>'<button data-beat="'+(i+1)+'" aria-label="Go to count '+(i+1)+'">'+String(i+1).padStart(2,'0')+'</button>').join('')+'</div></div>';
  $('grid').innerHTML=head+plan.lanes.map((lane,i)=>'<div class="lane"><div class="label">'+dot(i)+'<span class="role">Dancer</span></div><div class="track">'+lane.filter(c=>plan.starts.get(c.id)<=16).map(c=>{
    const st=plan.starts.get(c.id),bg=colors[i],label=c.id+' · '+moves[c.move].name+' · count '+st;
    return '<button class="clip '+(selected===c.id?'current':'')+'" style="grid-column:'+st+' / span '+Math.min(4,17-st)+';background:'+bg+';--swatch:'+bg+'" data-id="'+xml(c.id)+'" title="'+xml(label)+'" aria-label="'+xml(label)+'"><span class="cuecode">'+xml(c.id)+'</span>'+moves[c.move].name+'</button>';
  }).join('')+'</div></div>').join('');
  $('problems').innerHTML=plan.errors.size?'<div class="bad"><strong>Repair before playback</strong> '+[...plan.errors].map(([id,msg])=>'<button data-id="'+xml(id)+'">'+xml(id.toUpperCase()+' · '+msg.join(' / '))+'</button>').join('')+'</div>':'<div class="fine">'+score.cues.length+' phrases · '+score.cues.filter(c=>c.source!==null).length+' movement-triggered · '+(score.cues.length?'Ready to rehearse':'Add a first cue')+'</div>';
}
function render(){
  plan=resolve(score);
  const close=Quartet.proximity(score,plan);
  $('spacing').innerHTML=close.length?'<div class="spacing"><strong>Close passes</strong> '+close.map(p=>'<button data-pass="'+p.beat+'">'+p.pair.split('').join(' + ')+' · count '+p.beat.toFixed(2)+'</button>').join('')+'<small>Within 7 floor units. Select to inspect.</small></div>':'';$('title').value=score.title;$('bpm').value=score.bpm;
  $('play').disabled=$('loop').disabled=!!plan.errors.size||!score.cues.length;
  $('newcue').disabled=score.cues.length>=64;
  inspect();lanes();setView(view);
}
function changed(focus,dirty=true){
  stop();saveDraft(dirty);render();if(focus)$(focus)?.focus({preventScroll:true});
}
function choose(id,jump=true){
  stop();placing=false;selected=id;const t=plan.starts.get(id);
  if(jump && t!==undefined) beat=Math.min(16,t);
  render();
  if(innerWidth<900){$('fields').scrollIntoView({block:'nearest'});$('performer')?.focus({preventScroll:true})}
}
function download(content,type,name) {
  const a=document.createElement('a'),url=URL.createObjectURL(new Blob([content],{type}));
  a.href=url;a.download=name;document.body.append(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),30000);$('exports').open=false;say('Exported '+name);
}
function filename(ext){return (score.title.trim().replace(/[^\p{Letter}\p{Number} _-]+/gu,'').slice(0,50)||'Quartet')+ext}
function printSheet(){
  const grid=dancers.map((d,i)=>'<tr><th>Dancer '+d+'</th>'+Array.from({length:16},(_,b)=>{
    const names=plan.lanes[i].filter(c=>{const st=plan.starts.get(c.id);return st<=b+1&&st+4>b+1}).map(c=>xml(c.id));
    return '<td>'+names.join(' + ')+'</td>';
  }).join('')+'</tr>').join('');
  const rows=score.cues.map(c=>'<tr>'+[c.id,c.dancer,moves[c.move].name,describe(c,plan),plan.starts.get(c.id)??'—',c.x+', '+c.y,plan.errors.get(c.id)?.join(' / ')??''].map(v=>'<td>'+xml(v)+'</td>').join('')+'</tr>').join('');
  return '<!doctype html><html lang="en"><meta charset="utf-8"><title>'+xml(score.title)+'</title><style>body{font:16px system-ui;margin:4vw;color:#342735}h1,h2{font-family:Georgia}table{border-collapse:collapse;font-size:12px;margin:1em 0;max-width:100%}td,th{border:1px solid #b9adb6;padding:.45em;text-align:left}td{overflow-wrap:anywhere}@page{size:A4 landscape;margin:14mm}@media print{body{margin:0}thead{display:table-header-group}tr{break-inside:avoid}}</style><h1>'+xml(score.title)+'</h1><p>Cue Quartet · 16 counts at '+score.bpm+' BPM · four counts per phrase</p><h2>Movement score</h2><table><tr><th>Count</th>'+Array.from({length:16},(_,i)=>'<th>'+(i+1)+'</th>').join('')+'</tr>'+grid+'</table><h2>Cast cue list</h2><table><thead><tr><th>Cue</th><th>Dancer</th><th>Move</th><th>Trigger</th><th>Entry count</th><th>Destination X,Y</th><th>Repair</th></tr></thead><tbody>'+rows+'</tbody></table><p>Starting places (X from audience left, Y from back; both 0–100): '+score.home.map((p,i)=>dancers[i]+' '+p.join(',')).join(' · ')+'</p></html>';
}
$('play').onclick=()=>{
  if(playing){stop();return}
  if(beat>=16.875)beat=1;
  playing=true;epoch=performance.now()-(beat-1)*60000/score.bpm;$('play').textContent='Pause';$('play').classList.add('running');
  function tick(now){if(!playing)return;beat=1+((now-epoch)*score.bpm/60000)%16;stage();frame=requestAnimationFrame(tick)}
  frame=requestAnimationFrame(tick);
};
$('rewind').onclick=()=>{stop();beat=1;stage()};
$('time').oninput=e=>{stop();beat=+e.target.value;stage()};
$('front').onclick=()=>{placing=false;setView('front');inspect()};$('top').onclick=()=>setView('top');
$('grid').onclick=e=>{const b=e.target.closest('button');if(b?.dataset.id)choose(b.dataset.id);else if(b?.dataset.beat){stop();beat=+b.dataset.beat;stage()}};
$('problems').onclick=e=>{if(e.target.dataset.id)choose(e.target.dataset.id)};
$('spacing').onclick=e=>{if(e.target.dataset.pass){stop();beat=Math.min(16.999,+e.target.dataset.pass);placing=false;setView('top');inspect();$('stage').scrollIntoView({block:'nearest'})}};
$('fields').onchange=e=>{
  const c=selectedCue(),el=e.target;
  if(!c)return;
  if(!el.reportValidity()||el.value===''&&el.type==='number'){say('Enter a whole number within the displayed range.');inspect();return}
  if(el.id==='source'){c.source=el.value||null;c.count=c.source===null?Math.min(16,plan.starts.get(c.id)??1):0}
  if(el.id==='move')c.move=el.value;
  if(el.id==='performer')c.dancer=el.value;
  if(el.id==='entry')c.count=+el.value;
  if(el.id==='x'||el.id==='y')c[el.id]=+el.value;
  changed(el.id);
};
$('fields').onclick=e=>{
  const c=selectedCue();if(!c)return;
  if(e.target.id==='place'){stop();placing=!placing;setView('top');inspect();if(placing)$('stage').scrollIntoView({block:'nearest'})}
  if(e.target.id==='delete'){
    score.cues=score.cues.filter(k=>k.id!==c.id);
    selected=score.cues[0]?.id;placing=false;changed();say('Removed '+c.id+'. Followers keep their missing source for repair.');
  }
};
$('stage').onclick=e=>{
  if(!placing||!selectedCue())return;
  const s=$('stage'),p=new DOMPoint(e.clientX,e.clientY).matrixTransform(s.getScreenCTM().inverse());
  const x=Math.round((p.x-80)/6.4),y=Math.round((p.y-31)/1.97);
  if(x<0||x>100||y<0||y>100){say('Choose a destination inside the outlined floor.');return}
  const c=selectedCue();c.x=x;c.y=y;placing=false;changed();say('Placed '+c.id+' at '+x+', '+y);
};
$('newcue').onclick=()=>{
  const d=selectedCue()?.dancer??'A',i=dancers.indexOf(d);
  let id=1;while(plan.byId.has('q'+id)||score.cues.some(c=>c.source==='q'+id))id++;
  const open=Array.from({length:13},(_,j)=>j+1).find(b=>plan.lanes[i].every(c=>Math.abs(b-plan.starts.get(c.id))>=4));
  selected='q'+id;score.cues.push({id:selected,move:'step',dancer:d,source:null,count:open??1,x:score.home[i][0],y:score.home[i][1]});placing=false;changed();choose(selected);
};
$('title').onchange=e=>{const title=e.target.value.trim();if(!title){e.target.value=score.title;return}score.title=title;changed('title')};
$('bpm').onchange=e=>{if(!e.target.value||!e.target.reportValidity()){e.target.value=score.bpm;return}score.bpm=+e.target.value;changed('bpm')};
function load(s){score=validate(s);stop();selected=score.cues[0]?.id;placing=false;view='front';beat=1;changed(null,false)}
$('study').onchange=e=>{const k=e.target.value;e.target.value='';if(k&&(!draftChanged||confirm('Replace the current draft with this study?'))) {load(study(k));say('Loaded '+score.title)}};
$('open').onclick=()=>$('file').click();$('file').onchange=async e=>{
  try{const file=e.target.files[0];if(!file)return;if(file.size>131072)throw Error('Score file exceeds 128 KiB.');
    const next=validate(JSON.parse(await file.text()));if(!draftChanged||confirm('Open this score in place of the current draft?')){load(next);say('Opened '+score.title)}}
  catch(err){say('Open failed. '+err.message)}finally{e.target.value=''}
};
$('save').onclick=()=>{download(JSON.stringify(score,null,2)+'\n','application/json',filename('.quartet.json'));saveDraft(false)};
$('sheet').onclick=()=>download(printSheet(),'text/html',filename('-sheet.html'));
$('loop').onclick=()=>{if(!plan.errors.size&&score.cues.length)download(Stage.loop(score,plan),'image/svg+xml',filename('-loop.svg'))};
document.addEventListener('click',e=>{if(!$('exports').contains(e.target))$('exports').open=false});
render();say(notice);
