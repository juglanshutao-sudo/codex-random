import {cast,genres,levels,start,commit,forecast,encode,decode} from './engine.mjs';
const $=s=>document.querySelector(s);
const actNames=['I','II','III'],out=b=>b?'Stage':'Shelve',num=n=>n>0?'+'+n:String(n);
const mandate=(l,i)=>l.goal[i]==='Y';
const dialog=$('#dialog'),body=$('#dialogBody');
let state=start(0),selected=0,move=-1,phase='plan',lastTrigger,invalid='';
function enter(s,showLatest=true){
  state=s;selected=s.seats[0];move=-1;
  phase=s.log.length&&showLatest?'reveal':'plan';
}
function loadHash(){
  invalid='';
  try{enter(location.hash?decode(decodeURIComponent(location.hash.slice(1))):start(0));}
  catch(e){enter(start(0));invalid='Replay could not be loaded. '+e.message;}
}
function persist(){history.replaceState(null,'','#'+encode(state.level,state.moves));}
function shown(){return phase==='plan'?forecast(state,move):state.log.at(-1);}
function open(title,content){
  lastTrigger=document.activeElement;
  body.innerHTML='<h2>'+title+'</h2>'+content;
  dialog.showModal();$('#close').focus();
}
function close(){dialog.close();if(lastTrigger?.isConnected)lastTrigger.focus();}
$('#close').onclick=close;
dialog.addEventListener('click',e=>{if(e.target===dialog){const r=dialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)close();}});
function detailed(ballot){
  const theme=genres[levels[state.level].genres[ballot.act]];
  return ballot.votes.map(v=>'<div class="vrow"><strong>'+cast[v.id].name+' · '+(v.yes?'Yes':'No')+'</strong><p>'+theme+' taste '+num(v.taste)+' · '+cast[v.peer].name+' '+num(v.neighbour)+' · last vote '+num(v.memory)+' = '+num(v.total)+'</p></div>').join('');
}
function voteDialog(ballot){
  open('The five votes','<p>Act '+actNames[ballot.act]+' · '+levels[state.level].shows[ballot.act]+' · '+ballot.yes+' yes. A positive score is a yes. Three yes votes stage the production.</p>'+detailed(ballot));
}
function updateInspector(v){
  const j=cast[v.id];
  $('#inspector').innerHTML='<h3>'+j.name+' <small> / '+j.role+'</small></h3><p>Looks '+(j.dir===1?'clockwise':'counterclockwise')+'. Trusts '+j.allies.map(id=>cast[id].name).join(' and ')+'.</p><p class="factors">Taste '+num(v.taste)+' · '+cast[v.peer].name+' '+num(v.neighbour)+' · memory '+num(v.memory)+' = '+num(v.total)+' ('+(v.yes?'Yes':'No')+')</p>';
}
function drawSeats(b){
  const circle=$('#circle');
  circle.querySelectorAll('button').forEach(node=>node.remove());
  b.votes.forEach((v,i)=>{
    const button=document.createElement('button'),who=cast[v.id];
    button.className='seat'+(v.id===selected?' active':'');button.dataset.slot=i;button.dataset.juror=v.id;
    button.setAttribute('aria-pressed',v.id===selected);
    button.setAttribute('aria-label',who.name+', seat '+(i+1)+', '+(v.yes?'yes':'no')+'. Inspect vote');
    button.innerHTML='<img alt="" src="art/juror-'+v.id+'.png"><strong>'+who.name+'</strong><span class="vote">'+(v.yes?'YES':'NO')+'</span>';
    button.onclick=()=>{selected=v.id;render();document.querySelector('[data-juror="'+v.id+'"]').focus({preventScroll:true});};
    circle.append(button);
  });
  updateInspector(b.votes.find(v=>v.id===selected));
}
function scoreBlock(b){
  return '<div class="score"><div class="score-header"><span class="micro">'+(phase==='plan'?'BALLOT FORECAST':'BALLOT REVEALED')+'</span><button class="plain" id="explain">All five reasons</button></div><div class="score-body"><b id="tally">'+b.yes+' yes · '+(5-b.yes)+' no</b><div class="chips" aria-hidden="true">'+b.votes.map(v=>'<span class="chip '+(v.yes?'y':'n')+'">'+(v.yes?'Y':'N')+'</span>').join('')+'</div></div></div>';
}
function trade(dir){
  const slot=state.seats.indexOf(selected);
  return {index:dir===1?slot:(slot+4)%5,peer:cast[state.seats[(slot+dir+5)%5]].name};
}
function render(){
  const level=levels[state.level],b=shown();
  $('#level').value=state.level;
  drawSeats(b);
  document.querySelector('.stage-top span:last-child').textContent='ACT '+actNames[b.act]+' · AIM TO '+out(mandate(level,b.act)).toUpperCase();
  const success=state.log.every((v,i)=>v.pass===mandate(level,i));
  const head='<div class="ribbon"><span>'+level.name.toUpperCase()+'</span><span>ACT '+actNames[b.act]+' / III</span></div>';
  let html=head+'<h2>'+level.shows[b.act]+'</h2><p class="genre">'+genres[level.genres[b.act]]+' &nbsp;·&nbsp; Mandate: <b>'+out(mandate(level,b.act))+'</b> this production.</p>'+scoreBlock(b);
  if(phase==='plan'){
    const a=trade(-1),c=trade(1);
    const preview=move<0?'Current seats.':cast[state.seats[move]].name+' ↔ '+cast[state.seats[(move+1)%5]].name+'.';
    html+='<div class="controls"><div class="controls-title"><strong>Rehearse an exchange</strong><span>'+state.left+' left</span></div><p class="decision">Preview '+cast[selected].name+(move<0?' trading seats with a neighbour.':' trading with either original neighbour.')+'</p><div class="btns"><button id="ccw" '+(!state.left?'disabled':'')+'>↶ '+a.peer+'</button><button id="cw" '+(!state.left?'disabled':'')+'>'+c.peer+' ↷</button></div><p class="decision">'+preview+' '+(move>=0?'<button class="plain" id="undo">Undo preview</button>':'Holding costs no exchanges.')+'</p></div><button class="primary" id="commit">Reveal ballot'+(move>=0?' · spend 1':' · hold seats')+' <span>→</span></button>';
  }else if(phase==='reveal'){
    const met=b.pass===mandate(level,b.act);
    html+='<div class="controls-title"><strong>'+(b.pass?'Production staged':'Production shelved')+'</strong></div><p class="note">'+(met?'The jury met this mandate.':'The jury missed this mandate.')+(b.act<2?' Each yes carries +1 and each no carries −1 into the next vote.':' All three acts have now been decided.')+'</p><button class="primary" id="advance">'+(b.act===2?'Read the closing notice':'Open act '+actNames[b.act+1])+' <span>→</span></button>';
  }else{
    const met=state.log.filter((v,i)=>v.pass===mandate(level,i)).length;
    html=head+'<h2>'+(success?'A standing ovation':'A divided house')+'</h2><p class="genre">Closing notice · '+met+' of 3 mandates met</p><p class="note">'+(success?'The season will open as commissioned.':'The season took a different shape. The programme notes trace where it changed.')+' Your company used '+(level.budget-state.left)+' of '+level.budget+' exchanges.</p><div class="ending"><button class="minor" id="runlog">Review the three ballots</button><button class="minor" id="retry">Play this programme again</button>'+(state.level<2?'<button class="primary" id="nextlevel">Next programme <span>→</span></button>':'<button class="primary" id="shareend">Share this performance <span>→</span></button>')+'</div>';
  }
  $('#ticket').innerHTML=html;
  if($('#explain'))$('#explain').onclick=()=>voteDialog(b);
  if(phase==='plan'){
    for(const [key,dir] of [['ccw',-1],['cw',1]])$('#'+key).onclick=()=>{move=trade(dir).index;render();$('#'+key).focus({preventScroll:true});announce('Preview, '+shown().yes+' yes votes.');};
    if($('#undo'))$('#undo').onclick=()=>{move=-1;render();$('#ccw').focus({preventScroll:true});announce('Preview undone.');};
    $('#commit').onclick=()=>{state=commit(state,move);move=-1;phase='reveal';persist();render();$('#advance').focus({preventScroll:true});announce('Ballot revealed. '+shown().yes+' yes.');};
  }else if(phase==='reveal'){
    $('#advance').onclick=()=>{phase=state.log.length===3?'end':'plan';render();($('#commit')||$('#runlog')).focus({preventScroll:true});announce(phase==='end'?'Closing notice.':'Next act opened.');};
  }else{
    $('#retry').onclick=()=>changeLevel(state.level);
    if($('#nextlevel'))$('#nextlevel').onclick=()=>changeLevel(state.level+1);
    if($('#shareend'))$('#shareend').onclick=replayDesk;
    $('#runlog').onclick=()=>open('Ballot archive',state.log.map(v=>'<h3>Act '+actNames[v.act]+' · '+level.shows[v.act]+'</h3>'+detailed(v)).join(''));
  }
  $('#timeline').innerHTML=level.shows.map((name,i)=>{
    const r=state.log[i],target=mandate(level,i);
    return '<div class="act"><div class="act-top"><b>ACT '+actNames[i]+'</b><span>'+genres[level.genres[i]].toUpperCase()+'</span></div><h3>'+name+'</h3><p>Mandate: '+out(target)+(r?' · <button class="plain" data-log="'+i+'">'+(r.pass?'Staged':'Shelved')+' ('+r.yes+' yes)</button>':'')+'</p></div>';
  }).join('');
  document.querySelectorAll('[data-log]').forEach(el=>el.onclick=()=>voteDialog(state.log[Number(el.dataset.log)]));
}
function announce(s){$('#status').textContent=s;}
function changeLevel(i){
  enter(start(i));persist();render();announce('Programme opened: '+levels[i].name+'.');
}
function replayDesk(){
  const code=encode(state.level,state.moves);
  open('Replay desk','<p>A code records the programme and each sealed ballot. Open it here to return to the last reveal, or copy a link for someone using this same hosted copy.</p><label>Performance code<input id="code" spellcheck="false" autocomplete="off" value="'+code+'"></label><div class="btns"><button id="loadcode">Open code</button><button id="copycode">Copy link</button></div><p id="replaymsg" role="status"></p>');
  $('#loadcode').onclick=()=>{try{const s=decode($('#code').value.trim());enter(s);persist();close();render();announce('Performance restored.');}catch(e){$('#replaymsg').textContent=e.message;}};
  $('#copycode').onclick=async()=>{
    try{const s=decode($('#code').value.trim());const url=new URL(location.href);url.hash=encode(s.level,s.moves);
      try{await navigator.clipboard.writeText(url.href);$('#replaymsg').textContent='Replay link copied.';}
      catch{const input=document.createElement('input');input.readOnly=true;input.value=url.href;input.setAttribute('aria-label','Replay link');$('#replaymsg').replaceChildren('Select and copy this link. ',input);input.select();}
    }catch(e){$('#replaymsg').textContent=e.message;}
  };
}
$('#rules').onclick=()=>open('How to play','<ol><li>Guide the five jurors through three productions. The programme notes show which shows the festival wants to stage or shelve. Three yes votes stage a show.</li><li>Select a portrait. Each juror looks one seat clockwise or counterclockwise. A trusted neighbour adds +2. Everyone else gives −1. Their taste for the current genre adds −1, 0 or +1.</li><li>Preview one adjacent exchange per act, or hold. Previewing is free. Reveal both spends the exchange and seals all five votes simultaneously. A total above zero votes yes.</li><li>Each juror carries their own last vote (+1 for yes, −1 for no) into the next act. Match all three mandates to win.</li></ol><p>Use Tab and Enter or Space for controls. Escape closes this sheet. Use Replay desk to save or restore a performance.</p>');
$('#replay').onclick=replayDesk;
$('#level').innerHTML=levels.map((l,i)=>'<option value="'+i+'">'+(i+1)+'. '+l.name+'</option>').join('');
$('#level').onchange=()=>changeLevel(Number($('#level').value));
window.addEventListener('hashchange',()=>{loadHash();render();announce(invalid||'Performance restored.');});
loadHash();render();if(invalid)announce(invalid);
