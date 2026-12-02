import {cast,defaults,geometries,inspectContact} from './engine.mjs';
import {makePair,makePlate,pairRecipe,palettes,recipe,readEdition} from './plate.mjs';
const $=id=>document.getElementById(id);
let s={...defaults}, rays=cast(s), frame=s.depth, timer=null, revision=0;
let held=null;
const note = message=>{ $('status').textContent=message; };
function stop() {
  clearInterval(timer);
  timer=null;
}
function render(){
  const inspect=$('inspect').checked;
  $('plate').innerHTML=makePlate(s,frame,rays,{inspect});
  $('inspection').hidden=!inspect;
  if(inspect) {
    const info=inspectContact(rays[4],frame);
    let text='Move past contact zero to inspect the center ray.';
    if(info.kind==='reflection'){
      text='Center ray · contact '+info.index+' · edge '+(info.edge+1)+'. ';
      text+=info.returnTo?'Outgoing state matches contact '+info.returnTo.index+' within 10⁻⁸ ('+info.returnTo.span+' contacts apart).':'No earlier outgoing state matches within 10⁻⁸ in this trace.';
    }else if(info.kind!=='empty') text='Center ray stopped at contact '+info.index+' ('+info.kind+').';
    $('inspection').textContent=text;
  }
  $('mount').classList.toggle('paired',Boolean(held));
  $('held-leaf').hidden=!held;
  $('working-label').hidden=!held;
  $('pair-info').hidden=!held;
  $('solo').setAttribute('aria-pressed',String(!held));
  $('pair').setAttribute('aria-pressed',String(Boolean(held)));
  $('export').firstElementChild.textContent=held?'Pull SVG pair':'Pull SVG print';
  if(held){
    const a=held.settings;
    $('working-caption').textContent=s.angle+'° / '+frame+' contacts';
    $('held-caption').textContent=a.angle+'° / '+held.steps+' contacts';
    const changed=[];
    if(a.geometry!==s.geometry) changed.push(geometries[a.geometry].label+' → '+geometries[s.geometry].label);
    if(a.angle!==s.angle) changed.push(a.angle+'° → '+s.angle+'°');
    if(a.seed!==s.seed) changed.push('seed '+a.seed+' → '+s.seed);
    if(held.steps!==frame || a.depth!==s.depth) changed.push('trace '+held.steps+'/'+a.depth+' → '+frame+'/'+s.depth);
    if(a.ink!==s.ink) changed.push(palettes[a.ink].name+' → '+palettes[s.ink].name);
    $('difference').textContent=changed.length?'A to B · '+changed.join(' · '):'Both impressions share every setting.';
  }
  $('frame').max=s.depth;
  $('frame').value=frame;
  $('frame-value').textContent=frame+' / '+s.depth;
  $('play').textContent=timer?'Ⅱ  Pause trace':frame===s.depth?'↻  Replay trace':'▷  Play trace';
  $('play').setAttribute('aria-pressed',String(Boolean(timer)));
}
function sync(resetSeed=false){
  $('angle').value=s.angle;
  $('angle-value').textContent=s.angle+'°';
  $('depth').value=s.depth;
  $('depth-value').textContent=s.depth;
  if(resetSeed) $('seed').value=s.seed;
  updateValidity();
  for(const b of document.querySelectorAll('[data-geometry]')) b.setAttribute('aria-pressed',b.dataset.geometry===s.geometry);
  for(const b of document.querySelectorAll('[data-ink]')) {
    b.setAttribute('aria-pressed',b.dataset.ink===s.ink);
    b.style.setProperty('--swatch',palettes[b.dataset.ink].field);
  }
  $('ink-name').textContent=palettes[s.ink].name;
  render();
}
function edit(values,resetSeed=false){
  ++revision;
  stop();
  const finished=frame===s.depth;
  s={...s,...values};
  rays=cast(s);
  frame=finished?s.depth:Math.min(frame,s.depth);
  note('');
  sync(resetSeed);
}
for(const b of document.querySelectorAll('[data-geometry]')) b.onclick=()=>edit({geometry:b.dataset.geometry});
for(const b of document.querySelectorAll('[data-ink]')) b.onclick=()=>edit({ink:b.dataset.ink});
for(const k of ['angle','depth']) $(k).oninput=()=>edit({[k]:Number($(k).value)});
function validSeed(){
  const value=$('seed').value;
  return /^\d+$/.test(value) && Number(value)<=4294967295;
}
function updateValidity(){
  const valid=validSeed();
  $('seed').setAttribute('aria-invalid',String(!valid));
  $('seed-error').textContent=valid?'':'Enter a whole number from 0 to 4294967295 to save this print.';
  for(const id of ['export','save','pair','swap']) $(id).disabled=!valid;
  return valid;
}
$('seed').oninput=()=>{
  ++revision;
  if(updateValidity()) edit({seed:Number($('seed').value)});
  else {stop();render();note('');}
};
$('seed').onchange=()=>{
  if(validSeed()) $('seed').value=s.seed;
};
$('seed').onkeydown=e=>{if(e.key==='Enter') $('seed').blur();};
$('reroll').onclick=()=>edit({seed:crypto.getRandomValues(new Uint32Array(1))[0]},true);
$('frame').oninput=()=>{++revision;stop();frame=Number($('frame').value);note('');render();};
$('play').onclick=()=>{
  ++revision;
  if(timer){stop();render();return;}
  if(frame===s.depth) frame=0;
  note('');
  timer=setInterval(()=>{
    frame++;
    if(frame>=s.depth) stop();
    render();
  },165);
  render();
};
function hold(value){
  held=value;
  $('held-plate').innerHTML=value?makePlate(value.settings,value.steps,cast(value.settings),{prefix:'held',includeRecipe:false}):'';
}
$('pair').onclick=()=>{
  if(held || !updateValidity()) return;
  hold(recipe(s,frame));
  edit({angle:s.angle+(s.angle<=174?5:-5)});
};
$('solo').onclick=()=>{
  if(!held) return;
  ++revision;hold(null);render();note('Working impression kept.');
};
$('swap').onclick=()=>{
  if(!held || !updateValidity()) return;
  const former=held;
  hold(recipe(s,frame));
  ++revision;stop();s=former.settings;frame=former.steps;rays=cast(s);sync(true);note('');
};
$('inspect').onchange=()=>render();
function download(data,mime,ext){
  const a=document.createElement('a');
  const url=URL.createObjectURL(new Blob([data],{type:mime}));
  a.href=url;
  a.download='mirror-folio-'+(held?'pair-':'')+s.geometry+'-'+s.seed+'-'+frame+'.'+ext;
  a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
  note(ext==='svg'?'SVG print pulled at contact '+frame+'.':'Settings saved at contact '+frame+'.');
}
$('export').onclick=()=>{if(!updateValidity())return;stop();render();const current=recipe(s,frame);download(held?makePair(held,current):makePlate(s,frame,rays),'image/svg+xml','svg');};
$('save').onclick=()=>{if(!updateValidity())return;stop();render();const current=recipe(s,frame);download(JSON.stringify(held?pairRecipe(held,current):current,null,2),'application/json','json');};
$('open').onclick=()=>$('file').click();
$('file').onchange=async()=>{
  const file=$('file').files[0]; if(!file) return;
  const token=++revision;
  try{
    if(file.size>4000000) throw new Error('This file exceeds the 4 MB print limit.');
    const raw=await file.text();
    let obj;
    if(raw.trimStart().startsWith('<')){
      const doc=new DOMParser().parseFromString(raw,'image/svg+xml');
      const data=doc.querySelector('metadata#mirror-folio-recipe');
      if(doc.documentElement.localName!=='svg' || !data) throw new Error('Choose an SVG saved by Mirror Folio.');
      obj=JSON.parse(data.textContent);
    }else obj=JSON.parse(raw);
    const restored=readEdition(obj);
    if(token!==revision)return;
    stop();hold(restored.held);s=restored.working.settings;frame=restored.working.steps;rays=cast(s);sync(true);note('Print reopened at contact '+frame+'.');
  }catch(e){if(token===revision) note(e instanceof SyntaxError?'The file could not be read. Choose a Mirror Folio SVG or JSON.':e.message);}
  finally{$('file').value='';}
};
$('notes').onclick=()=>$('dialog').showModal();
$('close').onclick=()=>$('dialog').close();
sync(true);
