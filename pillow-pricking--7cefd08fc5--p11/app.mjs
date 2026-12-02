import {compile,dline,esc,pricking} from './lace.mjs';
const el=id=>document.getElementById(id);
const names={C:'Cross',T:'Twist',CT:'Half stitch',CTC:'Cloth stitch'};
let pattern,model,index=0,chosen='';
function notice(message){el('notice').textContent=message;}
function accept(candidate,newIndex=0,thread=''){
  const computed=compile(candidate);
  pattern=candidate; model=computed; index=Math.min(newIndex,pattern.sites.length-1); chosen=model.paths.has(thread)?thread:'';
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
    if(chosen && thread!==chosen)continue;
    svg.push(stroke(line,chosen?.85:.7,'#edeadb'),stroke(line,chosen?.49:.35,model.paths.get(thread).color));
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
  el('sites').innerHTML=pattern.sites.map((site,i)=>'<button data-index="'+i+'" aria-current="'+(index===i)+'">'+(i+1)+' · '+site.stitch+'</button>').join('');diagram();
}
function choose(i){index=i;notice('');render();}
el('prev').onclick=()=>choose(index-1);el('next').onclick=()=>choose(index+1);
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
el('save').onclick=()=>{download(stem()+'.json',JSON.stringify(pattern,null,2)+'\n','application/json');notice('Pattern saved as JSON.');};
el('print').onclick=()=>{try{download(stem()+'-pricking.svg',pricking(pattern),'image/svg+xml');notice('SVG exported. Print at 100% and measure the 20 mm scale.');}catch(err){notice(err.message);}};
el('open').onclick=()=>el('file').click();
el('file').onchange=async e=>{
  const f=e.target.files[0];if(!f)return;
  try{accept(JSON.parse(await f.text()));notice('Opened '+f.name+'.');}catch(err){notice('Could not open '+f.name+'. '+err.message);}finally{e.target.value='';}
};
try{const r=await fetch(new URL('./examples/sampler.json',import.meta.url));if(!r.ok)throw Error(r.statusText);accept(await r.json());}catch(err){notice('Sample could not load. Start the local HTTP server in README. '+err.message);}
