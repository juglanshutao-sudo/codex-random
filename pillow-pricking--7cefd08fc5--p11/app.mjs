import {compile,dline,esc,pricking} from './lace.mjs';
import {gestures,explain,handout} from './lesson.mjs';
const el=id=>document.getElementById(id);
const names={C:'Cross',T:'Twist',CT:'Half stitch',CTC:'Cloth stitch'};
let pattern,model,index=0,chosen='', handMode=false, moveIndex=0;
function notice(message){el('notice').textContent=message;}
function accept(candidate,newIndex=0,thread=''){
  const computed=compile(candidate);
  pattern=candidate; model=computed; moveIndex=0; index=Math.min(newIndex,pattern.sites.length-1); chosen=model.paths.has(thread)?thread:'';
  el('thread').innerHTML='<option value="">All threads</option>'+[...model.paths.keys()].map(t=>'<option value="'+esc(t)+'">'+esc(t)+'</option>').join('');
  el('json').value=JSON.stringify(pattern,null,2); el('sourceError').textContent=''; render();
}
function stroke(line,width,color){return '<path d="'+dline(line)+'" fill="none" stroke="'+color+'" stroke-width="'+width+'" stroke-linecap="round" stroke-linejoin="round"/>';}
function diagram(){
  const b=model.box, svg=[];
  const ordered=[...model.paths].sort(([a],[b])=>Number(a===chosen)-Number(b===chosen));
  for(const [thread,path] of ordered){
    const quiet=chosen && chosen!==thread;
    const combined=path.pieces.flatMap((p,i)=>i?p.line.slice(1):p.line);
    svg.push(stroke(combined,quiet?.20:chosen?.49:.35,quiet?'#a9ad9c':path.color));
  }
  for(const {thread,line} of model.over){
    const quiet=chosen && chosen!==thread;
    const [[x0,y0],[x1,y1]]=line;
    const bridge=[.28,.72].map(t=>[x0+(x1-x0)*t,y0+(y1-y0)*t]);
    const width=quiet?.22:chosen?.49:.35;
    const color=quiet?'#a9ad9c':model.paths.get(thread).color;
    svg.push(stroke(bridge,width+.35,'#edeadb'),stroke(bridge,width,color));
  }
  for(const [i,p] of pattern.pairs.entries()){
    svg.push('<circle cx="'+p.x+'" cy="'+p.y+'" r=".39" fill="#253e32"/><text x="'+p.x+'" y="'+(p.y-1.1)+'" text-anchor="middle">H'+(i+1)+'</text>');
  }
  for(const [i,s] of pattern.sites.entries()){
    const side=s.pin==='left'?-1:1,lx=s.x+side*3.8,ly=s.y+.55,active=i===index;
    svg.push('<g data-index="'+i+'" tabindex="0" role="button" aria-label="Select step '+(i+1)+'" style="cursor:pointer"><title>Step '+(i+1)+' · '+names[s.stitch]+'</title><circle cx="'+s.x+'" cy="'+s.y+'" r="2.8" fill="transparent"/><circle cx="'+s.x+'" cy="'+s.y+'" r=".33" fill="#152a23"/><path d="M'+(s.x+side*.55)+' '+s.y+'L'+lx+' '+ly+'" stroke="#58665b" stroke-width=".13"/><circle cx="'+lx+'" cy="'+ly+'" r="1.46" fill="'+(active?'#285d48':'#f7f5e9')+'" stroke="#617568" stroke-width=".14"/><text x="'+lx+'" y="'+(ly+.56)+'" text-anchor="middle" fill="'+(active?'white':'#25392f')+'">'+(i+1)+'</text></g>');
  }
  const [x,y,w,h]=b;
  el('drawing').innerHTML='<svg viewBox="'+[x-2,y-1,w+4,h+2].join(' ')+'" role="group" aria-label="Thread paths and working pins" font-family="system-ui,sans-serif" font-size="1.65" fill="#41544a">'+svg.join('')+'</svg>';
}
function renderHand(step,site){
  const sequence=gestures(step,site.stitch), gesture=sequence[moveIndex-1];
  const before=gesture?.before??step.before, after=gesture?.after??step.before;
  el('handSite').textContent='STITCH '+step.n+' / '+model.steps.length+' · '+site.id;
  el('gestureTitle').textContent=gesture?names[gesture.op]:'Set out the bobbins';
  el('relation').textContent=gesture?explain(gesture):'Bring '+site.in[0]+' and '+site.in[1]+' together.';
  const labels=slots=>slots.map(t=>'<span class="'+(t===chosen?'selected':'')+'">'+esc(t)+'</span>').join('');
  el('beforeLanes').innerHTML=labels(before);
  el('afterLanes').innerHTML=labels(after);
  const x=slot=>12.5+slot*25, topThreads=new Set(gesture?.crossings.map(c=>c.upper));
  const paths=before.map((t,i)=>{
    const a=x(i), b=x(after.indexOf(t)), quiet=chosen && t!==chosen;
    const color=quiet?'#8c988b':model.paths.get(t).color;
    const width=t===chosen?1.65:1.15;
    const line='<path d="M'+a+' 1 L'+b+' 29" stroke="'+color+'" stroke-width="'+width+'"/>';
    const bridge='<path d="M'+(a*.62+b*.38)+' 11.64 L'+(a*.38+b*.62)+' 18.36" stroke="#faf9ef" stroke-width="'+(width+1.8)+'"/>';
    return {line,over:topThreads.has(t)?bridge+line:''};
  });
  el('gestureDiagram').innerHTML='<svg aria-label="Four bobbins in physical over and under order" role="img" viewBox="0 0 100 30" preserveAspectRatio="none" fill="none">'+paths.map(p=>p.line).join('')+paths.map(p=>p.over).join('')+'</svg>';
  el('restart').disabled=moveIndex===0;
}
function pairs(ids,threads){
  return ids.map((id,i)=>'<div class="pair"><span class="port">'+esc(id)+'</span>'+threads.slice(i*2,i*2+2).map(t=>'<span class="bob" style="--bob:'+model.paths.get(t).color+'">'+esc(t)+'</span>').join(' / ')+'</div>').join('');
}
function render(){
  const s=pattern.sites[index],step=model.steps[index];
  el('title').textContent=pattern.name;el('summary').textContent=pattern.pairs.length+' starting pairs · '+model.paths.size+' bobbins · '+model.steps.length+' working pins';
  el('thread').value=chosen;el('badge').textContent=index+1;el('stitchTitle').textContent=names[s.stitch];
  el('recipe').textContent=[...s.stitch].map(c=>names[c]).join(' → ')+' · '+(s.pin==='middle'?'Pin between pairs':'Turn around the '+s.pin+' pin');
  el('incoming').innerHTML=pairs(s.in,step.before);el('outgoing').innerHTML=pairs([s.id+'.L',s.id+'.R'],step.after);
  el('progress').textContent='Stitch '+(index+1)+' of '+model.steps.length;el('prev').disabled=index===0;el('next').disabled=index===model.steps.length-1;
  for(const [key,v] of Object.entries({word:s.stitch,side:s.pin,px:s.x,py:s.y}))el(key).value=v;
  const pos=step.after.indexOf(chosen);
  el('traceInfo').textContent=chosen?chosen+' · Hang '+model.paths.get(chosen).start+' → Exit '+model.paths.get(chosen).out+' · '+(pos<0?'bypasses this site':'leaves '+s.id+(pos<2?'.L':'.R')+' with '+step.after[pos^1])+'.':'Select a thread to follow its route from hanging pin to exit.';
  el('mapMode').setAttribute('aria-pressed',String(!handMode));
  el('handMode').setAttribute('aria-pressed',String(handMode));
  el('drawing').hidden=handMode;el('handPanel').hidden=!handMode;
  el('next').setAttribute('aria-label',handMode?'Next hand movement':'Next stitch');
  el('prev').setAttribute('aria-label',handMode?'Previous hand movement':'Previous stitch');
  if(handMode){
    renderHand(step,s);
    if(chosen)el('traceInfo').textContent='Completed stitch · '+el('traceInfo').textContent;
    el('progress').textContent='Move '+moveIndex+' of '+s.stitch.length+' · Stitch '+(index+1);
    el('prev').disabled=index===0 && moveIndex===0;
    el('next').disabled=index===model.steps.length-1 && moveIndex===s.stitch.length;
  }
  el('sites').innerHTML=pattern.sites.map((site,i)=>'<button data-index="'+i+'" aria-current="'+(index===i)+'">'+(i+1)+' · '+site.stitch+'</button>').join('');diagram();
}
function choose(i){index=i;moveIndex=0;notice('');render();}
function navigate(delta){
  if(!handMode){choose(index+delta);return;}
  moveIndex+=delta;
  if(moveIndex<0){index--;moveIndex=pattern.sites[index].stitch.length;}
  else if(moveIndex>pattern.sites[index].stitch.length){index++;moveIndex=0;}
  render();
}
el('prev').onclick=()=>navigate(-1);el('next').onclick=()=>navigate(1);
el('restart').onclick=()=>{moveIndex=0;render();};
el('mapMode').onclick=()=>{handMode=false;render();};
el('handMode').onclick=()=>{handMode=true;render();};
el('thread').onchange=e=>{chosen=e.target.value;render();};
function selectSite(e){
  const t=e.target.closest('[data-index]');if(!t)return;
  choose(Number(t.dataset.index));if(e.type==='keydown')el('drawing').querySelector('[data-index="'+index+'"]').focus();
}
el('drawing').onclick=selectSite;el('sites').onclick=selectSite;
el('drawing').onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();selectSite(e);}};
el('edit').onsubmit=e=>{
  e.preventDefault();const c=structuredClone(pattern),s=c.sites[index];
  Object.assign(s,{stitch:el('word').value,pin:el('side').value,x:el('px').valueAsNumber,y:el('py').valueAsNumber});
  try{accept(c,index,chosen);notice('Updated step '+(index+1)+'.');}catch(err){notice(err.message);}
};
el('apply').onclick=()=>{
  try{accept(JSON.parse(el('json').value),index,chosen);notice('Applied the pattern.');}
  catch(err){el('sourceError').textContent=err.message;notice(err.message);}
};
function download(name,data,type){
  const url=URL.createObjectURL(new Blob([data],{type})),a=document.createElement('a');
  a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1500);
}
const stem=()=>pattern.name.trim().replace(/[^a-z0-9_-]+/gi,'-').slice(0,65)||'sampler';
el('lesson').onclick=()=>{download(stem()+'-lesson.html',handout(pattern,chosen),'text/html');notice('Lesson downloaded. Open the HTML file to read or print it.');};
el('save').onclick=()=>{download(stem()+'.json',JSON.stringify(pattern,null,2)+'\n','application/json');notice('Pattern saved as JSON.');};
el('print').onclick=()=>{try{download(stem()+'-pricking.svg',pricking(pattern),'image/svg+xml');notice('SVG exported. Print at 100% and measure the 20 mm scale.');}catch(err){notice(err.message);}};
el('open').onclick=()=>el('file').click();
el('file').onchange=async e=>{
  const f=e.target.files[0];if(!f)return;
  try{accept(JSON.parse(await f.text()));notice('Opened '+f.name+'.');}catch(err){notice('Could not open '+f.name+'. '+err.message);}finally{e.target.value='';}
};
try{const r=await fetch(new URL('./examples/sampler.json',import.meta.url));if(!r.ok)throw Error(r.statusText);accept(await r.json());}catch(err){notice('Sample could not load. Start the local HTTP server in README. '+err.message);}
