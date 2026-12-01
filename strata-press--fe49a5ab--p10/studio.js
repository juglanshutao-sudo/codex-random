'use strict';
(() => {
  const $=id=>document.getElementById(id), storage='strata-press-session-v1';
  const paths={
    folder:'M2 6h7l2 2h9v11H2z M2 6V4h7l2 2',
    save:'M4 3h13l3 3v14H4z M8 3v6h8V3 M8 20v-7h8v7',
    down:'M12 3v11m-5-5 5 5 5-5 M4 15v5h16v-5',
    zoom:'M15 15l6 6 M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0 M7 10h6m-3-3v6',
    pencil:'M4 16 15 5l4 4L8 20l-5 1z M13 7l4 4',
    dice:'M4 3h15q2 0 2 2v15H3V5q0-2 1-2z M8 7h.1m8 0h.1m-4 5h.1m-4 5h.1m8 0h.1',
    deposit:'m2 7 10-4 10 4-10 4z M2 12l10 4 10-4 M2 17l10 4 10-4',
    erosion:'M2 9c5-6 7 7 12 2s6-4 8-3 M2 16c6-4 7 5 12 1s6-3 8-3',
    fault:'M2 7h8l-3 6 8-3-3 7h10 M12 2v4m-2-2 2 2 2-2',
  };
  const icon=k=>'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+paths[k]+'"/></svg>';
  document.querySelectorAll('[data-icon]').forEach(e=>e.innerHTML=icon(e.dataset.icon));
  let recipe=Strata.defaults(), step=recipe.events.length, active=null, timer=null, svg='';
  const message=(s,err=false)=>{ $('status').textContent=s; $('status').className='status'+(err?' error':''); };
  try {
    const saved=localStorage.getItem(storage);
    if(saved){const value=JSON.parse(saved); recipe=Strata.validate(value.recipe);step=Number.isInteger(value.step)?Math.max(0,Math.min(value.step,recipe.events.length)):recipe.events.length;}
  }catch{message('The saved session could not be opened. Showing the starting plate.',true);}
  function persist(){
    try{localStorage.setItem(storage,JSON.stringify({recipe,step}));}catch{message('Browser storage is unavailable. Use Save recipe to keep this work.',true);}
  }
  const label=e=>e.type==='deposit'?Strata.materials[e.material].name:e.type==='erosion'?'Channel erosion':(e.amount>0?'Downthrow fault':'Upthrow fault');
  function swatch(e){
    const mat=Strata.materials[e.material], fill=mat?.fill||(e.type==='fault'?'#594b44':'#e1dbc6'), ink=mat?.ink||(e.type==='fault'?'#faf0d8':'#686246');
    const d=e.type==='fault'?'M0 6h9l2 4h13M0 10h7l2 4h15M13 1l-5 15':e.type==='erosion'?'M0 3q6 1 9 5t7-1 8-4M0 10q6 0 9 3t7-1 8-2':'M-1 4q8 3 15 0t12 1M-1 9q8 3 15 0t12 1M-1 14q8 3 15 0t12 1';
    return '<span class="swatch" style="--sw:'+fill+';--mark:'+ink+'"><svg viewBox="0 0 24 16" aria-hidden="true"><path d="'+d+'"/></svg></span>';
  }
  function render(){
    svg=Strata.print(recipe,step);
    $('print').innerHTML=svg;
    const n=recipe.events.length;
    $('counter').textContent=step+' of '+n+' events';$('total').textContent=n+(n===1?' event':' events');
    $('frame').max=n;$('frame').value=step;$('frame').disabled=!n;$('play').disabled=!n;
    $('playlabel').textContent=timer?'Pause':step===n||step===0?'Replay':'Play';
    $('playicon').textContent=timer?'Ⅱ':'▷';
    $('events').innerHTML=recipe.events.map((e,i)=>'<li><button class="event '+(i>=step?'future':i===step-1?'current':'')+'" data-id="'+e.id+'" aria-label="Edit event '+(i+1)+', '+label(e)+'"><span class="num">'+String(i+1).padStart(2,'0')+'</span>'+swatch(e)+'<span class="event-name">'+label(e)+'</span><span class="ico edit-hint" aria-hidden="true">'+icon("pencil")+'</span></button></li>').join('')||'<li class="empty">Basement exposed. Add the first event below.</li>';
    document.querySelectorAll('[data-add]').forEach(b=>b.disabled=n>=Strata.MAX_EVENTS);
  }
  function showCommittedSeed(){
    $('seed').value=recipe.seed;$('apply').hidden=true;
  }
  function stop(){if(timer){clearInterval(timer);timer=null;}}
  function commit(){stop();step=recipe.events.length;render();persist();}
  function refreshEditor(){
    const i=recipe.events.findIndex(e=>e.id===active),e=recipe.events[i];
    if(!e) return;
    $('editnum').textContent='Event '+String(i+1).padStart(2,'0')+' / '+e.type;
    $('edittitle').textContent=label(e);$('material').value=e.material||'sand';
    $('matrow').hidden=e.type!=='deposit';$('posrow').hidden=e.type==='deposit';$('dirrow').hidden=e.type!=='fault';
    $('amountlabel').textContent={deposit:'Bed thickness',fault:'Fault throw',erosion:'Cut depth'}[e.type];
    $('amount').value=Math.abs(e.amount);$('amountval').textContent=Math.abs(e.amount);
    $('direction').value=e.amount<0?'-1':'1';$('position').value=e.position||50;$('posval').textContent=(e.position||50)+'%';
    $('earlier').disabled=i===0;$('later').disabled=i===recipe.events.length-1;
  }
  function openEditor(id){stop();render();active=id;refreshEditor();$('edit').showModal();$('close').focus();}
  function edited(){commit();refreshEditor();}
  const current=()=>recipe.events.find(e=>e.id===active);
  for(const [key,mat] of Object.entries(Strata.materials)) $('material').add(new Option(mat.name,key));
  $('events').addEventListener('click',e=>{const b=e.target.closest('button[data-id]');if(b)openEditor(+b.dataset.id);});
  $('edit').addEventListener('close',()=>{document.querySelector('[data-id="'+active+'"]')?.focus();active=null;});
  $('close').onclick=()=>$('edit').close();
  $('amount').oninput=()=>{current().amount=Number($('amount').value)*(current().type==='fault'?Number($('direction').value):1);edited();};
  $('position').oninput=()=>{current().position=+$('position').value;edited();};
  $('direction').onchange=()=>{current().amount=Math.abs(current().amount)*Number($('direction').value);edited();};
  $('material').onchange=()=>{current().material=$('material').value;edited();};
  function move(by){const i=recipe.events.findIndex(e=>e.id===active),dest=i+by;if(dest<0||dest>=recipe.events.length)return;[recipe.events[i],recipe.events[dest]]=[recipe.events[dest],recipe.events[i]];edited();}
  $('earlier').onclick=()=>move(-1);$('later').onclick=()=>move(1);
  $('remove').onclick=()=>{const i=recipe.events.findIndex(e=>e.id===active);recipe.events.splice(i,1);$('edit').close();commit();const next=recipe.events[Math.min(i,recipe.events.length-1)];(next?document.querySelector('[data-id="'+next.id+'"]'):document.querySelector('[data-add]')).focus();message('Event removed.');};
  document.querySelectorAll('[data-add]').forEach(b=>b.onclick=()=>{
    if(recipe.events.length>=Strata.MAX_EVENTS)return;
    const ids=new Set(recipe.events.map(e=>e.id));let id=1;while(ids.has(id))id++;
    const type=b.dataset.add;recipe.events.push({id,type,amount:type==='fault'?55:45,...(type==='deposit'?{material:'sand'}:{position:50})});commit();openEditor(id);
  });
  $('play').onclick=()=>{
    if(timer){stop();render();persist();return;}
    if(step>=recipe.events.length)step=0;
    timer=setInterval(()=>{step++;if(step>=recipe.events.length)stop();render();persist();},850);
    render();persist();
  };
  $('frame').oninput=()=>{stop();step=+$('frame').value;render();persist();};
  $('seed').oninput=()=>{$('apply').hidden=String(recipe.seed)===$('seed').value;};
  $('seedform').onsubmit=e=>{e.preventDefault();recipe.seed=+$('seed').value;showCommittedSeed();commit();message('Landscape seed applied.');};
  $('shuffle').onclick=()=>{const arr=new Uint32Array(1);crypto.getRandomValues(arr);recipe.seed=(recipe.seed+1+arr[0]%999999)%1000000;showCommittedSeed();commit();message('New landscape seed applied.');};
  function download(content,type,filename){
    const url=URL.createObjectURL(new Blob([content],{type})),a=document.createElement('a');a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);
  }
  $('save').onclick=()=>{download(JSON.stringify(recipe,null,2)+'\n','application/json','strata-'+recipe.seed+'.json');message('Recipe downloaded with all '+recipe.events.length+' events.');};
  $('export').onclick=()=>{download(svg,'image/svg+xml','strata-'+recipe.seed+'-event-'+step+'.svg');message('Exported the displayed plate at event '+step+'.');};
  let viewerUrl='';
  function zoom(factor){
    const width=factor?960*factor:$('viewscroll').clientWidth;
    $('magnified').style.width=width+'px';
    $('zoomvalue').textContent=Math.round(100*width/960)+'%';
  }
  $('inspect').onclick=()=>{
    stop();render();persist();
    viewerUrl=URL.createObjectURL(new Blob([svg],{type:'image/svg+xml'}));
    $('magnified').src=viewerUrl;$('viewer').showModal();zoom(1);$('viewscroll').focus();
  };
  $('fit').onclick=()=>zoom(0);$('actual').onclick=()=>zoom(1);$('double').onclick=()=>zoom(2);
  $('viewclose').onclick=()=>$('viewer').close();
  $('viewer').onclose=()=>{URL.revokeObjectURL(viewerUrl);$('magnified').removeAttribute('src');$('inspect').focus();};
  $('open').onclick=()=>$('file').click();
  $('file').onchange=async()=>{
    const file=$('file').files[0];if(!file)return;
    try {
      if(file.size>65536) throw Error('Recipe files must be under 64 KiB.');
      const incoming=Strata.validate(JSON.parse(await file.text()));
      recipe=incoming;showCommittedSeed();commit();message('Opened '+file.name+'.');
    }catch(err){message('Could not open recipe. '+err.message,true);}
    $('file').value='';
  };
  showCommittedSeed();render();
})();
