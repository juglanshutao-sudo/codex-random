(() => {
  'use strict';
  const $=id=>document.getElementById(id);
  const G=window.Galley;
  const slot='last-words:current:1';
  const backupSlot='last-words:previous:1';
  function sample(){
    const d=G.create('the river keeps\na second sky.','words','After the last ferry','Original passage · “Low water”');
    const bodies=['The ticket man folds','last blue stub. Across the','a lit window','the square of light where','face appeared for one','and tipped its cup of'];
    bodies.forEach((s,i)=>{d.rows[i].body=s;});
    d.rows[3].before=true;
    return d;
  }
  let draft=sample(), active=0, parsed, operation, previous=null, cached=null, conflict=false;
  const report=text=>{$('notice').textContent=text;};
  try{
    cached=localStorage.getItem(slot);
    if(cached){const restored=JSON.parse(cached);G.validate(restored);draft=restored;}
    const old=localStorage.getItem(backupSlot);
    if(old){const restored=JSON.parse(old);G.validate(restored);previous=restored;}
    $('saved').textContent=cached?'Reopened local draft':'Original sample';
  }catch{report('Local draft unavailable. You can open or save a draft file.');}
  parsed=G.validate(draft);
  function persist(){
    try{
      if(conflict || localStorage.getItem(slot)!==cached){conflict=true;throw Error('conflict');}
      const next=JSON.stringify(draft);localStorage.setItem(slot,next);cached=next;
      $('saved').textContent='Saved on this device';
    }catch{$('saved').textContent=conflict?'Other tab changed · save file':'Local save unavailable · save file';}
  }
  function backup(){
    previous=structuredClone(draft);
    try{localStorage.setItem(backupSlot,JSON.stringify(previous));}catch{}
  }
  function install(next,remember=true){
    const p=G.validate(next);
    if(remember)backup();
    draft=next;parsed=p;active=0;persist();draw();view(false);
  }
  function el(tag,cls,txt){const node=document.createElement(tag);if(cls) node.className=cls;if(txt!==undefined)node.textContent=txt;return node;}
  function pad(n){return String(n).padStart(2,'0');}
  function resize(ta){ta.style.height='auto';ta.style.height=ta.scrollHeight+'px';}
  function count(){$('draftcount').textContent=draft.rows.filter(r=>r.body.length).length+' / '+draft.rows.length+' openings written';}
  function detail(){
    const r=draft.rows[active],t=parsed.tokens[active];
    $('linetitle').textContent='Line '+pad(active+1);
    $('location').textContent='Source L'+t.line+' · word '+t.word;
    $('activeword').textContent=t.raw;
    $('tail').value=r.tail;$('gap').checked=r.join===' ';
    $('stanza').checked=r.before;$('stanza').disabled=active===0;
    $('up').disabled=active===0;$('down').disabled=active===draft.rows.length-1;
  }
  function select(i){
    active=i;
    document.querySelectorAll('.line').forEach((row,j)=>row.classList.toggle('active',i===j));
    detail();
  }
  function draw(){
    $('heading').textContent=draft.title||'Untitled poem';
    $('quote').textContent=parsed.clean;$('credit').textContent=draft.credit||'Source credit pending';
    $('linecount').textContent=draft.rows.length+' lines';
    $('undo').hidden=!previous;
    $('lines').replaceChildren();
    draft.rows.forEach((r,i)=>{
      const line=el('div','line'+(r.before?' stanza':''));
      const num=el('span','n',pad(i+1));
      const body=el('textarea','body');body.rows=1;body.maxLength=1500;body.value=r.body;body.placeholder='Write an opening…';
      body.setAttribute('aria-label','Line '+(i+1)+' opening');body.addEventListener('focus',()=>select(i));
      body.addEventListener('input',()=>{
        const normalized=body.value.replace(/[\r\n]+/g,' ');
        if(body.value!==normalized)body.value=normalized;
        r.body=normalized;resize(body);count();persist();
      });
      body.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.isComposing){e.preventDefault();document.querySelectorAll('.body')[i+1]?.focus();}});
      const ending=el('button','end',parsed.tokens[i].stem+r.tail);
      ending.setAttribute('aria-label','Edit line '+(i+1)+' ending '+parsed.tokens[i].raw);
      ending.addEventListener('click',()=>{select(i);$('tail').focus();});
      line.append(num,body,ending);$('lines').append(line);
    });
    select(active);count();requestAnimationFrame(()=>document.querySelectorAll('.body').forEach(resize));
  }
  window.addEventListener('resize',()=>document.querySelectorAll('.body').forEach(resize));
  function proof(){
    const readings=G.readings(draft);
    $('proof-title').textContent=draft.title||'Untitled poem';
    $('verse').replaceChildren();
    draft.rows.forEach((r,i)=>{
      const v=el('div','poemline'+(r.before?' stanza':''));
      v.append(document.createTextNode(r.body?r.body+r.join:''),el('em','',parsed.tokens[i].stem+r.tail));
      $('verse').append(v);
    });
    $('extracted').textContent=readings.terminal;
    $('proofcredit').textContent=draft.credit||'Source credit pending';
  }
  function view(isProof){
    $('workspace').hidden=isProof;$('proof').hidden=!isProof;
    $('write').setAttribute('aria-pressed',String(!isProof));$('read').setAttribute('aria-pressed',String(isProof));
    if(isProof)proof();else requestAnimationFrame(()=>document.querySelectorAll('.body').forEach(resize));
  }
  $('read').onclick=$('read2').onclick=()=>view(true);
  $('write').onclick=$('back').onclick=()=>view(false);
  window.addEventListener('beforeprint',proof);
  $('print').onclick=()=>window.print();
  $('tail').addEventListener('input',()=>{
    if(!/^\p{P}*$/u.test($('tail').value)){
      $('tail').value=draft.rows[active].tail;report('Use punctuation only. The ending stays locked.');return;
    }
    draft.rows[active].tail=$('tail').value;
    document.querySelectorAll('.end')[active].textContent=parsed.tokens[active].stem+$('tail').value;
    report('');persist();
  });
  $('gap').onchange=()=>{draft.rows[active].join=$('gap').checked?' ':'';persist();};
  $('stanza').onchange=()=>{draft.rows[active].before=$('stanza').checked;document.querySelectorAll('.line')[active].classList.toggle('stanza',draft.rows[active].before);persist();};
  function swap(dir){
    const target=active+dir;G.transpose(draft,active,target);active=target;
    persist();draw();report('Opening moved to line '+(active+1)+'.');
  }
  $('up').onclick=()=>swap(-1);$('down').onclick=()=>swap(1);
  let assignments=null, pending=null, destination=0;
  function nextDraft(){
    return G.create($('inputsource').value,$('mode').value,$('namefield').value,$('creditfield').value);
  }
  function plannedRevision(){
    const next=nextDraft(), mode=$('retain').value;
    if(mode==='manual' && !assignments)assignments=G.revise(draft,structuredClone(next)).oldForNew;
    return G.revise(draft,next,mode,assignments);
  }
  function previewRevision(){
    $('arrangewrap').hidden=operation!=='source' || $('retain').value!=='manual';
    if(operation!=='source')return;
    try{
      const plan=plannedRevision();
      const displaced=plan.unused.filter(x=>x.body);
      const detail=displaced.map(x=>'L'+x.line+' «'+x.body+' … '+x.anchor+'»').join(' · ');
      $('formhint').textContent=plan.matched+' retained, '+plan.added+' new. '+(detail?'Previous draft keeps: '+detail:'No written opening displaced.');
      $('arrange').disabled=false;
    }catch(err){$('formhint').textContent=err.message;$('arrange').disabled=true;}
  }
  for(const id of ['inputsource','mode'])$(id).addEventListener('input',()=>{
    if(assignments)$('resetnote').textContent='The passage changed. Placements start again from matching end words.';
    assignments=null;previewRevision();
  });
  $('retain').addEventListener('input',previewRevision);
  function option(value,label){
    const o=el('option','',label);o.value=value;return o;
  }
  function placementPreview(){
    const next=nextDraft();
    const plan=G.revise(draft,next,'manual',pending);
    const tokens=G.validate(next).tokens;
    $('destination').replaceChildren(...next.rows.map((r,j)=>option(j,'Line '+(j+1)+' · '+r.anchor)));
    $('destination').value=destination;
    const menu=[option('blank','Leave this opening unwritten')];
    draft.rows.forEach((r,i)=>{
      const used=pending.indexOf(i);
      const where=used<0?'available':'at new '+(used+1);
      const preview=r.body.length>38?r.body.slice(0,38)+'…':r.body;
      menu.push(option(i,'Old '+(i+1)+' ['+r.anchor+'] · '+(preview||'(empty)')+' · '+where));
    });
    $('origin').replaceChildren(...menu);$('origin').value=pending[destination]??'blank';
    const row=next.rows[destination];
    $('previewline').replaceChildren(document.createTextNode(row.body?row.body+row.join:''),el('em','',tokens[destination].stem+row.tail));
    $('placement-status').textContent=plan.matched+' assigned · '+plan.unused.length+' original lines unassigned';
    $('sequence').replaceChildren(...next.rows.map((r,j)=>{
      const item=el('li');const link=el('button','',pad(j+1)+' · '+r.anchor);
      link.type='button';link.setAttribute('aria-pressed',String(j===destination));
      link.onclick=()=>{destination=j;placementPreview();$('origin').focus();};
      const from=pending[j];item.append(link,el('span','',from===null?'Unwritten':'Old '+(from+1)+' · '+(r.body||'(empty)')));
      return item;
    }));
  }
  $('arrange').onclick=()=>{
    plannedRevision();pending=assignments.slice();destination=0;
    placementPreview();$('placement').showModal();$('destination').focus();
  };
  $('destination').onchange=()=>{destination=Number($('destination').value);placementPreview();};
  $('origin').onchange=()=>{
    const chosen=$('origin').value==='blank'?null:Number($('origin').value);
    const previous=pending[destination];
    const other=chosen===null?-1:pending.indexOf(chosen);
    if(other>=0)pending[other]=previous;
    pending[destination]=chosen;placementPreview();
  };
  $('discard-placement').onclick=()=>$('placement').close();
  $('keep-placement').onclick=()=>{
    assignments=pending.slice();$('placement').close();$('resetnote').textContent='Placements ready. Apply changes to revise the manuscript.';
    previewRevision();
  };
  function setup(action){
    operation=action;const fresh=action==='new';
    assignments=null;$('resetnote').textContent='';
    $('dialogtitle').textContent=fresh?'New draft':action==='rename'?'Edit title and credit':'Revise the source';
    $('namefield').value=fresh?'':draft.title;$('inputsource').value=fresh?'':draft.source;
    $('mode').value=fresh?'words':draft.mode;$('creditfield').value=fresh?'':draft.credit;
    for(const id of ['inputsource','mode']) $(id).parentElement.hidden=action==='rename';
    document.querySelector('#setup .hint').hidden=action==='rename';
    $('retainlabel').hidden=action!=='source';$('retain').value='anchors';
    $('formhint').textContent=fresh?'Your current draft will be available under Restore previous draft.':'';
    previewRevision();
    $('formerror').textContent='';$('apply').textContent=fresh?'Create draft':'Apply changes';
    $('setup').showModal();$(action==='source'?'inputsource':'namefield').focus();
  }
  $('new').onclick=()=>setup('new');$('source').onclick=()=>setup('source');$('rename').onclick=()=>setup('rename');
  $('cancel').onclick=()=>$('setup').close();
  $('editorform').onsubmit=e=>{
    e.preventDefault();
    try{
      if(operation==='rename'){
        draft.title=$('namefield').value;draft.credit=$('creditfield').value;persist();draw();
      }else{
        const next=operation==='source'?plannedRevision().draft:
          G.create($('inputsource').value,$('mode').value,$('namefield').value,$('creditfield').value);
        install(next);
      }
      $('setup').close();report('');
    }catch(err){$('formerror').textContent=err.message;}
  };
  $('undo').onclick=()=>{if(previous){const old=previous;install(old);report('Restored the previous draft.');}};
  function download(suffix,text,type){
    let name=(draft.title||'untitled').replace(/[<>:"/\\|?*\x00-\x1F]/g,'-').slice(0,85);
    const anchor=el('a');anchor.href=URL.createObjectURL(new Blob([text],{type}));anchor.download=name+suffix;anchor.click();setTimeout(()=>URL.revokeObjectURL(anchor.href),1500);
  }
  $('save').onclick=()=>{download('.lastwords.json',JSON.stringify(draft,null,2)+'\n','application/json');report('Editable draft file prepared.');};
  $('export').onclick=()=>{
    const {surface,terminal}=G.readings(draft);
    download('.txt',[draft.title,'',surface,'','— Read down the endings —',terminal,'',draft.credit].join('\n')+'\n','text/plain;charset=utf-8');
    report('Both readings prepared as plain text.');
  };
  $('open').onclick=()=>$('file').click();
  $('file').onchange=async()=>{
    const file=$('file').files[0];if(!file)return;
    try{
      if(file.size>2500000)throw Error('Draft file exceeds 2.5 MB.');
      const next=JSON.parse(await file.text());install(next);report('Opened '+file.name+'.');
    }catch(err){report('Could not open file. '+err.message);}
    $('file').value='';
  };
  draw();
})();
