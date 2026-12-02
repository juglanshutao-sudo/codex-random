import {create, record, restore, pairs, neighbors, coordinate, CARGO, BUYERS, score, preview, step, round} from './engine.js';
import {block, sea, coast} from './art.js';
import {ENDGAME_LIMIT,solveEndgame} from './endgame.js';
const $ = id=>document.getElementById(id);
const KEY='north-sound.icehouse.1';
let match=create(), selection=[], replay=null, orderSide=0, saveWarning='';
const names=['You','Skipper Vale'], marks=['◇','≈','✶'], css=['glacier','brine','rose'];
try {
  const saved=localStorage.getItem(KEY);
  if(saved) match=restore(JSON.parse(saved));
} catch {saveWarning='Could not restore the local match. Use Match desk to import a file.';}
function save(){
  try {localStorage.setItem(KEY,JSON.stringify(record(match)));saveWarning='';}
  catch {saveWarning='Local saving is unavailable. Export your match in Match desk.';}
}
function tell(msg){$('announce').textContent=msg;}
function showDialog(title,content){
  $('dlg-title').textContent=title;$('dlg-content').innerHTML=content;
  if(!$('dialog').open)$('dialog').showModal();
}
$('close').onclick=()=>$('dialog').close();
$('dialog').addEventListener('click',e=>{if(e.target===$('dialog')){const b=$('dialog').getBoundingClientRect();if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)$('dialog').close();}});
const pointLabel=x=>x===1?'point':'points';
const pairLabel=p=>p.map(coordinate).join(' + ');
function summary(state){
  const [a,b]=state.players.map(score);
  return a===b?'The captains tie.':a>b?'You win the market!':'Skipper Vale wins.';
}
function reviewState(){
  return replay===null?match:match.log.slice(0,replay).reduce((state,move)=>step(state,move.pair),create(match.seed));
}
function cargo(type,txt){
  return '<span class="need '+css[type]+'"><span class="symbol" aria-hidden="true">'+marks[type]+'</span>'+txt+'</span>';
}
function renderOrder(s){
  const p=s.players[orderSide], main=p.order, second=(main+1)%3;
  $('switch-orders').textContent=orderSide?'View yours':'View rival';
  $('order').innerHTML='<div class="ticket"><div class="ticket-top"><span class="eyebrow">'+(orderSide?'VALE’S':'YOUR')+' STANDING ORDER</span><span class="reward">+6 PTS</span></div><h3>'+BUYERS[main]+'</h3><div class="cargo-row">'+cargo(main,CARGO[main]+' '+Math.min(2,p.stock[main])+'/2')+cargo(second,CARGO[second]+' '+Math.min(1,p.stock[second])+'/1')+'</div><div class="ticket-foot"><span>Ships automatically when filled.</span><span>SHIPPED '+p.ships+'</span></div></div>';
  const you=s.players[0], first=you.order,other=(first+1)%3;
  $('mobile-order').textContent='You '+score(you)+' · Vale '+score(s.players[1])+'   |   Order: '+marks[first]+' '+CARGO[first]+' '+Math.min(2,you.stock[first])+'/2, '+marks[other]+' '+CARGO[other]+' '+Math.min(1,you.stock[other])+'/1';
}
function renderLog(s){
  $('logs').replaceChildren();
  if(!s.log.length){$('logs').innerHTML='<p class="intro">The floe is open. Make the first cut.</p>';return;}
  s.log.slice(-3).reverse().forEach(m=>{
    const row=document.createElement('div');row.className='event';
    row.innerHTML='<div><b>'+names[m.actor]+'</b> · '+pairLabel(m.pair)+(m.ships?' · shipped':'')+'<br><small>'+m.warmed.length+' warmed · '+m.melted.length+' melted</small></div><span class="tally">+'+(m.base+m.ships*6)+' pts</span>';
    $('logs').append(row);
  });
}
function paintArt(){
  sea($('water'));coast($('coast'));
  document.querySelectorAll('.tile canvas').forEach(cv=>block(cv,+cv.dataset.type,+cv.dataset.id));
}
function render(focusId){
  const s=reviewState(), options=pairs(s.board), finished=!options.length, selectedHeat=selection.length===2?preview(s,selection):null;
  const available=new Set(options.flat());
  $('turnchip').textContent=replay!==null?'Replay':finished?'Market closed':'Your turn';
  $('round').textContent='CUT '+String(s.log.length+(finished?0:1)).padStart(2,'0');
  $('scores').innerHTML=s.players.map((p,i)=>'<div class="scoreline"><span class="avatar '+(i?'other':'')+'" aria-hidden="true">'+(i?'≋':'✧')+'</span><div class="captain">'+names[i]+'<span class="detail">'+p.base+' ice · '+p.ships+' shipped</span></div><div class="points">'+score(p)+' <small>pts</small></div></div>').join('');
  renderOrder(s);renderLog(s);$('foot-seed').textContent='CHART / '+s.seed;
  $('grid').replaceChildren();
  s.board.forEach((v,i)=>{
    const btn=document.createElement('button');
    btn.className='tile '+(v?css[v.type]:'water');btn.id='block-'+i;
    btn.disabled=!v||!available.has(i)||replay!==null;
    btn.setAttribute('aria-label',coordinate(i)+(v?' '+CARGO[v.type]+', '+v.value+' '+pointLabel(v.value):' open water'));
    if(v) {
      btn.setAttribute('aria-pressed',String(selection.includes(i)));
      const cv=document.createElement('canvas');cv.dataset.type=v.type;cv.dataset.id=i;
      cv.setAttribute('aria-hidden','true');
      const val=document.createElement('span');val.className='val';val.textContent=v.value;
      const sig=document.createElement('span');sig.className='symbol';sig.textContent=marks[v.type];
      btn.append(cv,val,sig);
      if(selection.includes(i))btn.classList.add('choice');
      else if(selection.length===1 && neighbors(selection[0]).includes(i))btn.classList.add('mate');
      if(selectedHeat?.warmed.includes(i))btn.classList.add('heat');
    }else btn.textContent='·';
    btn.onclick=()=>pick(i);
    btn.onkeydown=e=>{
      const delta={ArrowLeft:-1,ArrowRight:1,ArrowUp:-5,ArrowDown:5}[e.key];
      if(delta){e.preventDefault();let j=i;while(true){const k=j+delta;if(k<0||k>=25||!neighbors(j).includes(k))break;j=k;if(available.has(j)){$('block-'+j)?.focus();break;}}}
    };
    $('grid').append(btn);
  });
  $('review').disabled=!match.log.length;
  const remaining=s.board.filter(Boolean).length;
  $('analysis-bar').hidden=finished||remaining>ENDGAME_LIMIT;
  $('analysis-count').textContent=remaining+' blocks on the floe';
  const draft=$('draft');
  if(replay!==null){
    $('action-label').textContent='REPLAY · '+replay+' / '+match.log.length;
    const m=s.log.at(-1);
    $('hint').textContent=m?names[m.actor]+' drafted '+pairLabel(m.pair)+'.':'Opening chart.';
    if(replay===match.log.length && !pairs(s.board).length)$('hint').textContent=summary(s);
    draft.textContent=replay===match.log.length?'Return to game':'Next cut →';draft.disabled=false;
  }else if(finished){
    $('action-label').textContent='NO ADJACENT PAIRS LEFT';$('hint').textContent=summary(s);
    draft.textContent='New match →';draft.disabled=false;
  }else{
    $('action-label').textContent=selection.length===2?'CUT FORECAST':selection.length?'ONE BLOCK MARKED':'ON THE FLOE';
    $('hint').textContent=selectedHeat?'+'+(selectedHeat.base+selectedHeat.ships*6)+' pts · '+selectedHeat.warmed.length+' warmed · '+selectedHeat.melted.length+' melt':selection.length?'Choose a block sharing its edge.':'Choose two neighboring blocks.';
    draft.textContent='Draft pair →';draft.disabled=selection.length!==2;
  }
  if(saveWarning){$('logs').insertAdjacentHTML('afterbegin','<p class="err"></p>');$('logs').firstChild.textContent=saveWarning;}
  document.querySelectorAll('.tile canvas').forEach(cv=>block(cv,+cv.dataset.type,+cv.dataset.id));
  if(focusId!==undefined)$('block-'+focusId)?.focus({preventScroll:true});
}
function pick(i){
  if(selection.includes(i)) selection=selection.filter(n=>n!==i);
  else if(selection.length===1 && neighbors(selection[0]).includes(i))selection.push(i);
  else selection=[i];
  render(i);tell((selection.length?pairLabel(selection)+'. ':'')+$('hint').textContent);
}
$('draft').onclick=()=>{
  if(replay!==null){
    replay=replay===match.log.length?null:replay+1;render();tell($('hint').textContent);return;
  }
  if(!pairs(match.board).length){desk();return;}
  if(selection.length!==2)return;
  const old=match.log.length;
  match=round(match,selection);selection=[];save();render();
  const message=match.log.slice(old).map(m=>names[m.actor]+' drafted '+pairLabel(m.pair)+' for '+(m.base+6*m.ships)+' points.').join(' ');
  tell(message+' '+$('hint').textContent);
};
$('switch-orders').onclick=()=>{orderSide=1-orderSide;renderOrder(reviewState());};
$('review').onclick=()=>{
  showDialog('Replay the cuts','<p>Choose where to start. Next cut reveals one captain’s pick at a time.</p><div id="steps" class="btns"></div><button class="secondary" id="back-live">Return to game</button>');
  for(let k=0;k<=match.log.length;k++){
    const btn=document.createElement('button');btn.className='secondary';
    btn.textContent=k?k+' · '+names[match.log[k-1].actor]:'Opening';
    btn.onclick=()=>{replay=k;selection=[];$('dialog').close();render();$('draft').focus();};$('steps').append(btn);
  }
  $('back-live').onclick=()=>{replay=null;$('dialog').close();render();};
};
function endgameTable(){
  const s=reviewState(), table=solveEndgame(s);
  if(!table.choices.length)return;
  showDialog('Endgame table','<p class="analysis-meta" id="analysis-meta"></p><p>Compare every legal cut. The table assumes both captains maximize their final lead. Live Vale uses a one-reply lookahead.</p><label class="field" for="line-pick">Opening cut and your final margin</label><select id="line-pick"></select><p class="field">Best continuation</p><ol id="variation"></ol><div class="btns" id="analysis-actions"></div>');
  $('analysis-meta').textContent=table.remaining+' BLOCKS · '+table.positions+' POSITIONS CHECKED';
  const signed=value=>value===0?'tie':value>0?'you win by '+value:'Vale wins by '+(-value);
  table.choices.forEach((choice,i)=>{
    const o=document.createElement('option');o.value=i;o.textContent=pairLabel(choice.pair)+' — '+signed(choice.margin);$('line-pick').append(o);
  });
  const variation=()=>{
    const choice=table.choices[Number($('line-pick').value)];$('variation').replaceChildren();
    choice.line.forEach((pair,i)=>{
      const li=document.createElement('li');
      li.textContent=names[(s.turn+i)%2]+' · '+pairLabel(pair);$('variation').append(li);
    });
  };
  $('line-pick').onchange=variation;variation();
  if(replay===null && s.turn===0){
    const mark=document.createElement('button');mark.className='primary';mark.textContent='Mark this pair';
    mark.onclick=()=>{selection=[...table.choices[Number($('line-pick').value)].pair];$('dialog').close();render();$('draft').focus();tell($('hint').textContent);};
    $('analysis-actions').append(mark);
  }
}
$('analyze').onclick=endgameTable;
$('rules').onclick=()=>showDialog('Captain’s rulebook','<p class="rule"><b>1. Cut a pair.</b>Choose any two ice blocks that share an edge. The large numbers are points. Confirm with Draft pair.</p><p class="rule"><b>2. Read the thaw.</b>Every block beside your cut loses one point. Ice at zero disappears. Melting stops there. The −1 marks preview the change.</p><p class="rule"><b>3. Ship your order.</b>'+marks.map((m,i)=>m+' '+CARGO[i]).join(' · ')+'. Collect two of your first cargo and one of the second to ship for six extra points. The same order repeats and surplus cargo carries over.</p><p class="rule"><b>4. Beat Skipper Vale.</b>You pick first. Vale scores by the same rules, with a different buyer. When no edge-sharing pair remains, the higher total wins. Equal totals share the win.</p><p class="rule"><b>Endgame table.</b>At 12 surviving blocks or fewer, Analyze endgame compares all legal cuts under optimal play. You can also inspect an earlier cut in Replay.</p>');
function desk(){
  showDialog('Match desk','<p class="smallinfo" id="saved-info"></p><form id="new-form"><label class="field" for="seed">New chart seed</label><input id="seed" type="text" maxlength="32" required pattern="[A-Za-z0-9][A-Za-z0-9 _\\-]{0,31}" autocomplete="off"><p class="smallinfo">The same seed deals the same ice and standing orders. Starting a match replaces the local save.</p><div class="btns"><button class="primary">Start match</button><button class="secondary" type="button" id="reroll">Roll seed</button></div></form><hr><div class="btns"><button class="secondary" id="export">Export match</button><button class="secondary" id="import">Import match</button><input type="file" id="file" accept=".json,application/json" hidden></div><p class="smallinfo">A match file stores the seed and every committed pair. Importing replays those picks and replaces the local save.</p><p class="err" role="alert" id="error"></p>');
  $('saved-info').textContent=saveWarning||'Current chart: '+match.seed+' · '+match.log.length+' cuts. Committed turns save automatically.';
  $('seed').value=match.seed;
  $('reroll').onclick=()=>{const r=new Uint32Array(1);crypto.getRandomValues(r);$('seed').value='FLOE-'+r[0].toString(36).toUpperCase();};
  const install=s=>{match=s;orderSide=0;replay=null;selection=[];save();$('dialog').close();render();tell('Chart '+s.seed+' ready.');};
  $('new-form').onsubmit=e=>{e.preventDefault();try{install(create($('seed').value.trim()));}catch(err){$('error').textContent=err.message;}};
  $('export').onclick=()=>{
    const url=URL.createObjectURL(new Blob([JSON.stringify(record(match),null,2)+'\n'],{type:'application/json'}));
    const a=document.createElement('a');a.href=url;a.download='icehouse-'+match.seed+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  };
  $('import').onclick=()=>$('file').click();
  $('file').onchange=async e=>{
    try{const f=e.target.files[0];if(!f)return;if(f.size>8192)throw Error('Match file exceeds 8 KB.');install(restore(JSON.parse(await f.text())));}
    catch(err){$('error').textContent='Could not load match. '+err.message;e.target.value='';}
  };
}
$('desk').onclick=desk;
render();
let pending;
new ResizeObserver(()=>{cancelAnimationFrame(pending);pending=requestAnimationFrame(paintArt);}).observe($('chart'));
paintArt();
