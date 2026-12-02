import {arrows,decode,directions,legal,replay,side} from './engine.mjs';
import {analyze,lessons} from './study.mjs';
const el=id=>document.getElementById(id);
const names=['Draw','Ember','Ochre'];
const coordinate=index=>String.fromCharCode(65+index%6)+(Math.floor(index/6)+1);
function diagram(board,newId,lines,description){
  const winning=new Set(lines.flat());
  const figure=document.createElement('div');
  figure.className='mini-board';figure.setAttribute('role','img');
  const rows=Array.from({length:6},(_,r)=>board.slice(r*6,r*6+6).map(id=>id?names[side(id)][0]:'.').join('')).join(', ');
  figure.setAttribute('aria-label',description+' Rows from top: '+rows+'. E for Ember, O for Ochre, dot for empty.');
  board.forEach((id,i)=>{
    const cell=document.createElement('i');
    cell.className=id?'mini-piece '+(side(id)===1?'red':'gold'):'mini-hole';
    if(id===newId)cell.classList.add('incoming');
    if(winning.has(i))cell.classList.add('four');
    figure.append(cell);
  });
  return figure;
}
export function showStudy({moves,liveMove,modal,commit}){
  const positions='<option value="current">Current decision</option>'+Object.entries(lessons).map(([key,lesson])=>'<option value="'+key+'">'+lesson.title+'</option>').join('');
  modal('Move study','<div class="study-field"><label for="positionSelect">Position</label><select id="positionSelect">'+positions+'</select></div><p id="studyQuestion"></p><fieldset class="pick-lane"><legend>Try a lane</legend><div id="laneChoices"></div></fieldset><div class="phases"><figure><figcaption>01 · Drop <span id="dropDirection"></span></figcaption><div id="dropMap"></div><p id="dropCaption"></p></figure><figure><figcaption>02 · Tilt <span id="tiltDirection"></span></figcaption><div id="tiltMap"></div><p id="tiltCaption"></p></figure></div><p class="study-key">Columns A–F · rows 1–6 from the top. Outlined discs trace the move and winning lines.</p><div class="analysis-result" aria-live="polite"><strong id="analysisTitle"></strong><p id="replyInfo"></p></div><div class="studyCommit"><p id="commitNotice"></p><button id="commitStudy" class="primary"></button></div>');
  el('dialog').classList.add('study-dialog');
  let prefix=moves,state=replay(moves),chosen=0;
  function forecast(lane){
    chosen=lane;const {next,dropIndex,finalIndex,shifted,replyWins}=analyze(state,lane);
    const endedOnDrop=next.outcome?.phase==='drop';
    const nextPlayer=names[side(next.count+1)];
    const canUseLive=liveMove && el('positionSelect').value==='current';
    for(const button of el('laneChoices').children)button.setAttribute('aria-pressed',String(+button.dataset.lane===lane));
    el('dropDirection').textContent=arrows[state.gravity]+' '+directions[state.gravity];
    el('tiltDirection').textContent=endedOnDrop?'Skipped':arrows[next.gravity]+' '+directions[next.gravity];
    el('dropMap').replaceChildren(diagram(next.dropped,next.count,endedOnDrop?next.outcome.lines:[],'After drop.'));
    el('dropCaption').textContent=names[side(next.count)]+' lands at '+coordinate(dropIndex)+'.';
    el('tiltMap').replaceChildren();
    if(endedOnDrop){
      const note=document.createElement('div');note.className='no-tilt';note.textContent='The match ends on the drop.';
      el('tiltMap').append(note);
      el('tiltCaption').textContent='Gravity does not turn.';
    }else{
      el('tiltMap').append(diagram(next.board,next.count,next.outcome?.lines??[],'After tilt.'));
      el('tiltCaption').textContent=shifted+' '+(shifted===1?'disc shifts':'discs shift')+' · new disc at '+coordinate(finalIndex)+'.';
    }
    if(next.outcome?.winner){
      el('analysisTitle').textContent=names[next.outcome.winner]+' wins on the '+(endedOnDrop?'drop':'tilt');
      el('replyInfo').textContent=next.outcome.winner===side(next.count)?'The moving side completes four.':'This lane makes four for the opponent.';
    }else if(next.outcome){
      el('analysisTitle').textContent='Draw';
      el('replyInfo').textContent=next.outcome.reason==='double'?'Both colors make four on the same tilt.':'The board fills without a line.';
    }else{
      el('analysisTitle').textContent=nextPlayer+' to reply';
      el('replyInfo').textContent=replyWins.length?'Immediate winning '+(replyWins.length===1?'reply: lane ':'replies: lanes ')+replyWins.map(l=>l+1).join(', ')+'.':nextPlayer+' has no winning lane on the very next move.';
    }
    el('commitNotice').textContent=canUseLive?'Preview only until you play.':'Starts a new live challenge here and replaces the current match.';
    el('commitStudy').textContent=canUseLive?'Play lane '+(lane+1):'Start challenge · play '+(lane+1);
  }
  function setPosition(key){
    prefix=key==='current'?moves:decode(lessons[key].code);
    state=replay(prefix);
    el('studyQuestion').textContent=key==='current'?names[side(state.count+1)]+' to move. Compare the drop with the settled board.':lessons[key].question;
    const options=legal(state);el('laneChoices').replaceChildren();
    for(let lane=0;lane<6;lane++){
      const button=document.createElement('button');button.type='button';button.dataset.lane=lane;button.disabled=!options.includes(lane);
      button.textContent=lane+1;button.setAttribute('aria-label','Preview lane '+(lane+1));button.onclick=()=>forecast(lane);el('laneChoices').append(button);
    }
    forecast(options.includes(chosen)?chosen:Math.min(...options));
  }
  el('positionSelect').onchange=e=>setPosition(e.target.value);
  el('commitStudy').onclick=()=>commit(prefix,chosen,liveMove&&el('positionSelect').value==='current');
  setPosition('current');
}
