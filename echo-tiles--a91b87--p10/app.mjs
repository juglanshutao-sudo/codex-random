import {CHARTS,DIRECTIONS,act,start,coord} from './engine.mjs';

import {playEcho,silence} from './audio.mjs';

const $=id=>document.getElementById(id);
const key='echo-tiles:expeditions:1';
const dirNames={N:'North',E:'East',S:'South',W:'West'};
const arrows={N:'↑',E:'→',S:'↓',W:'←'};
const pad=n=>String(n).padStart(2,'0');
let store={current:0,chapters:{}};
try {
  const saved=JSON.parse(localStorage.getItem(key));
  if(saved && Number.isInteger(saved.current) && CHARTS[saved.current] &&
      saved.chapters && typeof saved.chapters==='object' && !Array.isArray(saved.chapters)) store=saved;
} catch { /* Storage may be unavailable. The in-memory game still runs. */ }
let chart,state,record;

function save() {
  try { localStorage.setItem(key,JSON.stringify(store)); } catch { /* In-memory fallback. */ }
}
function newRecord(exclude) {
  const options=chart.launches.filter(id=>id!==exclude);
  return {launch:options[Math.floor(Math.random()*options.length)],actions:[]};
}
function openChapter(index,fresh=false) {
  silence();
  store.current=index; chart=CHARTS[index];
  const prior=store.chapters[index];
  record=prior;
  const valid=prior && chart.launches.includes(prior.launch) && Array.isArray(prior.actions) &&
    prior.actions.length<=chart.energy && prior.actions.every(a=>[...DIRECTIONS,'pulse'].includes(a));
  if(fresh || !valid) record=newRecord(prior?.launch);
  state=start(chart,record.launch);
  for(const a of record.actions) state=act(chart,state,a);
  record.actions=state.log.map(line=>line.action);
  store.chapters[index]=record;
  save(); render();
}
function play(action) {
  const next=act(chart,state,action);
  if(next===state) return;
  state=next; record.actions.push(action); save();render();
  if(action==='pulse' && store.sound===true) {
    playEcho(state.reading.distances).catch(()=>{store.sound=false;save();render();});
  }
}
function button(text,fn,attrs={}) {
  const b=document.createElement('button');
  b.textContent=text; b.onclick=fn;
  for(const [key,value] of Object.entries(attrs)) b.setAttribute(key,value);
  return b;
}
CHARTS.forEach((c,i)=>{
  const b=button(c.title,()=>openChapter(i),{class:'chapter'});
  const small=document.createElement('span');
  small.className='chapno';small.textContent='CH. '+pad(i+1);
  b.prepend(small);$('chapters').append(b);
});
for(const dir of ['N','W','S','E']) $('pad').append(button(arrows[dir],()=>play(dir),
  {'aria-label':'Move '+dirNames[dir].toLowerCase(),'data-dir':dir,title:dirNames[dir]}));

function mapSVG() {
  const u=24, offsetX=17, offsetY=16;
  const width=chart.cols*u+offsetX+2, height=chart.rows.length*u+offsetY+2;
  const parts=[`<svg role="img" aria-labelledby="maptitle mapdesc" viewBox="0 0 ${width} ${height}">
    <title id="maptitle">${chart.title} floor plan</title><desc id="mapdesc">Possible locations: ${state.candidates.map(id=>coord(chart,id)).join(', ')}. Exit at ${coord(chart,chart.exit)}. Text map in field guide.</desc>
    <defs><pattern id="rock" width="7" height="7" patternUnits="userSpaceOnUse"><rect width="7" height="7" fill="#31483d"/><path d="M-2 2l4-4M0 7l7-7M5 9l4-4" stroke="#4c5f50" stroke-width=".7"/></pattern></defs>`];
  for(let x=0;x<chart.cols;x++) parts.push(`<text x="${offsetX+(x+.5)*u}" y="10" text-anchor="middle" font-family="monospace" font-size="10" fill="#4b6051">${String.fromCharCode(65+x)}</text>`);
  for(let y=0;y<chart.rows.length;y++) parts.push(`<text x="6" y="${offsetY+(y+.5)*u+3}" text-anchor="middle" font-family="monospace" font-size="10" fill="#4b6051">${y+1}</text>`);
  for(let id=0;id<chart.cells.length;id++) {
    const x=offsetX+id%chart.cols*u,y=offsetY+Math.floor(id/chart.cols)*u, cx=x+u/2,cy=y+u/2;
    if(chart.cells[id]==='#') parts.push(`<rect x="${x}" y="${y}" width="24.1" height="24.1" fill="url(#rock)"/>`);
    else if(id===chart.exit) parts.push(`<rect x="${x}" y="${y}" width="24" height="24" fill="#ae4a30"/><path d="M${cx-5} ${cy-5}l10 10m0-10l-10 10" stroke="#fff2d1" stroke-width="2.5"/>`);
    else parts.push(`<rect x="${x}" y="${y}" width="24" height="24" fill="#e3e7d3" stroke="#aab8a3" stroke-width=".85"/>`);
    if(state.candidates.includes(id) && id!==chart.exit) {
      parts.push(`<circle cx="${cx}" cy="${cy}" r="5" stroke="#304f3f" fill="#718c77" stroke-width="1.4"/>`);
      if(state.candidates.length===1 || (state.status==='lost' && state.pos===id)) parts.push(`<circle cx="${cx}" cy="${cy}" r="9" fill="none" stroke="#38503e" stroke-width="1.5"/>`);
    }
  }
  parts.push('</svg>');
  $('map').innerHTML=parts.join('');
}
function render() {
  const index=store.current;
  [...$('chapters').children].forEach((b,i)=>b.setAttribute('aria-current',String(i===index)));
  $('audio').setAttribute('aria-pressed',String(store.sound===true));
  $('audio').textContent=store.sound===true?'Sound on':'Sound off';
  $('sheet').textContent='CHART '+pad(index+1)+' / '+chart.subtitle.toUpperCase();
  $('title').textContent=chart.title;
  const n=state.candidates.length;
  $('count').textContent=n+(n===1?' possible location':' possible locations');
  $('mapstatus').textContent='Exit · '+coord(chart,chart.exit);
  $('energy').textContent=pad(state.energy);$('pulses').textContent=pad(state.pulses);
  $('readingAt').textContent=state.reading?'Turn '+pad(state.reading.at):'Unscanned';
  $('readings').innerHTML=DIRECTIONS.map((d,i)=>`<div><label>${d}</label><strong>${state.reading?.distances[i]??'—'}</strong></div>`).join('');
  $('pulse').disabled=state.status!=='active' || !state.pulses;
  [...$('pad').children].forEach(b=>b.disabled=state.status!=='active');
  const last=state.log.at(-1);
  let message='Send a pulse to narrow your possible locations.';
  if(last) message=last.action==='pulse'?`Pulse returned. ${n===1?'Position fixed at '+coord(chart,state.pos):n+' locations match'}.`:
    `${dirNames[last.action]} · ${last.detail}. ${n===1?'Position '+coord(chart,state.pos):n+' possibilities'}.`;
  if(state.status==='won') message='Exit reached at '+coord(chart,state.pos)+' in '+state.log.length+' turns.';
  if(state.status==='lost') message='Out of turns. Your position was '+coord(chart,state.pos)+'.';
  $('feedback').textContent=message;
  const terminal=state.status!=='active';
  $('costs').hidden=!terminal;
  if(terminal) {
    const bumps=state.log.filter(entry=>entry.detail==='Wall contact').length;
    const scans=chart.pulses-state.pulses;
    const walked=state.log.length-bumps-scans;
    $('costs').textContent=[walked+' walked',scans+(scans===1?' pulse':' pulses'),
      bumps+(bumps===1?' wall contact':' wall contacts')].join(' · ');
  } else $('costs').textContent='';
  $('advance').hidden=!terminal;
  $('advance').textContent=state.status==='won' && index<2?'Open next chamber →':'Launch again ↻';
  $('advance').onclick=()=>state.status==='won' && index<2?openChapter(index+1):openChapter(index,true);
  const logs=state.log.map((entry,i)=>[pad(i+1),entry.action==='pulse'?'Pulse sent':'Move '+dirNames[entry.action],
    entry.action==='pulse'?'N / E / S / W　'+entry.detail:entry.detail,entry.count]);
  logs.unshift(['00','Launch',chart.subtitle,chart.launches.length]);
  $('log').innerHTML=logs.reverse().map(([turn,action,detail,count])=>`<li><span>TURN ${turn}</span><b>${action}</b><span>${detail}</span><small>${count} possible</small></li>`).join('');
  $('textmap').textContent='  '+Array.from({length:chart.cols},(_,i)=>String.fromCharCode(65+i)).join('')+'\n'+chart.rows.map((row,y)=>String(y+1).padEnd(2)+[...row].map((cell,x)=>cell==='X'?'X':state.candidates.includes(y*chart.cols+x)?'?':cell).join('')).join('\n');
  mapSVG();
}
$('audio').onclick=()=>{
  store.sound=store.sound!==true;
  if(!store.sound) silence();
  save();render();
};
$('pulse').onclick=()=>play('pulse');
$('help').onclick=()=>$('guide').showModal();
document.querySelectorAll('.close').forEach(b=>b.onclick=()=>$('guide').close());
$('restart').onclick=()=>{ if(state.status==='active' && state.log.length) $('confirm').showModal();else openChapter(store.current,true); };
$('cancel').onclick=()=>$('confirm').close();
$('replace').onclick=()=>{$('confirm').close();openChapter(store.current,true);};
window.addEventListener('keydown',e=>{
  if(e.repeat || e.altKey || e.ctrlKey || e.metaKey || document.querySelector('dialog[open]')) return;
  const action={ArrowUp:'N',ArrowRight:'E',ArrowDown:'S',ArrowLeft:'W',p:'pulse',P:'pulse'}[e.key];
  if(action) {e.preventDefault();play(action);}
});
openChapter(store.current);
