'use strict';
function roundSteps(record) {
  const steps=[];
  for(const [i,r] of record.rounds.entries()) {
    const rows=actions(r);
    for (const [j,action] of rows.entries()) {
      steps.push({r:i, j, action, ruling:!!r.result && j===rows.length-1});
    }
  }
  return steps;
}
function openRecord(record, fromFile) {
  const steps=roundSteps(record);
  let cursor=steps.length-1;
  const frame='<div class="reader-tools"><label class="field">Round<select id="readRound"></select></label><label class="field">Jump to a ruling<select id="readRuling"></select></label></div>'+
    '<article class="frame" aria-live="polite"><div id="readCount" class="eyebrow"></div><div id="readFrag"></div><h3 id="readActor"></h3><div id="readInfo"></div><div id="readScore"></div></article>'+
    '<div class="stepper"><button class="alt" id="previous">Previous action</button><button class="alt" id="forward">Next action</button></div>';
  openDialog(fromFile?'Verified file':'Match record',record.finished?'Final transcript':'Match transcript',
    '<p>'+(record.finished?'Every sealed witness is now open.':'Only challenged witnesses can be opened during play.')+'</p>'+
    (steps.length?frame:'<p>No actions have been played.</p>')+
    '<div class="fileTools">'+(record.finished?'<a id="save" class="save" download="ghost-deposition.json">Download record</a>':'')+
    '<label class="field" for="openFile">Open a saved match<input id="openFile" type="file" accept=".json,application/json"></label><p id="fileError" role="alert"></p></div>');
  function paint() {
    const step=steps[cursor], r=record.rounds[step.r], a=step.action;
    $('readRound').value=String(step.r);
    $('readRuling').value=step.ruling?String(cursor):'';
    $('readCount').textContent='ROUND '+pad(step.r+1)+' / ACTION '+pad(step.j+1)+' OF '+pad(r.moves.length+(r.result && r.result.reason!=='terminal'?1:0));
    $('readFrag').textContent=a.prefix;
    $('readActor').textContent=moveLabel(a,record.names)+'.';
    let info='';
    if(a.kind==='letter') info=record.finished?'Sealed witness: '+(a.proof||'(blank)')+'.':'Witness sealed.';
    if(step.ruling) info+=(info?' ':'')+verdict(r,record.names);
    $('readInfo').textContent=info;
    const score=step.ruling?r.result.score:(record.rounds[step.r-1]?.result.score || [0,0]);
    $('readScore').replaceChildren('Penalties after action · ');
    record.names.forEach((name,i)=>{
      if(i) $('readScore').append(' / ');
      const total=document.createElement('span');
      total.textContent=name+' '+score[i];
      $('readScore').append(total);
    });
    $('previous').disabled=cursor===0;
    $('forward').disabled=cursor===steps.length-1;
  }
  if(steps.length) {
    for (const [i,r] of record.rounds.entries()) {
      if(r.moves.length) $('readRound').add(new Option('Round '+pad(i+1),String(i)));
    }
    $('readRuling').add(new Option('Select a decision',''));
    steps.forEach((s,index)=>{
      if(s.ruling) {
        const label=s.action.kind==='challenge'?'Challenge':'Word completed';
        $('readRuling').add(new Option('R'+pad(s.r+1)+' · '+label+' · '+s.action.prefix,String(index)));
      }
    });
    $('readRound').onchange=()=>{cursor=steps.findIndex(s=>s.r===Number($('readRound').value));paint();};
    $('readRuling').onchange=()=>{if($('readRuling').value!=='')cursor=Number($('readRuling').value);paint();};
    $('previous').onclick=()=>{if(cursor>0)cursor--;paint();};
    $('forward').onclick=()=>{if(cursor<steps.length-1)cursor++;paint();};
    paint();
  }
  if(record.finished) {
    const url=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:'application/json'}));
    $('save').href=url;
    $('dialog').addEventListener('close',()=>URL.revokeObjectURL(url),{once:true});
  }
  const picker=$('openFile');
  picker.onchange=async()=>{
    const file=picker.files[0];
    if(!file) return;
    $('fileError').textContent='';
    try {
      if(file.size>8*1024*1024) throw new Error('The import limit is 8 MiB.');
      let data;
      try {data=JSON.parse(await file.text());} catch {throw new Error('Choose a readable JSON file.');}
      if(!data || typeof data!=='object' || Array.isArray(data)) throw new Error('Choose a completed match record.');
      const verified=await request('/verify',data);
      if($('dialog').open && picker===$('openFile')) openRecord(verified,true);
    } catch(e) {
      if(picker===$('openFile')) $('fileError').textContent='Record could not be opened. '+e.message;
    } finally {picker.value='';}
  };
}
