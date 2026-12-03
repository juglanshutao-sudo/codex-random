import {validate,clefs,events,layout,parseGroups} from './core.mjs';
import {engrave} from './engrave.mjs';
import {sound} from './audio.mjs';
import {toGabc,fromGabc} from './gabc.mjs';
const $=id=>document.getElementById(id);
let score, selected=0, plan, ctx, playing, lastWidth, fileTurn=0;
const storeKey='custos-desk:v1';
const measure=document.createElement('canvas').getContext('2d');
measure.font='20px Georgia, serif';
const titleMeasure=document.createElement('canvas').getContext('2d');
titleMeasure.font='25px Georgia, serif';
function message(s, bad=false){ $('status').textContent=s; $('status').classList.toggle('bad',bad); }
function persist(msg){
  try { localStorage.setItem(storeKey,JSON.stringify(score)); message(msg); }
  catch { message(msg+' · Browser storage unavailable. Save JSON.'); }
}
function option(value,text){return new Option(text,value);}
for(const c of clefs){ $('opening').add(option(c,c)); $('clef').add(option(c,c)); }
$('clef').add(option('','Inherit'),0);
function paint(){
  if(!score) return;
  lastWidth=$('draw').clientWidth;
  const width=score.width || Math.min(960, Math.max(200,lastWidth));
  plan=layout(score,width,t=>measure.measureText(t).width+2);
  $('draw').innerHTML=engrave(score,plan,true,selected);
  const warning=plan.errors.map(e=>'Syllable '+(e.index+1)+' needs '+e.needed+' units.').join(' ');
  $('layoutError').textContent=warning ? warning+' Expand the line to export.' : '';
  $('svg').disabled=!!warning; $('gabc').disabled=!!warning;
  $('lineCount').textContent=plan.lines.length+' '+(plan.lines.length===1?'line':'lines')+' · '+width+' units';
  $('title').textContent=score.title;
  $('counts').textContent=score.syllables.length+' syllables · '+events(score).length+' pitched notes';
  $('draw').querySelector('svg').style.minWidth=warning?'100%':'';
}
function fields(){
  const v=score.syllables[selected];
  $('counter').textContent=String(selected+1).padStart(2,'0')+' / '+String(score.syllables.length).padStart(2,'0');
  $('selectedText').textContent=v.text; $('lyric').value=v.text;
  $('notes').value=v.groups.map(g=>g.join('-')).join(' '); $('clef').value=v.clef; $('newline').checked=v.breakBefore;
  $('prev').disabled=!selected; $('next').disabled=selected===score.syllables.length-1;
  $('remove').disabled=score.syllables.length===1;
  $('scoreTitle').value=score.title; $('opening').value=score.clef;
  if(![...$('width').options].some(o=>o.value===String(score.width))) $('width').add(option(String(score.width),score.width+' units'));
  $('width').value=score.width;
  const list=$('events').querySelector('ol');
  list.replaceChildren(...events(score).map(e=>{
    const li=document.createElement('li');li.textContent=score.syllables[e.si].text+' · '+e.pitch;return li;
  }));
}
function render(){paint();fields();}
function draft(){
  return {text:$('lyric').value.trim(),groups:parseGroups($('notes').value),clef:$('clef').value,breakBefore:$('newline').checked};
}
function takeDraft(){
  try {
    const d=draft();
    if(JSON.stringify(d)===JSON.stringify(score.syllables[selected])) return true;
    let next=structuredClone(score); next.syllables[selected]=d;validate(next);
    score=next; persist('Syllable updated.');
    return true;
  }catch(e){message(e.message,true);$('notes').focus();return false;}
}
function stop(redraw=true){
  if(playing){
    cancelAnimationFrame(playing.frame);
    for(const o of playing.voices){try{o.stop();}catch{}}
    playing=null;
  }
  $('play').textContent='▶  Rehearse';
  if(redraw)paint();
}
function select(i,focus=false){
  if(!takeDraft())return;
  stop(false);selected=i;render();
  if(focus)$('draw').querySelector('[data-cell="'+i+'"]').focus();
}
$('draw').addEventListener('click',e=>{const g=e.target.closest('[data-cell]');if(g)select(+g.dataset.cell);});
$('draw').addEventListener('keydown',e=>{
  const g=e.target.closest('[data-cell]');if(!g)return;
  const i=+g.dataset.cell;
  if(['Enter',' '].includes(e.key)){e.preventDefault();select(i);$('lyric').focus();}
  else if(['ArrowRight','ArrowLeft'].includes(e.key)){e.preventDefault();select(Math.max(0,Math.min(score.syllables.length-1,i+(e.key==='ArrowRight'?1:-1))),true);}
});
$('prev').onclick=()=>select(selected-1);$('next').onclick=()=>select(selected+1);
$('editor').onsubmit=e=>{e.preventDefault();if(takeDraft()){stop(false);render();message('Syllable applied.');}};
$('add').onclick=()=>{
  if(!takeDraft())return;
  if(score.syllables.length>=128){message('Limit of 128 syllables reached.',true);return;}
  stop(false);score.syllables.splice(++selected,0,{text:'la',groups:[['C4']],clef:'',breakBefore:false});render();persist('Added syllable.');$('lyric').select();
};
$('remove').onclick=()=>{
  if(score.syllables.length<2)return;
  stop(false);score.syllables.splice(selected,1);selected=Math.min(selected,score.syllables.length-1);render();persist('Syllable removed.');
};
for(const [id,key] of [['width','width'],['opening','clef'],['scoreTitle','title']]){
  $(id).onchange=()=>{
    if(!takeDraft()){$(id).value=score[key];return;}
    const next={...score,[key]:key==='width'?+$(id).value:$(id).value.trim()};
    try{validate(next);score=next;stop(false);render();persist('Page setup saved.');}
    catch(e){message(e.message,true);fields();}
  };
}
$('play').onclick=async()=>{
  if(playing){stop();message('Rehearsal stopped.');return;}
  if(!takeDraft())return;render();
  const playback={voices:[],frame:0};playing=playback;
  try{
    ctx ||= new AudioContext();await ctx.resume();
    if(playing!==playback)return;
    const notes=events(score), beat=60/+$('tempo').value, start=ctx.currentTime+.05;
    playback.voices=notes.map((e,i)=>sound(ctx,e,start+i*beat,beat));
    $('play').textContent='■  Stop';let prev=-1;
    const tick=()=>{
      if(playing!==playback)return;
      const i=Math.floor((ctx.currentTime-start)/beat);
      if(i>=notes.length){stop();message('Rehearsal complete.');return;}
      if(i>=0 && i!==prev){
        const e=notes[i];prev=i;
        for(const h of $('draw').querySelectorAll('[data-halo]')) h.setAttribute('fill',+h.dataset.halo===e.si?'#dbe8df':'transparent');
        for(const p of $('draw').querySelectorAll('[data-tone]')) p.setAttribute('fill','#242621');
        $('draw').querySelector('[data-tone="'+[e.si,e.gi,e.ni].join('-')+'"]').setAttribute('fill','#197259');
        message('Playing '+(i+1)+' / '+notes.length+' · '+score.syllables[e.si].text+' · '+e.pitch);
      }
      playback.frame=requestAnimationFrame(tick);
    };tick();
  }catch(e){stop();message('Audio could not start. '+e.message,true);}
};
$('tempo').onchange=()=>{if(playing){stop();message('Tempo changed. Rehearse to start again.');}};
function download(type,ext,data){
  const url=URL.createObjectURL(new Blob([data],{type})), a=document.createElement('a');
  a.href=url;a.download=(score.title.replace(/[^\p{L}\p{N} _-]/gu,'').trim()||'exercise')+'.'+ext;
  a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
$('save').onclick=()=>{if(takeDraft()){stop(false);render();download('application/json','json',JSON.stringify(score,null,2));message('Editable score saved.');}};
$('svg').onclick=()=>{if(takeDraft()){stop(false);render();if(!plan.errors.length){download('image/svg+xml','svg',engrave(score,plan,false,-1,t=>titleMeasure.measureText(t).width));message('Print score exported.');}}};
$('gabc').onclick=()=>{
  if(!takeDraft())return;
  stop(false);render();
  try {
    const source=toGabc(score,plan);
    download('text/plain;charset=utf-8','gabc',source);
    message('GABC exported with the current line breaks.');
  }catch(e){message(e.message,true);}
};
$('file').onchange=async e=>{
  const f=e.target.files[0];if(!f)return;const turn=++fileTurn;
  try{
    if(f.size>256000)throw Error('File exceeds 256 KB.');
    const source=await f.text();
    const next=/\.gabc$/i.test(f.name)?fromGabc(source):validate(JSON.parse(source));
    if(turn!==fileTurn)return;
    stop(false);score=next;selected=0;render();persist('Opened score.');
  }catch(e){if(turn===fileTurn)message('Import failed. '+e.message,true);}
  finally{$('file').value='';}
};
try {
  let saved, recovered=false;
  try { const raw=localStorage.getItem(storeKey);if(raw)saved=validate(JSON.parse(raw)); } catch{recovered=true;}
  score=saved || validate(await (await fetch('./examples/morning.json')).json());
  render(); message(saved?'Restored local score.':recovered?'Opened exercise. Saved data could not be read.':'Original exercise loaded.');
  new ResizeObserver(()=>{if(lastWidth!==$('draw').clientWidth){if(playing)stop(false);paint();}}).observe($('draw'));
} catch(e){message('Could not open the exercise. Serve this folder over HTTP. '+e.message,true);}
