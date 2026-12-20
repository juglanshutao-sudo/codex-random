'use strict';
(() => {
  const $=id=>document.getElementById(id), form=$('edit'), dlg=$('dialog');
  const {validate,sample,types,svg,pdf,gapFor,esc}=Alley;
  const storageKey='fold-alley.project.v1';
  let state=structuredClone(sample), selected='atelier', view='model', dirty=false;
  function status(msg='',bad=false){$('message').textContent=msg;$('message').className=bad?'error':'';}
  try{const saved=localStorage.getItem(storageKey);if(saved)state=validate(JSON.parse(saved));}
  catch(e){status('Local draft unavailable. Open a saved project to restore it.',true);}
  if(!state.buildings.some(b=>b.id===selected))selected=state.buildings[0]?.id;
  function persist(){try{localStorage.setItem(storageKey,JSON.stringify(state));}catch{status('Local storage unavailable. Save project to keep a file.',true);}}
  function get(){return state.buildings.find(b=>b.id===selected);}
  function draw(){
    const b=get(),section=view==='section'&&!!b,flat=view==='sheet';
    $('stage').innerHTML=flat?'<div class="flat">'+svg(state, { standalone: false })+'</div>':section?AlleySection.svg(state,b.id):StreetView.model(state,selected);
    const readout=$('selectionReadout');
    readout.textContent=b?b.name+' · H '+b.h+' mm · D '+b.d+' mm':'';
    readout.hidden=!b||flat||section;
    $('sectionReadout').hidden=!section;
    if(section){
      const m=AlleySection.measure(b,state.angle),n=AlleySection.number,sign=AlleySection.signed;
      $('sectionName').textContent=b.name;
      const pairs=[['Ridge rise',n(m.rise)+' mm'],['Ridge position',sign(m.offset)+' mm'],
        ['Strip range',sign(m.rear)+' to '+sign(m.front)+' mm'],['Rigid top / face',n(m.topLength)+' / '+n(m.faceLength)+' mm'],
        ['Valley from flat',sign(m.valley)+'°'],['Mountain from flat',sign(m.mountain)+'°']];
      $('measurements').innerHTML=pairs.map(([key,value])=>'<div><dt>'+key+'</dt><dd>'+value+'</dd></div>').join('');
    }
    $('stage').style.aspectRatio=section?'256 / 146':'850 / 490';$('angle').disabled=flat;
    $('modelTab').setAttribute('aria-pressed',!section&&!flat);$('sectionTab').setAttribute('aria-pressed',section);
    $('sectionTab').disabled=!b;$('sheetTab').setAttribute('aria-pressed',flat);
    $('angle').value=flat?180:state.angle;$('degree').value=flat?'180°':state.angle+'°';
  }
  form.elements.type.innerHTML=Object.entries(types).map(([k,v])=>'<option value="'+k+'">'+v+'</option>').join('');
  function refresh(){
    validate(state);if(!get()&&view==='section')view='model';$('title').textContent=state.title;$('rename').title='Rename '+state.title;
    const rows=[...state.buildings].sort((a,b)=>a.x-b.x);
    $('rows').innerHTML=rows.map((b,i)=>'<button class="row" data-select="'+b.id+'" aria-pressed="'+(b.id===selected)+'">'+StreetView.icon(b)+'<span class="rowname">'+esc(b.name)+'</span><span class="rowindex">'+String(i+1).padStart(2,'0')+'</span></button>').join('');
    const b=get();form.hidden=!b;$('empty').hidden=!!b;$('remove').disabled=!b;
    if(b)for(const k of ['name','type','x','w','h','d'])form.elements[k].value=b[k];
    dirty=false;$('apply').disabled=true;draw();
  }
  function accept(candidate,message){
    try{validate(candidate);}catch(e){status(e.message,true);return false;}
    state=candidate;status(message);refresh();persist();return true;
  }
  function applyDraft(){
    if(!dirty)return true;
    const candidate=structuredClone(state),b=candidate.buildings.find(x=>x.id===selected);
    for(const k of ['x','w','h','d'])b[k]=form.elements[k].valueAsNumber;
    b.name=form.elements.name.value.trim();b.type=form.elements.type.value;
    if(!accept(candidate,'Building updated.')){form.scrollIntoView({block:'nearest'});return false;}
    return true;
  }
  form.oninput=()=>{dirty=true;$('apply').disabled=false;status('Unapplied building changes.');};
  form.onsubmit=e=>{e.preventDefault();applyDraft();};
  function choose(e){
    const target=e.target.closest('[data-select]');if(!target||!applyDraft())return;
    const keyboard=e.detail===0;selected=target.dataset.select;refresh();if(keyboard)$('rows').querySelector('[data-select="'+selected+'"]').focus();
  }
  $('stage').onclick=choose;$('rows').onclick=choose;
  $('angle').oninput=e=>{if(!applyDraft()){e.target.value=state.angle;return;}state.angle=Number(e.target.value);draw();persist();};
  function setView(v){if(!applyDraft())return;view=v;draw();}
  $('modelTab').onclick=()=>setView('model');$('sheetTab').onclick=()=>setView('sheet');$('sectionTab').onclick=()=>setView('section');
  $('add').onclick=()=>{
    if(!applyDraft())return;const gap=gapFor(state);
    if(!gap||state.buildings.length===20){status('No free bay. Reduce a width or move a building to leave a 14 mm bay with 3 mm on either side.',true);return;}
    let n=1;while(state.buildings.some(b=>b.id==='bay'+n))n++;
    const b={id:'bay'+n,name:'New townhouse',type:'townhouse',...gap,h:33,d:17};
    selected=b.id;accept({...state,buildings:[...state.buildings,b]},'Building added. Edit its dimensions below.');
    form.elements.name.focus();form.elements.name.select();
  };
  function dialog(title,body){
    $('dlgTitle').textContent=title;$('dlgBody').innerHTML=body;dlg.showModal();
  }
  $('remove').onclick=()=>{
    const b=get();if(!b)return;
    dialog('Remove building?','<p>Remove '+esc(b.name)+' from this street?</p><div class="dialog-actions"><button value="cancel">Keep building</button><button type="button" class="primary" id="confirmRemove">Remove</button></div>');
    $('confirmRemove').onclick=()=>{const buildings=state.buildings.filter(v=>v.id!==selected);selected=buildings[0]?.id;dlg.close();accept({...state,buildings},'Building removed.');};
  };
  $('rename').onclick=()=>{
    if(!applyDraft())return;
    dialog('Rename street','<label class="full">Street name<input autofocus id="newTitle" maxlength="64" value="'+esc(state.title)+'"></label><div class="dialog-actions"><button type="button" class="primary" id="confirmName">Save name</button></div>');
    const commit=()=>{let title=$('newTitle').value.trim();if(!title){$('newTitle').setCustomValidity('Enter a street name.');$('newTitle').reportValidity();return;}$('newTitle').setCustomValidity('');if(accept({...state,title},'Street renamed.'))dlg.close();};
    $('confirmName').onclick=commit;$('newTitle').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();commit();}};
  };
  function download(name,body,mime){
    const a=document.createElement('a'),url=URL.createObjectURL(new Blob([body],{type:mime}));
    a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  const stem=()=>state.title.toLowerCase().replace(/[^a-z0-9_-]+/g,'-').replace(/^-+|-+$/g,'')||'fold-alley';
  function exportSection(format){
    if(!applyDraft()||!get())return;
    const isSVG=format==='svg',body=isSVG?AlleySection.svg(state,selected,true):AlleySection.csv(state,selected);
    download(stem()+'-'+selected+'-'+(isSVG?state.angle+'deg':'sweep')+'.'+format,body,isSVG?'image/svg+xml':'text/csv');
    status(isSVG?'Measured section downloaded.':'181 measured section positions downloaded.');
  }
  $('saveSection').onclick=()=>exportSection('svg');$('saveSweep').onclick=()=>exportSection('csv');
  $('save').onclick=()=>{if(applyDraft()){download(stem()+'.fold.json',JSON.stringify(state,null,2),'application/json');status('Editable project downloaded.');}};
  $('open').onclick=()=>{if(applyDraft())$('file').click();};
  $('file').onchange=async e=>{
    const file=e.target.files[0];e.target.value='';if(!file)return;
    try{
      if(file.size>128000)throw Error('Project exceeds the 128 KB size limit.');
      const imported=validate(JSON.parse(await file.text()));selected=imported.buildings[0]?.id;accept(imported,'Project opened.');
    }catch(err){status('Could not open project. '+err.message,true);}
  };
  $('export').onclick=()=>{
    if(!applyDraft())return;
    dialog('Export cut sheet','<p>One A4 landscape sheet, 297 × 210 mm. Print at 100% and check the 50 mm gauge before cutting.</p><div class="dialog-actions"><button type="button" class="primary" id="pdf">Download PDF</button><button type="button" id="svg">Download SVG</button></div>');
    for(const [id,gen,mime] of [['pdf',pdf,'application/pdf'],['svg',svg,'image/svg+xml']])$(id).onclick=()=>{download(stem()+'.'+id,gen(state),mime);dlg.close();status(id.toUpperCase()+' sheet downloaded.');};
  };
  refresh();
})();
