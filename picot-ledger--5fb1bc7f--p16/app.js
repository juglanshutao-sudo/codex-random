'use strict';
(() => {
  const el=id=>document.getElementById(id), escape=Drawing.esc, key='picot-ledger-v1-workspace';
  let drafts={}, active='tideflower', model, current=1, timer;
  try {const old=JSON.parse(localStorage.getItem(key)||'{}');if(old.drafts&&typeof old.drafts==='object') drafts=old.drafts;if(Object.hasOwn(Samples,old.active)||old.active==='custom') active=old.active;} catch {}
  function remember(){drafts[active]=el('source').value;try {localStorage.setItem(key,JSON.stringify({active,drafts}));}catch{el('notice').textContent='浏览器未保存草稿，可用“保存记谱”下载文件。';}}
  function drawStep(){
    const s=model.steps[current-1],rw=s.kind==='RW',face=Picot.faceName(s.face);
    el('step').value=current;el('step-count').textContent=current+' / '+model.steps.length;
    el('back').disabled=current===1;el('next').disabled=current===model.steps.length;
    el('chart').innerHTML=Drawing.shape(model,current);
    let detail='<div class="step-head"><h3>'+escape(rw?'翻面 RW':(s.kind==='R'?'环 ':'链 ')+s.id)+'</h3><span class="face">'+face+(rw?' → '+Picot.faceName(1-s.face):'施工')+'</span></div>';
    if(rw) detail+='<p class="needle">RW</p><p>把手中作品翻过来。下一单元从'+Picot.faceName(1-s.face)+'施工。</p>';
    else {
      detail+='<p class="needle">'+escape(s.tokens.join(' '))+'</p><p class="meta">'+s.ds+' 双针 · '+Picot.loc(s)+' · '+(s.kind==='R'?'末尾拉紧梭线收环':'完成弧链')+'</p><ul class="event-list">';
      for(const e of s.events.filter(e=>e.kind==='join'||e.kind==='picot')){
        detail+='<li>'+escape(e.kind==='join'?Picot.witness(e):'第 '+e.after+' 双针后留 '+e.value+'（E'+e.event+'）')+'</li>';
      }
      detail+='</ul>';
    }
    el('detail').innerHTML=detail;
  }
  function compile(){
    clearTimeout(timer);remember();const warnings=el('warnings');warnings.replaceChildren();
    try{model=Picot.compile(el('source').value);}catch(e){
      model=null;el('title').textContent='记谱待修';el('note').textContent='在编辑器中检查下方标出的行。';el('work').hidden=true;el('editor').hidden=false;
      warnings.textContent=e.message;return;
    }
    const m=model;current=Math.min(current,m.steps.length);
    el('title').textContent=m.title;el('note').textContent=m.note||'未填写材料说明';el('finish').textContent=m.finish||'未填写收尾说明';
    el('work').hidden=false;el('svg').disabled=!!m.errors.length;
    if(m.errors.length)warnings.innerHTML='<strong>'+m.errors.length+' 个接点需要修正</strong>'+m.errors.map(j=>'<p>'+escape(Picot.witness(j))+'</p>').join('');
    el('step').innerHTML=m.steps.map(s=>'<option value="'+s.num+'">#'+s.num+'　'+escape(s.kind==='RW'?'翻面 RW':(s.kind==='R'?'环 ':'链 ')+s.id)+'　·　'+Picot.faceName(s.face)+'</option>').join('');
    const unitList=Array.from(m.units.values());
    el('metrics').innerHTML=[[unitList.filter(s=>s.kind==='R').length,'个环'],[unitList.filter(s=>s.kind==='C').length,'条链'],[m.ds,'双针'],[m.defs.size,'耳圈'],[m.joins.length,'接点']].map(([v,k])=>'<div><strong>'+v+'</strong><span>'+k+'</span></div>').join('');
    el('join-count').textContent=' · '+m.joins.length+' 处';
    el('joins').innerHTML=m.joins.length?m.joins.map(j=>'<p>'+escape(Picot.witness(j))+'</p>').join(''):'没有接点。';
    el('all').innerHTML=m.steps.map(s=>'<li>'+escape(Drawing.detail(s))+'　<small>'+Picot.loc(s)+'</small></li>').join('');
    drawStep();
  }
  function load(name,source){
    active=name;el('library').value=name;el('source').value=source;current=1;el('notice').textContent='';compile();
  }
  function setStep(value){if(!model)return;current=Math.max(1,Math.min(model.steps.length,value));drawStep();}
  function download(file,body,type){
    const a=document.createElement('a'),url=URL.createObjectURL(new Blob([body],{type}));
    a.href=url;a.download=file;a.click();setTimeout(()=>URL.revokeObjectURL(url),1500);
  }
  function filename(){return (model?.title||'图样草稿').replace(/[<>:"/\\|?*\x00-\x1F]/g,'_').slice(0,64);}
  el('step').onchange=e=>setStep(+e.target.value);el('next').onclick=()=>setStep(current+1);el('back').onclick=()=>setStep(current-1);
  el('chart').onclick=e=>{const s=e.target.closest('[data-step]');if(s)setStep(+s.dataset.step);};
  el('source').oninput=()=>{remember();clearTimeout(timer);timer=setTimeout(compile,180);};
  el('edit').onclick=()=>{el('editor').hidden=false;el('source').focus();};
  el('hide-code').onclick=()=>{el('editor').hidden=true;el('edit').focus();};
  el('check').onclick=()=>{compile();el('notice').textContent=model&&!model.errors.length?'核对完成，全谱接点均有在先出处。':'';};
  el('library').onchange=e=>{const id=e.target.value;remember();load(id,drafts[id]??Samples[id]);};
  el('save').onclick=()=>{compile();download(filename()+'.picot',el('source').value,'text/plain;charset=utf-8');};
  el('svg').onclick=()=>{compile();if(model&&!model.errors.length)download(filename()+'.svg',Drawing.sheet(model),'image/svg+xml;charset=utf-8');};
  el('open').onclick=()=>el('upload').click();
  el('upload').onchange=async e=>{const f=e.target.files[0];if(!f)return;
    try{if(f.size>320000)throw Error('文件过大，记谱限 80000 字符');const body=await f.text();if(body.length>80000)throw Error('文件超过 80000 字符');load('custom',body);el('notice').textContent='已打开 '+f.name;}catch(err){el('notice').textContent=err.message;}finally{e.target.value='';}
  };
  load(active,drafts[active]??Samples[active]??Samples.tideflower);
})();
