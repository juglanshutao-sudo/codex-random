import {plates} from './plates.mjs';
import {letter,names,colours,symbols,audit,nextHint,dyeProof,describeFact} from './engine.mjs';
import {diagram} from './diagram.mjs';
import {restore,reconstruct,play} from './game.mjs';
const $=id=>document.getElementById(id);
const key='fox-thread.players.v1';
let raw, storage=true;
try{raw=localStorage.getItem(key)}catch{storage=false}
const state=restore(raw,plates);
let dye=1, frame=null, message='';
let hintAt=-1, explanation=null;
function forgetHint(){hintAt=-1;explanation=null;message=''}
const note=s=>{$('note').textContent=s+(storage?'':'  Saving is unavailable in this browser.')};
function save(){try{localStorage.setItem(key,JSON.stringify({version:1,...state}))}catch{storage=false}}
const plate=()=>plates[state.plate], game=()=>state.games[state.plate];
const pad=n=>String(n).padStart(2,'0');
function mark(c){return c===-1?'<i aria-label="blank">○</i>':'<i aria-label="'+names[c]+'" style="color:'+colours[c]+'">'+symbols[c]+'</i>'}
function render(){
  const p=plate(),g=game(),replaying=frame!==null,v=reconstruct(p,g,frame??g.cursor),result=audit(p.model,p.clues,v);
  const filled=v.filter(c=>c>=0).length, clashes=result.status.flatMap((x,j)=>x==='clash'?[j+1]:[]);
  $('title').textContent=p.title;
  $('eyebrow').textContent='Plate '+pad(state.plate+1)+' / '+pad(plates.length)+'  ·  '+p.theme;
  $('fig').textContent=pad(state.plate+1);
  $('plates').value=String(state.plate);
  $('diagram').innerHTML=diagram(p.model,v);
  $('arc-count').textContent=p.model.count+' arcs';$('cross-count').textContent=p.model.word.length+' crossings';
  $('palette').innerHTML=[0,1,2,-1].map(c=>'<button class="dye" data-dye="'+c+'" aria-pressed="'+(c===dye)+'" '+(replaying?'disabled':'')+'>'+mark(c)+'<span>'+(c<0?'Clear':names[c])+'</span></button>').join('');
  $('clues').innerHTML=p.clues.map(q=>'<span class="clue"><b>'+letter(q.arc)+'</b> '+(q.kind==='is'?'is fixed':'cannot be')+' '+mark(q.colour)+' '+names[q.colour]+'</span>').join('');
  $('progress').textContent=filled+' / '+v.length+' dyed';
  $('arcs').innerHTML=v.map((c,i)=>{
    const fixed=p.clues.some(q=>q.arc===i && q.kind==='is');
    return '<button data-arc="'+i+'" aria-label="Arc '+letter(i)+', '+(c===-1?'blank':names[c])+(fixed?', fixed':'')+'" '+(fixed||replaying?'disabled':'')+'>'+letter(i)+mark(c)+(fixed?'<small>fixed</small>':'')+'</button>';
  }).join('');
  $('ledger-list').innerHTML=p.model.crossings.map((cross,j)=>{
    const status=result.status[j];
    return '<div class="ledger-row '+status+'"><p>Crossing '+pad(j+1)+'</p><b>'+cross.map(letter).join(' · ')+'</b><small>'+({open:'Open',valid:'✓ Agrees',clash:'× Conflict'})[status]+'</small></div>';
  }).join('');
  const forbidden=result.forbidden.map(letter);
  const text=replaying?'Replay · move '+frame+' of '+g.actions.length:result.won?'Plate complete. Every crossing agrees.':message ||
    (forbidden.length?'Check the printed clue for '+forbidden.join(', ')+'.':clashes.length?'Conflict at crossing '+clashes.join(', ')+'.':result.complete?'Use all three dyes to finish the plate.':'Use all three dyes to complete this plate.');
  $('note').className='status '+(result.won?'win':forbidden.length||clashes.length?'warn':'');
  note(text);
  $('undo').disabled=replaying||g.cursor===0;$('redo').disabled=replaying||g.cursor===g.actions.length;
  $('replay').disabled=replaying||!g.actions.length;$('hint').disabled=replaying||result.won;
  $('reasoning').hidden=replaying || hintAt<0;
  $('why').textContent=explanation?'Hide reasoning':'Test the dyes for '+letter(hintAt);
  $('why').setAttribute('aria-expanded',String(Boolean(explanation)));
  $('proof').hidden=!explanation;
  if(explanation){
    const rejected=explanation.filter(h=>!h.possible);
    const viable=explanation.filter(h=>h.possible).map(h=>names[h.colour]);
    $('proof').innerHTML=rejected.map(h=>'<div><p><b>'+names[h.colour]+' is impossible for '+letter(hintAt)+'.</b></p><ul>'+
      h.facts.map(f=>'<li>'+describeFact(f,p.model)+'</li>').join('')+'</ul></div>').join('')+
      '<p>Compatible dye for '+letter(hintAt)+' · '+viable.join(', ')+'</p>';
  }else $('proof').replaceChildren();
  $('playback').hidden=!replaying;
  if(replaying){$('scrub').max=g.actions.length;$('scrub').value=frame;$('step').textContent=frame+' / '+g.actions.length}
}
function applyArc(id){
  if(frame!==null)return;
  forgetHint();
  if(plate().clues.some(q=>q.arc===id && q.kind==='is')){
    message='Arc '+letter(id)+' is fixed by a plate clue.';render();return;
  }
  state.games[state.plate]=play(plate(),game(),id,dye);message='';save();render();
}
$('plates').innerHTML=plates.map((p,i)=>'<option value="'+i+'">'+pad(i+1)+' · '+p.title+'</option>').join('');
$('plates').addEventListener('change',e=>{state.plate=Number(e.target.value);frame=null;forgetHint();save();render()});
$('palette').addEventListener('click',e=>{const el=e.target.closest('[data-dye]');if(el){dye=Number(el.dataset.dye);render();$('palette').querySelector('[data-dye="'+dye+'"]').focus({preventScroll:true})}});
for(const el of [$('arcs'),$('diagram')]) el.addEventListener('click',e=>{
  const hit=e.target.closest('[data-arc]');
  if(hit){const i=Number(hit.dataset.arc);applyArc(i);if(el===$('arcs'))el.querySelector('[data-arc="'+i+'"]').focus({preventScroll:true})}
});
$('hint').onclick=()=>{const v=reconstruct(plate(),game());
  const next=nextHint(plate().model,plate().clues,v);
  hintAt=next.arc;message=next.message;explanation=null;render()};
$('why').onclick=()=>{explanation=explanation?null:dyeProof(plate().model,plate().clues,reconstruct(plate(),game()),hintAt);render()};
for(const [name,delta] of [['undo',-1],['redo',1]]) $(name).onclick=()=>{game().cursor+=delta;forgetHint();save();render()};
$('replay').onclick=()=>{frame=0;forgetHint();render();$('scrub').focus()};
$('scrub').oninput=e=>{frame=Number(e.target.value);render()};
$('close-replay').onclick=()=>{frame=null;render();$('replay').focus()};
$('guide').onclick=()=>$('guide-dialog').showModal();
render();
