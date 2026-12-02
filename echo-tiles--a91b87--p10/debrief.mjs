import {start,act,coord} from './engine.mjs';
import {mapSVG} from './chart.mjs';

const $=id=>document.getElementById(id);
const names={N:'Walk north',E:'Walk east',S:'Walk south',W:'Walk west',pulse:'Send pulse'};

export function openDebrief(chart,record) {
  const frames=[start(chart,record.launch)];
  for (const action of record.actions) {
    const previous=frames.at(-1);
    const next=act(chart,previous,action);
    if(next!==previous) frames.push(next);
  }
  const last=frames.length-1;
  if(frames[last].status==='active') return;

  const slider=$('replaySeek');
  const dialog=$('debrief');
  slider.max=String(last);
  $('replayTitle').textContent=chart.title;
  const sites=frame=>frame.candidates.map(id=>coord(chart,id)).join(', ');

  function show(turn) {
    const current=frames[turn];
    const previous=frames[Math.max(turn-1,0)];
    const entry=current.log.at(-1);
    const from=coord(chart,previous.pos);
    const to=coord(chart,current.pos);
    const stage='Turn '+turn+' of '+last;
    slider.value=String(turn);
    slider.setAttribute('aria-valuetext',stage);
    $('replayTurn').textContent=stage;
    $('backTurn').disabled=turn===0;
    $('nextTurn').disabled=turn===last;
    $('actionName').textContent=entry?names[entry.action]:'Launch';
    let observation='Hidden launch tile revealed.';
    if(entry) observation=entry.action==='pulse'?'N / E / S / W · '+entry.detail:entry.detail+'.';
    if(current.status==='lost') observation+=' Turns exhausted.';
    $('observation').textContent=observation;
    $('actual').textContent=turn?from+' → '+to:to;
    $('remaining').textContent=String(current.energy);
    $('charges').textContent=String(current.pulses);
    $('before').textContent=turn?sites(previous):'—';
    $('after').textContent=sites(current);
    $('replayMap').innerHTML=mapSVG(chart,current,frames.slice(0,turn+1).map(frame=>frame.pos));
  }
  slider.oninput=()=>show(Number(slider.value));
  $('backTurn').onclick=()=>show(Number(slider.value)-1);
  $('nextTurn').onclick=()=>show(Number(slider.value)+1);
  $('closeReplay').onclick=()=>dialog.close();
  dialog.onclose=()=>{
    for (const id of ['replayMap','before','after','actual','observation','actionName','remaining','charges','replayTurn','replayTitle']) {
      $(id).replaceChildren();
    }
    slider.oninput=null;
    $('backTurn').onclick=null;
    $('nextTurn').onclick=null;
  };
  show(last);
  dialog.showModal();
}
