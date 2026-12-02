import {solids,defaultTree,path,overlaps,clearExchanges} from './geometry.mjs';
import {draw,drawPlan,edgeName,panelName} from './render.mjs';
import {checkPose,parseScore,serialize} from './score.mjs';
const el=id=>document.getElementById(id),mesh=()=>solids[state.solid];
const initial={solid:'cube',tree:defaultTree,opening:38,yaw:-57,pitch:33};
let state=checkPose(initial),cues=[0,50,100].map(opening=>checkPose({...initial,opening})),join,release,token=0,running=false,cache=null;
const msg=text=>el('status').textContent=text;
function stop(){token++;running=false;el('play').textContent='Replay';}
function options(select,values,chosen){
  select.replaceChildren(...values.map(v=>new Option(edgeName(v),v)));
  select.value=values.includes(chosen)?chosen:values[0];return select.value;
}
let plan=null;
function showPlan(){
  const choice=plan?.choices[plan.index];
  el('alternatives').hidden=!cache.hits.length;
  el('plan').hidden=!choice;
  el('suggest').textContent=choice?'Next clear exchange':'Find a clear exchange';
  if(!choice)return;
  drawPlan(el('plan-art'),choice.panels);
  el('plan-note').textContent='Option '+(plan.index+1)+' of '+plan.choices.length+' · clear at 100%. Use Exchange hinges to apply.';
}
function updateSeams(){
  join=options(el('join'),mesh().edges.map(e=>e.id).filter(id=>!state.tree.includes(id)),join);
  const edge=mesh().edges.find(e=>e.id===join);
  release=options(el('release'),path(mesh(),state.tree,edge.a,edge.b),release);
  const hash=state.solid+state.tree.join('.');
  if(cache?.hash!==hash){cache={hash,hits:overlaps(mesh(),state.tree)};plan=null;}
  if(plan&&(join!==plan.choices[plan.index].join||release!==plan.choices[plan.index].release))plan=null;
  showPlan();
  const hits=cache.hits;
  el('net').textContent=hits.length?'At 100% · overlap · '+hits.map(e=>panelName(e.a)+'/'+panelName(e.b)).join(', ') :'At 100% · no panel overlap';
  el('net').classList.toggle('warn',!!hits.length);
}
function render(){
  updateSeams();draw(el('art'),mesh(),state,join,release);
  el('opening').value=state.opening;el('amount').value=Math.round(state.opening)+'%';
  for(const k of Object.keys(solids))el(k).setAttribute('aria-pressed',state.solid===k);
  el('plate').textContent=state.solid==='cube'?'Cubical lantern':'Oblique lantern';
  el('top').textContent=state.pitch===90?'Angled view':'Plan view';
}
function updateCues(){
  const list=el('cues');list.replaceChildren();
  for(const [i,c] of cues.entries()){
    const b=document.createElement('button');b.textContent=(i+1)+' · '+Math.round(c.opening)+'%';b.title='Recall pose '+(i+1)+' · '+c.solid;
    b.onclick=()=>{stop();state=checkPose(c);render();msg('Recalled pose '+(i+1)+'.');};list.append(b);
  }
  el('remove').disabled=!cues.length;el('play').disabled=cues.length<2;el('capture').disabled=cues.length>=16;
}
for(const k of Object.keys(solids))el(k).onclick=()=>{if(state.solid===k)return;stop();state={...state,solid:k,tree:[...defaultTree]};join=release=null;render();msg('Loaded '+el('plate').textContent.toLowerCase()+'.');};
el('opening').oninput=e=>{stop();state.opening=+e.target.value;render();};
el('join').onchange=e=>{stop();join=e.target.value;release=null;render();};
el('release').onchange=e=>{stop();release=e.target.value;render();};
el('suggest').onclick=()=>{
  stop();
  if(!plan){
    const choices=clearExchanges(mesh(),state.tree);
    if(!choices.length){msg('No single hinge exchange clears this endpoint.');return;}
    plan={choices,index:0};
  }else plan.index=(plan.index+1)%plan.choices.length;
  const choice=plan.choices[plan.index];
  join=choice.join;release=choice.release;
  render();
  msg('Previewing a clear endpoint. Your current hinge tree is preserved until you exchange hinges.');
};
el('swap').onclick=()=>{stop();const added=join,removed=release;state.tree=[...state.tree.filter(id=>id!==release),join];join=removed;release=added;render();msg('Joined '+edgeName(added)+' and released '+edgeName(removed)+'.');};
const wrap=y=>(y%360+540)%360-180;
function rotate(dy,dp){stop();state.yaw=wrap(state.yaw+dy);state.pitch=Math.max(-89,Math.min(90,state.pitch+dp));render();}
el('left').onclick=()=>rotate(-15,0);el('right').onclick=()=>rotate(15,0);
el('top').onclick=()=>{stop();state.pitch=state.pitch===90?33:90;render();};
let down=null;
el('art').onpointerdown=e=>{if(!e.isPrimary||e.button!==0)return;down={x:e.clientX,y:e.clientY,yaw:state.yaw,pitch:state.pitch,id:e.pointerId,edge:e.target.dataset.edge,moved:false};el('art').setPointerCapture(e.pointerId);};
el('art').onpointermove=e=>{if(!down||down.id!==e.pointerId)return;const dx=e.clientX-down.x,dy=e.clientY-down.y;if(Math.hypot(dx,dy)>4)down.moved=true;if(down.moved){stop();state.yaw=wrap(down.yaw+dx*.45);state.pitch=Math.max(-89,Math.min(90,down.pitch+dy*.35));render();}};
el('art').onpointercancel=()=>{down=null;};
el('art').onpointerup=e=>{if(!down||down.id!==e.pointerId)return;const {moved,edge}=down;down=null;if(!moved&&edge){stop();
  if(!state.tree.includes(edge)){join=edge;release=null;msg('Selected cut edge '+edgeName(edge)+'.');}
  else if([...el('release').options].some(o=>o.value===edge)){release=edge;msg('Selected hinge '+edgeName(edge)+' to release.');}
  else msg('This hinge lies outside the selected loop. Pick a cut edge first.');render();}};
el('capture').onclick=()=>{stop();if(cues.length<16)cues.push(checkPose(state));updateCues();msg('Captured pose '+cues.length+'.');};
el('remove').onclick=()=>{stop();cues.pop();updateCues();msg('Removed the last pose.');};
const sameTree=(a,b)=>a.solid===b.solid&&a.tree.every(id=>b.tree.includes(id));
function frame(a,b,t){
  const mix=(x,y)=>x+(y-x)*t;
  if(!sameTree(a,b)){
    // Change topology only at the closed solid. Different solids cut at closure.
    return t<.5?{...a,opening:a.opening*(1-2*t)}:{...b,opening:b.opening*(2*t-1)};
  }
  return {...a,opening:mix(a.opening,b.opening),yaw:wrap(a.yaw+wrap(b.yaw-a.yaw)*t),pitch:mix(a.pitch,b.pitch)};
}
el('play').onclick=()=>{
  if(running){stop();msg('Replay paused.');return;}
  if(cues.length<2)return;
  const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(reduced){state=checkPose(cues.at(-1));render();msg('Reduced motion · showing the final pose. Select any numbered pose to step through.');return;}
  const id=++token;running=true;el('play').textContent='Pause';let start;
  function tick(now){if(id!==token)return;start??=now;const at=(now-start)/1050,i=Math.floor(at);
    if(i>=cues.length-1){state=checkPose(cues.at(-1));stop();render();msg('Replay complete.');return;}
    state=frame(cues[i],cues[i+1],at-i);render();requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
};
el('save').onclick=()=>{stop();const blob=new Blob([serialize(state,cues)],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='hinge-lantern.score.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);msg('Score exported with '+cues.length+' poses.');};
el('load').onclick=()=>el('file').click();
el('file').onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  try{if(file.size>65536)throw Error('Score exceeds 64 KiB.');const score=parseScore(await file.text());stop();state=score.current;cues=score.cues;join=release=null;render();updateCues();msg('Opened score with '+cues.length+' poses.');}
  catch(error){msg('Could not open score. '+error.message);}finally{e.target.value='';}
};
new ResizeObserver(()=>draw(el('art'),mesh(),state,join,release)).observe(el('art'));
render();updateCues();

const narrow=matchMedia('(max-width:760px)');
function positionCapture(){
  const controls=document.querySelector(narrow.matches?'.seam-actions':'.scorebuttons');
  if(narrow.matches)controls.append(el('capture'));else controls.prepend(el('capture'));
}
positionCapture();narrow.addEventListener('change',positionCapture);
