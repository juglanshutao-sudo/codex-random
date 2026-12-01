import {begin,act,routes,actions,places,forecast,capacity,load,score,scoring,record,restore,limit} from './engine.mjs';
import {drawMap} from './map.mjs';
import {readRecords,sameRoute} from './ranking.mjs';

const $=id=>document.getElementById(id);
const key='cairn-courier-journey-v1';
let state=begin(), startup='';
try {
  const raw=localStorage.getItem(key);
  if(raw) state=restore(JSON.parse(raw));
} catch {startup='The saved journey could not be opened. A new mail run is ready.';}
function save() {
  try {localStorage.setItem(key,JSON.stringify(record(state)));return '';}
  catch {return ' Browser storage is unavailable. Export the log to keep this journey.';}
}
const windMarks={Westerly:'→',Easterly:'←',Still:'○',Squall:'≋'};
function routeLabel(run) {
  return run.history.map(a=>a==='camp'?'Camp':a==='deliver'?'Deliver':places[a.slice(5)].name).join(' → ');
}
function comparison(ranked) {
  if(!ranked.length)return '';
  const best=ranked[0],bestPoints=score(best),currentPoints=score(state);
  if(state.status==='walking') return '<p class="target">Seed best · '+bestPoints+' points at watch '+best.turn+'</p>';
  const other=ranked.find(run=>!sameRoute(run,state));
  let body='<p>First completed route on this seed.</p>';
  if(other) {
    const delta=currentPoints-score(other);
    const heading=sameRoute(best,state)?'Other record':'Seed best';
    const difference=delta>0?'+'+delta:String(delta);
    const rows=[['Points',currentPoints,score(other)],['Watch',state.turn,other.turn],['Stamina',state.energy,other.energy]];
    const cells=rows.map(([label,now,then])=>'<tr><th scope="row">'+label+'</th><td>'+now+'</td><td>'+then+'</td></tr>').join('');
    body='<p>'+difference+(Math.abs(delta)===1?' point':' points')+' compared with '+heading.toLowerCase()+'.</p><table><thead><tr><th></th><th>This run</th><th>'+heading+'</th></tr></thead><tbody>'+cells+'</tbody></table>';
    const route=routeLabel(other);
    body+='<details><summary>Compare action order</summary><p>'+heading+' · '+route+'</p><p>This run · '+routeLabel(state)+'</p></details>';
  }
  return '<section class="comparison"><h3>Seed best · '+bestPoints+' points</h3><small>'+state.seed+'</small>'+body+'</section>';
}
const outcome={won:['Mail aboard','The packet sails with all three letters delivered.'],late:['The packet has sailed','The sailing deadline passed before all the mail arrived.'],stranded:['Stranded on the trail','Your stamina ran out before reaching the next station.']};
function actionButton(action,cls,title,sub,end='') {
  return '<button class="'+cls+'" data-action="'+action+'"><span><b>'+title+'</b><small>'+sub+'</small></span><span class="metric">'+end+'</span></button>';
}
function render(message='') {
  let storage;
  try {storage=localStorage;} catch { /* Some browser privacy modes disable storage. */ }
  const ranked=readRecords(state.seed,state,storage);
  const sealed=state.receipts.length,here=places[state.place],active=state.status==='walking';
  $('watch').textContent=state.turn+' / '+limit;
  $('locationlabel').textContent=active?'Current station':'Last station';
  $('place').textContent=here.name;$('desc').textContent=here.detail;
  $('energy').textContent=state.energy+' / '+capacity;$('pack').textContent=load(state)+' kg';$('food').textContent=state.rations;
  document.querySelector('.forecast').hidden=!active;
  $('winds').innerHTML=active ? [0,1,2].map(n=>{
    const wind=forecast(state.seed,state.turn+n);
    return '<div class="wind"><em aria-hidden="true">'+windMarks[wind]+'</em><small>'+(n===0?'NOW':'WATCH '+(state.turn+n))+'</small><strong>'+wind+'</strong></div>';
  }).join('') : '';
  if(active){
    const choices=actions(state);
    const delivery=choices.includes('deliver')?actionButton('deliver','deliver','Deliver letter at '+here.name,'1 watch · unload '+[3,2,1][state.targets.indexOf(state.place)]+' kg','✉'):'';
    const paths=routes(state).map(r=>{
      const isMail=state.targets.includes(r.to)&&!state.receipts.includes(r.to);
      const risk=r.cost>state.energy;
      return actionButton('walk:'+r.to,'trail'+(risk?' risk':''),places[r.to].name,(r.type==='glen'?'Sheltered glen':'Exposed ridge')+(isMail?' · mail stop':''),risk?'Will strand you':'−'+r.cost+' stamina<br>'+r.time+' '+(r.time===1?'watch':'watches'));
    }).join('');
    const camp=choices.includes('camp')?actionButton('camp','camp','Make camp','1 ration · 1 watch','+'+Math.min(6,capacity-state.energy)+' stamina'):'';
    $('gameplay').innerHTML=delivery+'<h3>Choose your trail</h3>'+paths+camp+comparison(ranked);
  } else {
    const [title,description]=outcome[state.status];
    const pts=scoring(state);
    const components=[['Receipts · '+sealed+' × 100',pts.receipts],['Packet caught',pts.finish],['Unused watches × 5',pts.time],['Remaining stamina',pts.stamina]];
    const breakdown=components.map(([label,value])=>'<div><dt>'+label+'</dt><dd>'+value+'</dd></div>').join('');
    $('gameplay').innerHTML='<div class="end"><h3>'+title+'</h3><p>'+description+'</p><dl class="scoring">'+breakdown+'</dl><b>'+score(state)+' points · '+sealed+'/3 delivered</b></div>'+comparison(ranked)+'<button id="replay" class="new-btn">Replay this seed ↻</button>';
    $('replay').onclick=()=>restart(state.seed);
  }
  $('progress').textContent=sealed+'/3';
  $('manifest').innerHTML=state.targets.map((id,i)=>'<li class="mailrow"><b>'+places[id].name+'</b><span>'+(state.receipts.includes(id)?'✓ Delivered':[3,2,1][i]+' kg · onboard')+'</span></li>').join('');
  const rows=[...state.log].reverse();
  $('log').innerHTML=rows.length?rows.map(r=>'<li><b>W'+r.watch+'</b> · '+r.note+'</li>').join(''):'<li>W0 · Collected the mail at Alder Post.</li>';
  $('notice').textContent=message || state.log.at(-1)?.note || '';
  drawMap($('map'),state);
}
function restart(seed){
  state=begin(seed);modal.close();render('Departed with three letters.'+save());
}
$('gameplay').addEventListener('click',e=>{
  const btn=e.target.closest('[data-action]');
  if(!btn)return;
  state=act(state,btn.dataset.action);
  render(state.log.at(-1).note+save());
  const first=$('gameplay').querySelector('button');
  first?.focus({preventScroll:true});
});
const modal=$('modal');
function show(body) {
  $('modalbody').innerHTML=body;modal.showModal();
}
$('close').onclick=()=>modal.close();
$('guide').onclick=()=>show('<h2>Field guide</h2><ol><li>Carry three letters to the dark diamonds on the map. At each address, choose <b>Deliver letter</b>. Finish at Skerry Pier by watch 15.</li><li>Glens cost two watches but shelter you from wind. Ridges cost one. East–west tailwinds save one stamina, headwinds cost two extra and squalls cost three extra. North–south crossings receive only the squall penalty.</li><li>Every started 3 kg adds one stamina per trail. Each delivery takes one watch and lightens the pack. With zero stamina you can still deliver or camp.</li><li>Each of your two rations can restore up to six stamina in one watch. Walking a trail above your available stamina ends the run.</li><li>Each receipt earns 100 points. Finish in time for 50 more, five per unused watch and one per remaining stamina.</li></ol>');
$('journeys').onclick=()=>{
  show('<h2>Journeys</h2><p>Current seed <b>'+state.seed+'</b>. Each seed fixes the addresses and every wind forecast.</p><form id="seedform"><label>Start a new run with a seed<input id="seedinput" value="'+state.seed+'" maxlength="24" required pattern="[A-Za-z0-9\\-]{1,24}"></label><button class="new-btn">Start from Alder Post</button></form><p>Starting or importing replaces the current run. Export the log first to keep a copy.</p><label>Restore an exported journey<input id="importfile" type="file" accept=".json,application/json"></label><p class="dnote" role="status" id="filemsg"></p>');
  $('seedform').onsubmit=e=>{e.preventDefault();try{restart($('seedinput').value.trim());}catch(error){$('filemsg').textContent=error.message;}};
  $('importfile').onchange=async e=>{
    try {
      const file=e.target.files[0];if(!file)return;
      if(file.size>60000)throw Error('The journey file is too large.');
      const next=restore(JSON.parse(await file.text()));
      state=next;modal.close();render('Journey restored.'+save());
    } catch { $('filemsg').textContent='This file does not contain a valid Cairn Courier journey.'; }
  };
};
$('export').onclick=()=>{
  const blob=new Blob([JSON.stringify(record(state),null,2)+'\n'],{type:'application/json'});
  const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='cairn-'+state.seed.toLowerCase()+'.json';a.click();
  setTimeout(()=>URL.revokeObjectURL(url),2000);
};
render(startup);
new ResizeObserver(()=>drawMap($('map'),state)).observe($('map').parentElement);
