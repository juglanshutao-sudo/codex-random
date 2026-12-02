import {begin,commit,encode,restore,preview,season,tally,sum,GATES,TIDES,HABITATS,WATCHES} from './model.mjs';
import {decisions,debrief} from './decisions.mjs';
import {drawBird} from './birds.mjs';

const $=id=>document.getElementById(id);
const key='tidal-council:season:v1';
let game=begin(1847), message='', snapshot=null, gate=1;
function readGame(raw, note){
  snapshot=raw;
  try {
    game=raw===null ? begin(1847) : restore(JSON.parse(raw));
    message=note;
  } catch {
    game=begin(1847);
    message='The stored season could not be read. A fresh season is ready.';
  }
  gate=game.gate;
  if($('dialog').open) $('dialog').close();
}
try{
  const raw=localStorage.getItem(key);
  readGame(raw,raw?'Saved season restored.':'');
}catch{message='Local save unavailable. This session can still be played.';}

function adopt(next,note){
  game=next; gate=next.gate; message=note;
  if($('dialog').open) $('dialog').close();
  render();
}
// Compare the snapshot the player acted on while holding an origin-wide
// exclusive lock. Unique revisions distinguish a new run on the same seed.
async function record(next,note){
  const expected=snapshot;
  if(!navigator.locks){
    adopt(next,note+' Session only. Open on localhost or HTTPS to enable saves.');
    return;
  }
  try {
    await navigator.locks.request(key,()=>{
      const current=localStorage.getItem(key);
      if(current!==expected){
        readGame(current,'Season changed in another tab. Review this watch before acting.');
        render();
        return;
      }
      const raw=JSON.stringify({...encode(next),revision:crypto.randomUUID()});
      localStorage.setItem(key,raw);
      snapshot=raw;
      adopt(next,note);
    });
  } catch {
    adopt(next,note+' This browser could not save your season.');
  }
}
addEventListener('storage',event=>{
  if(event.storageArea!==localStorage || (event.key!==key && event.key!==null)) return;
  const raw=localStorage.getItem(key);
  if(raw===snapshot) return;
  readGame(raw,'Season updated from another tab.');
  render();
});
function render(){
  const turn=game.log.length, over=turn===WATCHES;
  const row=over?game.log.at(-1):preview(game,gate);
  const next=season(game.seed)[turn+1];
  const level=row.tide+row.gate;
  $('score').textContent=tally(game).saved;
  $('seed').textContent='Seed '+String(game.seed).padStart(4,'0');
  $('water').textContent='Water · '+['Very low','Low','Mid','High','Very high'][level];
  $('map').style.backgroundImage='url("./art/water-'+level+'.webp")';
  $('watch').textContent=over?'Season complete':'Watch '+String(turn+1).padStart(2,'0')+' / 08';
  $('ticks').innerHTML=Array.from({length:WATCHES},(_,i)=>'<i class="'+(i<turn?'done':i===turn?'now':'')+'"></i>').join('');
  $('controls').hidden=over;$('finished').hidden=!over;$('history').hidden=turn===0;
  $('crew').textContent=game.crew+' gate move'+(game.crew===1?'':'s')+' left · costs '+row.cost;
  $('tide').textContent=(over?'Final watch':'This watch')+' · '+TIDES[row.tide]+' tide';
  $('project').textContent=sum(row.sheltered)+' / '+sum(row.arrivals);
  $('flock-title').textContent=over?'Final arrivals':'Incoming flocks';
  $('outlook-title').textContent=over?'Passage notes':'Next watch';
  $('panel-title').textContent=over?'Season report':'Work the sluice';
  if(over){
    const {saved,total}=tally(game);
    const pct=Math.round(100*saved/total);
    $('instruction').textContent=saved+' of '+total+' arrivals found shelter ('+pct+'%). '+(pct>=85?'A thriving flyway.':pct>=75?'A steady passage.':'A difficult passage.');
  } else {
    $('instruction').textContent=turn===0?'Preview a gate setting before the flock lands.':'Last watch sheltered '+sum(game.log.at(-1).sheltered)+' of '+sum(game.log.at(-1).arrivals)+' arrivals.';
  }
  document.querySelectorAll('[data-gate]').forEach((b,i)=>{
    b.setAttribute('aria-pressed',String(i===gate));
    b.disabled=!preview(game,i);
    b.title=GATES[i]+' · '+Math.abs(i-game.gate)+' gate moves';
  });
  $('flocks').replaceChildren(...HABITATS.map((h,i)=>{
    const entry=document.createElement('div');entry.className='flock';
    entry.innerHTML='<canvas aria-hidden="true"></canvas><small>'+String.fromCharCode(65+i)+' / '+h.name.toUpperCase()+'</small><h3>'+h.flock+'</h3><div class="meter"><span><b>'+row.arrivals[i]+'</b> in</span> · <span><b>'+row.capacities[i]+'</b> spaces</span></div>';
    drawBird(entry.querySelector('canvas'),i);return entry;
  }));
  $('forecast').innerHTML=next?'<h3>'+TIDES[next.tide]+' tide</h3><p>'+HABITATS.map((h,i)=>next.arrivals[i]+' '+h.flock.toLowerCase()).join(' · ')+'</p>':over?'<h3>Migration complete</h3><p>Open the season log to review each watch.</p>':'<h3>Last arrivals</h3><p>This flock closes the autumn migration.</p>';
  if(over) {
    const {missed,highlight}=debrief(game);
    const bottleneck=missed.indexOf(Math.max(...missed));
    const explanation=highlight.gain
      ? GATES[highlight.gate]+' could have sheltered '+highlight.gain+' more on watch '+(highlight.index+1)+'.'
      : 'Your chosen gate matched the best immediate shelter count at every watch.';
    const headline=missed[bottleneck] ? missed[bottleneck]+' '+HABITATS[bottleneck].flock.toLowerCase()+' continued onward' : 'Every arrival found space';
    const cause=missed[bottleneck] ? HABITATS[bottleneck].name+' accounted for the most birds without space. ' : '';
    $('forecast').innerHTML='<h3>'+headline+'</h3><p>'+cause+explanation+'</p><button id="review-highlight" class="outlined">Review watch '+String(highlight.index+1).padStart(2,'0')+' →</button>';
    $('review-highlight').onclick=()=>watchReview(highlight.index,highlight.gate);
  }
  $('feedback').textContent=message;
}
function showDialog(html){
  $('dialog-body').innerHTML=html;
  $('dialog-body').querySelector('h2').id='dialog-title';
  if(!$('dialog').open) $('dialog').showModal();
  $('close').focus();
}
function watchReview(index,selected=game.log[index].gate) {
  const {before,actual,options}=decisions(game,index);
  const trial=options[selected];
  const difference=sum(trial.sheltered)-sum(actual.sheltered);
  const same=selected===actual.gate;
  const count=String(index+1).padStart(2,'0');
  const choice=GATES.map((g,i)=>'<button data-review-gate="'+i+'" aria-pressed="'+(i===selected)+'" '+(options[i]?'':'disabled')+'>'+g+'</button>').join('');
  const species=HABITATS.map((h,i)=>'<tr><th scope="row">'+h.flock+'</th><td>'+actual.sheltered[i]+'</td><td>'+trial.sheltered[i]+'</td><td>'+trial.arrivals[i]+'</td></tr>').join('');
  const replay=game.log.length===WATCHES?'<p class="branch-note">Replay keeps the earlier watches and replaces this watch and the rest of this season.</p><button class="primary" id="branch">Replay from watch '+count+' <span>→</span></button>':'';
  showDialog('<h2>Review watch '+count+'</h2><p>'+TIDES[actual.tide]+' tide · '+before.crew+' gate moves available. You chose <b>'+GATES[actual.gate]+'</b> and sheltered '+sum(actual.sheltered)+' of '+sum(actual.arrivals)+'.</p><div class="review-gates" role="group" aria-label="Compare gate settings">'+choice+'</div><p class="review-effect">'+(same?'Recorded setting':difference>0?difference+' more sheltered':difference<0?(-difference)+' fewer sheltered':'Same number sheltered')+' · '+trial.cost+' move'+(trial.cost===1?'':'s')+' spent</p><table><thead><tr><th>Flock</th><th>Actual</th><th>Preview</th><th>Arrivals</th></tr></thead><tbody>'+species+'</tbody></table>'+replay);
  document.querySelectorAll('[data-review-gate]').forEach(button=>{
    button.onclick=()=>{
      watchReview(index,Number(button.dataset.reviewGate));
      document.querySelector('[data-review-gate="'+button.dataset.reviewGate+'"]').focus();
    };
  });
  if($('branch')) $('branch').onclick=async()=>{
    // Preserve the original gate and budget in the historical prefix.
    await record(before,'Reopened watch '+count+'. Earlier watches were kept.');
    if(game===before) {
      gate=selected;
      render();
      $('commit').focus();
    }
  };
}
function inspectHabitat(index){
  const final=game.log.length===WATCHES;
  const row=final?game.log.at(-1):preview(game,gate);
  const h=HABITATS[index];
  const needs=['Exposed mud shelters sandpipers at low water.','Stilts have the most space at mid water.','Deeper water creates space for teal.'];
  showDialog('<h2>'+h.name+'</h2><p>'+needs[index]+'</p><h3>'+h.flock+'</h3><p>'+row.arrivals[index]+' arrivals · '+row.capacities[index]+' spaces · <b>'+row.sheltered[index]+' '+(final?'sheltered':'projected to shelter')+'</b></p>');
}
document.querySelectorAll('[data-habitat]').forEach(b=>b.onclick=()=>inspectHabitat(Number(b.dataset.habitat)));

document.querySelector('.gates').addEventListener('click',event=>{
  const b=event.target.closest('[data-gate]');
  if(!b||b.disabled) return;
  gate=Number(b.dataset.gate);
  const p=preview(game,gate);
  message='Previewing '+GATES[gate].toLowerCase()+'. Receiving this flock costs '+p.cost+' gate move'+(p.cost===1?'':'s')+'.';
  render();
});
$('commit').onclick=async()=>{
  const next=commit(game,gate), r=next.log.at(-1);
  const note='Watch '+next.log.length+' recorded. '+sum(r.sheltered)+' sheltered, '+(sum(r.arrivals)-sum(r.sheltered))+' continued onward.';
  await record(next,note);
  if(game.log.length===WATCHES)$('replay').focus();
};
$('guide').onclick=()=>showDialog('<h2>Field guide</h2><ol><li>Eight flocks will arrive. Each sheltered bird scores one point. The next watch shows tomorrow’s tide and arrivals.</li><li>Drain favors sandpipers on the mudflat. Retain favors teal in open water. Stilts prefer a mid-level reed edge. Ebb lowers the water and flood raises it.</li><li>Preview all available settings. Each step from your current setting costs one of four gate moves for the entire season. Holding is free. Moves are spent only when you receive a flock.</li><li>Each habitat shelters up to its available spaces. Surplus arrivals continue onward. Completed watches save automatically in this browser.</li></ol>');
$('history').onclick=()=>{
  const rows=game.log.map((r,i)=>'<tr><td><button class="watch-link" data-review="'+i+'" aria-label="Review watch '+(i+1)+'">'+String(i+1).padStart(2,'0')+' →</button></td><td>'+TIDES[r.tide]+'</td><td>'+GATES[r.gate]+'</td><td>'+sum(r.sheltered)+' / '+sum(r.arrivals)+'</td></tr>').join('');
  showDialog('<h2>Season log</h2><table><thead><tr><th>Watch</th><th>Tide</th><th>Gate</th><th>Sheltered</th></tr></thead><tbody>'+rows+'</tbody></table>');
  document.querySelectorAll('[data-review]').forEach(b=>b.onclick=()=>watchReview(Number(b.dataset.review)));
};
$('new').onclick=()=>{
  const random=new Uint32Array(1);crypto.getRandomValues(random);
  showDialog('<h2>Start a season</h2><p>Choose a seed to replay the same eight flocks and tides. Starting replaces the current season on this device.</p><form id="new-form"><label>Season seed (0–999999)<input id="chosen-seed" required type="number" min="0" max="999999" step="1" value="'+random[0]%1000000+'"></label><button class="primary">Start season <span>→</span></button></form>');
  $('new-form').onsubmit=e=>{e.preventDefault();const s=$('chosen-seed').valueAsNumber;record(begin(s),'New season started.');};
};
$('replay').onclick=async()=>{await record(begin(game.seed),'Same seed, same flocks. A new passage begins.');$('commit').focus();};
$('close').onclick=()=>$('dialog').close();
render();
