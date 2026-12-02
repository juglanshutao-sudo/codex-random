'use strict';
const $=id=>document.getElementById(id), storeKey='inkdie.press.v1', pad=n=>String(n).padStart(2,'0');
const coord=(x,y)=>String.fromCharCode(65+x)+(y+1), names={N:'north',E:'east',S:'south',W:'west'};
const record=value=>value!==null&&typeof value==='object'&&!Array.isArray(value);
let book={plate:0,runs:{},best:{}}, message='', storageOK=true, playback=null;
try{
  const raw=localStorage.getItem(storeKey);
  if(raw){
    const input=JSON.parse(raw);
    if(!record(input)||!Number.isInteger(input.plate)||!Plates[input.plate]||!record(input.runs)||!record(input.best))throw Error();
    for(const l of Plates){
      if(input.runs[l.id]!==undefined)Ink.walk(l,input.runs[l.id]);
      if(input.best[l.id]!==undefined&&Ink.walk(l,input.best[l.id]).printed!==l.goals.length)throw Error();
    }
    book=input;
  }
}catch{message='The saved press could not be read. A fresh plate is ready.';}
const level=()=>Plates[book.plate], live=()=>book.runs[level().id]||'';
function save(){try{localStorage.setItem(storeKey,JSON.stringify(book));storageOK=true;}catch{storageOK=false;}}
function describe(l,s,path){
  const g=l.goals[s.printed];if(!g)return 'Plate complete in '+path.length+' rolls.';
  if(path.length===l.limit)return 'Roll limit reached. Undo a roll or reset the plate.';
  if(!path.length&&book.plate===0)return 'Start by rolling east onto the vermilion ink pad.';
  return 'Next: print face '+g.face+' in '+Ink.colors[g.color].toLowerCase()+' at '+coord(g.x,g.y)+'.';
}
function render(){
  const l=level(),route=playback?playback.path.slice(0,playback.cursor):live(), s=Ink.walk(l,route);
  $('edition').textContent='Plate '+pad(book.plate+1)+' / '+pad(Plates.length)+'   ·   '+l.edition;
  $('title').innerHTML=l.name+'<i>.</i>';$('coords').textContent=(playback?'REPLAY':'BLOCK')+' / '+coord(s.x,s.y);
  const target=l.goals[s.printed];
  $('goal-strip').textContent=target?'Mark '+pad(s.printed+1)+' · '+coord(target.x,target.y)+' · Face '+target.face+' in '+Ink.colors[target.color]:(s.printed===1?'Impression printed':'All '+s.printed+' impressions printed');
  $('board').setAttribute('viewBox',matchMedia('(max-width:760px)').matches?'67 7 490 390':'0 0 620 400');
  $('board').innerHTML=PrintBed.draw(l,s);$('count').textContent=s.printed+' / '+l.goals.length;
  $('rolls').innerHTML=pad(route.length)+' <small>/ '+l.limit+'</small>';
  $('down').textContent='Down / '+s.pose[1];
  $('order').innerHTML=l.goals.map((g,i)=>'<div class="job '+(i<s.printed?'done':i>s.printed?'pending':'')+'" style="--ink:'+PrintBed.ink[g.color]+'"><div class="seal">'+(i<s.printed?'✓':pad(i+1))+'</div><div><h2>'+Ink.colors[g.color]+'</h2><p>Face '+g.face+' · '+coord(g.x,g.y)+' · '+(i<s.printed?'Printed':i===s.printed?'Up next':'Queued')+'</p></div></div>').join('');
  const places=[[2,2,'Top'],[4,2,'Down'],[2,1,'North'],[2,3,'South'],[3,2,'East'],[1,2,'West']];
  $('net').innerHTML='<div class="netwrap">'+s.pose.map((f,i)=>{
    const [c,r,label]=places[i],ink=s.ink[f-1];return '<div title="'+label+', face '+f+', '+(Ink.colors[ink]||'uninked')+'" aria-label="'+label+', face '+f+', '+(Ink.colors[ink]||'uninked')+'" class="face '+(i===1?'bottom ':'')+(ink!=='.'?'inked':'')+'" style="grid-area:'+r+'/'+c+';--face:'+PrintBed.ink[ink]+'"><b>'+f+'</b><small>'+label+'</small></div>';
  }).join('')+'</div>';
  const finished=s.printed===l.goals.length,limit=route.length===l.limit;
  $('check').disabled=!!playback||finished;
  $('undo').disabled=!!playback||!route.length;$('reset').disabled=!!playback||!route.length;
  document.querySelectorAll('[data-d]').forEach(b=>b.disabled=!!playback||finished||limit);
  $('save').textContent=storageOK?'Saved on this device':'Storage unavailable';
  if(playback){
    $('notice').innerHTML='<div class="replayline"><button id="prev">← Back</button><span class="replay-status">'+playback.label+' · '+playback.cursor+'/'+playback.path.length+'</span><button id="next">Next →</button><button id="exit">Exit</button></div>';
    $('prev').disabled=!playback.cursor;$('next').disabled=playback.cursor===playback.path.length;
    $('prev').onclick=()=>{playback.cursor--;render();};$('next').onclick=()=>{playback.cursor++;render();};$('exit').onclick=()=>{playback=null;message='Your working route is open.';render();};
  }else{
    $('notice').textContent=message||describe(l,s,route);
    if(finished){const next=document.createElement('button');next.id='continue';next.textContent=book.plate<Plates.length-1?'Next plate →':'Plate library →';next.onclick=()=>book.plate<Plates.length-1?select(book.plate+1):library();$('notice').append(next);}
  }
}
function select(i){book.plate=i;playback=null;message='';save();closeModal();render();}
function roll(d){
  if(playback)return;const l=level(),r=live(),s=Ink.walk(l,r);
  if(r.length===l.limit||s.printed===l.goals.length)return;
  const n=Ink.step(l,s,d);
  if(!n){message='No tile to the '+names[d]+'. Choose another direction.';render();return;}
  const route=r+d;book.runs[l.id]=route;message='';
  const tile=l.map[n.y][n.x], g=l.goals[s.printed];
  if(n.printed===l.goals.length){
    if(!book.best[l.id]||route.length<book.best[l.id].length)book.best[l.id]=route;
  }else{
    if(n.printed>s.printed)message='Impression '+n.printed+' printed. '+describe(l,n,route);
    else if(Ink.colors[tile])message='Face '+n.pose[1]+' picked up '+Ink.colors[tile].toLowerCase()+'. '+describe(l,n,route);
    else if(g.x===n.x&&g.y===n.y){
      const face=n.pose[1],actual=Ink.colors[n.ink[face-1]],required=Ink.colors[g.color].toLowerCase();
      message=face===g.face?'Face '+face+' is '+(actual?actual.toLowerCase():'dry')+'. Ink it in '+required+' and return to '+coord(g.x,g.y)+'.':
        'Face '+face+' landed '+(actual?'in '+actual.toLowerCase():'dry')+'. This mark needs face '+g.face+' in '+required+' underneath.';
    }
    if(route.length===l.limit)message='Roll limit reached. Undo a roll or reset the plate.';
  }
  save();render();
}
function undo(){if(playback||!live())return;book.runs[level().id]=live().slice(0,-1);message='Roll undone. '+describe(level(),Ink.walk(level(),live()),live());save();render();}
function closeModal(){if($('modal').open)$('modal').close();}
function dialog(label,html){$('dialog-label').textContent=label;$('content').innerHTML=html;if(!$('modal').open)$('modal').showModal();}
function library(){
  dialog('Plate library','<h2>Choose a plate.</h2>'+Plates.map((l,i)=>'<button class="pick" data-level="'+i+'"><span class="plateNo">'+pad(i+1)+'</span><strong>'+l.name+'</strong><small>'+(book.best[l.id]?'Best '+book.best[l.id].length+' rolls':book.runs[l.id]?'In progress':l.edition)+'</small></button>').join(''));
  document.querySelectorAll('[data-level]').forEach(b=>b.onclick=()=>select(+b.dataset.level));
}
$('library').onclick=library;$('close').onclick=closeModal;
$('help').onclick=()=>dialog('How to play','<h2>Roll to print.</h2><ol><li>Roll one square using the arrows, WASD, direction buttons, or a neighboring tile. North is up.</li><li>A striped ink pad colors whichever numbered face lands on it. A different pad replaces that face’s old ink. Blank tiles leave it alone.</li><li>Land on mark 01 with its required face and ink underneath. Print later marks in order before the roll limit.</li><li>Undo retraces a roll, including its ink. Check my route tests whether your current position can finish in time. Reveal one next roll if you want a hint. The route viewer can demonstrate a full shortest solution.</li></ol>');
$('undo').onclick=undo;$('reset').onclick=()=>{dialog('Working route','<h2>Reset this plate?</h2><p>This clears the current route and ink. Your best completed print is kept.</p><button class="primary" id="confirm">Reset plate</button><button class="secondary" id="cancel">Keep playing</button>');$('confirm').onclick=()=>{book.runs[level().id]='';message='';save();closeModal();render();};$('cancel').onclick=closeModal;};
// Yield between search slices so the proof dialog can be closed at any time.
let checkToken=0;
$('modal').addEventListener('close',()=>{checkToken++;});
$('check').onclick=async()=>{
  const token=++checkToken,l=level(),route=live(),start=Ink.walk(l,route),remaining=l.limit-route.length;
  dialog('Route check','<h2>Can it print?</h2><p id="check-detail">Checking continuations within your remaining '+remaining+' rolls…</p>');
  const iterator=Ink.search(l,start,remaining);
  let result;
  do{
    await new Promise(resolve=>setTimeout(resolve,0));
    if(token!==checkToken||!$('modal').open)return;
    result=iterator.next();
  }while(!result.done);
  const proof=result.value;
  if(!proof){
    $('check-detail').textContent='No route from '+coord(start.x,start.y)+' can finish this plate in the remaining '+remaining+' rolls. Undo to try an earlier position, or reset the plate.';
    return;
  }
  $('check-detail').textContent='From '+coord(start.x,start.y)+', the shortest finish takes '+proof.length+' more roll'+(proof.length===1?'':'s')+'. You have '+remaining+' left.';
  const reveal=document.createElement('button');reveal.className='primary';reveal.id='hint';reveal.textContent='Reveal next roll';$('content').append(reveal);
  reveal.onclick=()=>{
    const d=proof.path[0],next=Ink.step(l,start,d),face=next.pose[1],ink=next.ink[face-1],cell=l.map[next.y][next.x];
    const effect=next.printed>start.printed?'It prints mark '+pad(next.printed)+'.':Ink.colors[cell]?'The pad inks face '+face+' in '+Ink.colors[cell].toLowerCase()+'.':ink==='.'?'The face stays dry.':'It carries '+Ink.colors[ink].toLowerCase()+'.';
    const hint=document.createElement('p');hint.id='hint-text';hint.textContent='Roll '+names[d]+' to '+coord(next.x,next.y)+'. Face '+face+' lands underneath. '+effect;reveal.replaceWith(hint);
  };
};
const proofs={};
$('replay').onclick=()=>{
  const l=level();let chosen=live()?'current':'optimal';
  function choices(){
    dialog('Route viewer','<h2>Follow a route.</h2><div class="routebuttons">'+['current','best','optimal'].map(k=>'<button data-route="'+k+'" aria-pressed="'+(k===chosen)+'" '+((k==='current'&&!live())||(k==='best'&&!book.best[l.id])?'disabled':'')+'>'+({current:'Current route',best:'Personal best',optimal:'Shortest proof'})[k]+'</button>').join('')+'</div><p>Step through the rolls on the press bed. Your current game is saved.</p><button class="primary" id="watch">View route →</button>');
    document.querySelectorAll('[data-route]').forEach(b=>b.onclick=()=>{chosen=b.dataset.route;choices();});
    $('watch').onclick=()=>{const path=chosen==='current'?live():chosen==='best'?book.best[l.id]:(proofs[l.id]??=Ink.solve(l)).path;playback={path,cursor:0,label:chosen==='optimal'?'Proof':'Replay'};closeModal();render();};
  }choices();
};
document.querySelectorAll('[data-d]').forEach(b=>b.onclick=()=>roll(b.dataset.d));
$('board').onclick=e=>{if(playback)return;const hit=e.target.closest('[data-xy]');if(!hit)return;
  const [x,y]=hit.dataset.xy.split(',').map(Number),s=Ink.walk(level(),live()),vec=[x-s.x,y-s.y].toString();
  const d={'1,0':'E','-1,0':'W','0,1':'S','0,-1':'N'}[vec];if(d)roll(d);
  else if(live().length<level().limit&&s.printed<level().goals.length){message='Tap a tile next to the block to roll once.';render();}
};
document.addEventListener('keydown',e=>{
  if($('modal').open||playback||e.altKey||e.ctrlKey||e.metaKey)return;
  const d={ArrowUp:'N',ArrowDown:'S',ArrowLeft:'W',ArrowRight:'E',w:'N',a:'W',s:'S',d:'E'}[e.key];
  if(d){e.preventDefault();roll(d);}else if(e.key==='z'){e.preventDefault();undo();}
});
save();render();

matchMedia('(max-width:760px)').addEventListener('change',render);
