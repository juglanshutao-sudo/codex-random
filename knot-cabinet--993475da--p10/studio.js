"use strict";
const G=globalThis.KnotGeometry,P=globalThis.KnotPrint;
const state={...P.defaults};
const $=id=>document.getElementById(id);
const presets=P.presets;
let live, frozen, drag, pending=0, inspecting=false, crossing=0;
const stage=$("stage");
for(const [i,s] of G.specs.entries()) {
  const b=document.createElement('button');
  b.className="specimen"; b.dataset.specimen=s.id; b.setAttribute('aria-label',s.name);
  b.innerHTML=P.thumbnail(s)+'<span>'+s.name+'<small class="spec-no">'+s.mark+'</small></span>';
  b.onclick=()=>{state.specimen=s.id;draw();}; $("specimens").append(b);
}
for(const [key,ink] of Object.entries(P.inks)) {
  const b=document.createElement('button');
  b.className='swatch'; b.dataset.ink=key; b.title=ink.name; b.setAttribute('aria-label',ink.name);
  b.style.setProperty('--field',ink.bg); b.style.setProperty('--fiber',ink.glint);
  b.onclick=()=>{state.ink=key;draw();}; $("inks").append(b);
}
function draw() {
  if(pending) cancelAnimationFrame(pending);
  pending=0;
  live=P.render(state); stage.innerHTML=live.artwork;
  $("angles").value='AZ '+state.azimuth+'°  /  TILT '+state.tilt+'°';
  $("gapval").value=(state.gap*.3).toFixed(1)+' mm';
  const fitted=live.fit.scale<.999;
  $("fit-note").hidden=!fitted;
  $("fit-note").textContent=fitted?'Fitted to this view: '+(live.fit.gap*.3).toFixed(2)+' mm gap · '+(live.fit.width*.3).toFixed(2)+' mm line.':'';
  updateInspection(); $("inkname").value=P.inks[state.ink].name;
  for(const b of document.querySelectorAll('[data-specimen]')) b.setAttribute('aria-pressed',b.dataset.specimen===state.specimen);
  for(const b of document.querySelectorAll('[data-ink]')) b.setAttribute('aria-pressed',b.dataset.ink===state.ink);
  for(const b of document.querySelectorAll('[data-view]')) {
    const [az,tilt]=presets[b.dataset.view];
    b.setAttribute('aria-pressed',state.azimuth===az && state.tilt===tilt);
  }
  $("mirror").setAttribute('aria-pressed',state.mirror);
  const bad=live.analysis.issues.length>0;
  $("warning").hidden=!bad;
  $("warning").textContent=bad?'Rotate the plate before freezing. This view has '+live.analysis.issues.join(', ')+'.':'';
  $("freeze").disabled=bad;
}
function updateInspection() {
  const hits=live.analysis.hits;
  const use=inspecting && hits.length>0;
  $("inspect").setAttribute('aria-expanded',String(use));
  $("inspect").disabled=!hits.length;
  $("crossing-tools").hidden=!use;
  stage.querySelector('[data-inspection]')?.remove();
  if(!use) return;
  crossing=(crossing%hits.length+hits.length)%hits.length;
  const h=hits[crossing], angle=Math.round(Math.asin(Math.min(1,h.sin))*180/Math.PI);
  $("which-crossing").value=(crossing+1)+' / '+hits.length+' · '+angle+'°';
  const ns='http://www.w3.org/2000/svg', group=document.createElementNS(ns,'g');
  group.dataset.inspection=''; group.setAttribute('aria-hidden','true');
  const ink=P.inks[state.ink];
  for(const [radius,color,weight] of [[23,ink.bg,5],[23,ink.fg,2]]) {
    const circle=document.createElementNS(ns,'circle');
    for(const [key,value] of Object.entries({cx:h.x,cy:h.y,r:radius,fill:'none',stroke:color,'stroke-width':weight,'stroke-dasharray':'4 3'})) circle.setAttribute(key,value);
    group.append(circle);
  }
  stage.querySelector('svg').append(group);
}
$("inspect").onclick=()=>{inspecting=!inspecting;crossing=0;updateInspection();};
$("prev-crossing").onclick=()=>{crossing--;updateInspection();};
$("next-crossing").onclick=()=>{crossing++;updateInspection();};
$("return-proof").onclick=()=>{stage.focus({preventScroll:true});stage.scrollIntoView({block:'center'});};
function queue(){ if(!pending) pending=requestAnimationFrame(draw); }
function turn(az,tilt) {
  state.azimuth=((Math.round(az)+180)%360+360)%360-180;
  state.tilt=Math.max(-90,Math.min(90,Math.round(tilt))); queue();
}
for(const b of document.querySelectorAll('[data-view]')) b.onclick=()=>{[state.azimuth,state.tilt]=presets[b.dataset.view];draw();};
$('mirror').onclick=()=>{state.mirror=!state.mirror;draw();};
$('gap').oninput=e=>{state.gap=Number(e.target.value);draw();};
$('layout').onchange=e=>{state.layout=e.target.value;draw();};
stage.onkeydown=e=>{
  const step=e.shiftKey?15:3, deltas={ArrowLeft:[-step,0],ArrowRight:[step,0],ArrowUp:[0,step],ArrowDown:[0,-step]};
  if(!deltas[e.key]) return; e.preventDefault();
  const [x,y]=deltas[e.key]; turn(state.azimuth+x,state.tilt+y);
};
stage.onpointerdown=e=>{
  if(!e.isPrimary || e.button!==0) return;
  stage.focus({preventScroll:true});stage.setPointerCapture(e.pointerId);
  drag={id:e.pointerId,x:e.clientX,y:e.clientY,az:state.azimuth,tilt:state.tilt};
};
stage.onpointermove=e=>{if(drag && e.pointerId===drag.id) turn(drag.az+(e.clientX-drag.x)*.5,drag.tilt-(e.clientY-drag.y)*.5);};
stage.onlostpointercapture=()=>{drag=null;};
stage.onpointerup=stage.onpointercancel=e=>{if(stage.hasPointerCapture(e.pointerId)) stage.releasePointerCapture(e.pointerId);};
for(const b of document.querySelectorAll('.close')) b.onclick=()=>b.closest('dialog').close();
$('notes').onclick=()=>$('notes-dialog').showModal();
$('freeze').onclick=()=>{
  draw(); if(live.analysis.issues.length) return;
  frozen={...live}; $('frozen-image').innerHTML=frozen.artwork.replaceAll('plate-title','frozen-title').replaceAll('plate-desc','frozen-desc');
  $('download-status').textContent='';$('freeze-dialog').showModal();
};
$('edit').onclick=()=>$('freeze-dialog').close();
$('download').onclick=()=>{
  if(!frozen) return;
  const url=URL.createObjectURL(new Blob([frozen.artwork],{type:"image/svg+xml"}));
  const a=document.createElement('a');a.href=url;a.download='knot-cabinet-'+frozen.spec.id+'.svg';a.click();
  setTimeout(()=>URL.revokeObjectURL(url),10000);$('download-status').textContent='SVG download requested.';
};
draw();
