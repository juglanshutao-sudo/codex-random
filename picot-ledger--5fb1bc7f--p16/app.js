'use strict';
(() => {
  const el=id=>document.getElementById(id), escape=Drawing.esc, key='picot-ledger-v1-workspace';
  let drafts={}, active='tideflower', model, current=1, timer;
  const imported = id => /^custom(?:-[1-9]\d*)?$/.test(id);
  try {
    const old=JSON.parse(localStorage.getItem(key)||'{}');
    if(old.drafts && typeof old.drafts==='object') {
      for(const [id,score] of Object.entries(old.drafts)) {
        if((Object.hasOwn(Samples,id)||imported(id)) && typeof score==='string') drafts[id]=score;
      }
    }
    if(Object.hasOwn(Samples,old.active)||Object.hasOwn(drafts,old.active)) active=old.active;
  } catch {}
  function describeDraft(id) {
    const label=drafts[id].match(/^\s*title[ \t]+([^#\r\n]+)/m)?.[1].trim() || '未命名草稿';
    return '自编 '+(id.split('-')[1]||1)+' · '+label.slice(0,50);
  }
  function refreshOption(id) {
    if(!imported(id))return;
    const library=el('library');
    let option=Array.from(library.options).find(o=>o.value===id);
    if(!option) {option=new Option('',id);library.add(option);}
    option.textContent=describeDraft(id);
  }
  for(const id of Object.keys(drafts)) refreshOption(id);
  function remember(){
    drafts[active]=el('source').value;
    refreshOption(active);
    try {localStorage.setItem(key,JSON.stringify({active,drafts}));}
    catch {el('notice').textContent='浏览器未保存草稿，可用“保存记谱”下载文件。';}
  }
  function openScore(body,filename) {
    const existing=Object.keys(drafts).find(id=>imported(id)&&drafts[id]===body);
    let id=existing||'custom',n=1;
    while(!existing&&Object.hasOwn(drafts,id)) id='custom-'+(++n);
    drafts[id]=body;
    refreshOption(id);
    load(id,body);
    el('notice').textContent=existing?'已打开相同内容的草稿 · '+filename:'已另存为 '+describeDraft(id)+' · '+filename;
  }
  let trace=null,compiledSource=null;
  function traceJoin(eventId,view='use'){
    const join=model?.events[eventId-1];
    if(join?.kind!=='join')return;
    if(view==='origin'&&join.status!=='ok')return;
    trace={join,ear:join.target?.value||null,view};
    current=view==='origin'?join.target.step:join.step;
    drawStep();
  }
  function traceEar(key){
    const ear=model?.defs.get(key);
    if(!ear)return;
    const join=trace?.join?.status==='ok' && trace.join.value===key ? trace.join : null;
    trace={join,ear:key,view:'origin'};
    current=ear.step;drawStep();
  }
  function position(e){
    return '#'+e.step+' '+model.steps[e.step-1].id+' · '+Picot.faceName(e.face)+' · E'+e.event+'（记号'+e.index+'）';
  }
  function renderTrace(){
    const panel=el('trace');
    panel.hidden=!trace;
    if(!trace){panel.replaceChildren();return;}
    const {join,ear,view}=trace,origin=model.defs.get(ear);
    const parts=['<div class="trace-title"><strong>'+escape(join?'接点 '+join.value:'耳圈 '+ear)+'</strong><button data-clear>收起</button></div>'];
    if(join){
      parts.push('<p><b class="use-symbol">◆</b> 接入　'+escape(position(join))+'</p>');
      if(join.status==='ok')parts.push('<p><b class="origin-symbol">○</b> 出处　'+escape(position(origin))+'</p>');
      else parts.push('<p class="bad-trace">'+(origin?'○ 未来声明　'+escape(position(origin))+'，此刻尚未形成。':'全谱无此耳圈，无法定位出处。')+'</p>');
      parts.push('<div class="trace-actions"><button data-to="use">'+(view==='origin'?'返回接入':'看接入针序')+' #'+join.step+' · E'+join.event+'</button>');
      if(join.status==='ok'&&view!=='origin')parts.push('<button data-to="origin">看耳圈出处 #'+origin.step+' →</button>');
      parts.push('</div>');
    } else parts.push('<p><b class="origin-symbol">○</b> 形成　'+escape(position(origin))+'</p>');
    if(view==='origin'){
      const uses=model.joins.filter(j=>j.status==='ok'&&j.value===ear);
      parts.push('<p class="branch-title">'+(uses.length?'从此耳圈接出的施工步骤（'+uses.length+'）':'该耳圈没有后续接入')+'</p>');
      for(const j of uses)parts.push('<button class="branch" data-branch="'+j.event+'">第'+j.use+'次接入 → #'+j.step+' '+escape(model.steps[j.step-1].id)+' · E'+j.event+' · 记号'+j.index+'</button>');
    }
    panel.innerHTML=parts.join('');
  }
  function focusArea(id){
    const area=el(id);area.focus({preventScroll:true});
    if(matchMedia('(max-width:665px)').matches){
      const section=area.closest('section');
      section.scrollIntoView({block:'start'});
    }
  }
  function drawStep(){
    const s=model.steps[current-1],rw=s.kind==='RW',face=Picot.faceName(s.face);
    el('step').value=current;el('step-count').textContent=current+' / '+model.steps.length;
    el('back').disabled=current===1;el('next').disabled=current===model.steps.length;
    el('chart').innerHTML=Drawing.shape(model,current,trace);
    const highlight=trace?.view==='origin'?model.defs.get(trace.ear):trace?.join;
    let detail='<div class="step-head"><h3>'+escape(rw?'翻面 RW':(s.kind==='R'?'环 ':'链 ')+s.id)+'</h3><span class="face">'+face+(rw?' → '+Picot.faceName(1-s.face):'施工')+'</span></div>';
    if(rw) detail+='<p class="needle">RW</p><p>把手中作品翻过来。下一单元从'+Picot.faceName(1-s.face)+'施工。</p>';
    else {
      detail+='<p class="needle">'+s.tokens.map((t,i)=>highlight?.step===s.num&&highlight.index===i+1?'<mark class="focused-token">'+escape(t)+'</mark>':escape(t)).join(' ')+'</p><p class="meta">'+s.ds+' 双针 · '+Picot.loc(s)+' · '+(s.kind==='R'?'末尾拉紧梭线收环':'完成弧链')+'</p><ul class="event-list">';
      for(const e of s.events.filter(e=>e.kind==='join'||e.kind==='picot')){
        if(e.kind==='join')detail+='<li><button class="ref-link" data-track="'+e.event+'">在图中查 E'+e.event+' ↗</button> '+escape(Picot.witness(e))+'</li>';
        else detail+='<li>第 '+e.after+' 双针后留 <button class="ref-link" data-ear="'+escape(e.value)+'">'+escape(e.value)+'</button>（E'+e.event+'）</li>';
      }
      detail+='</ul>';
    }
    if(trace?.view==='origin' && trace.join)detail+='<button class="return-ref" data-return="'+trace.join.event+'">← 返回接入 #'+trace.join.step+' · E'+trace.join.event+'</button>';
    el('detail').innerHTML=detail;renderTrace();
  }
  function compile(){
    clearTimeout(timer);remember();const warnings=el('warnings');warnings.replaceChildren();
    const source=el('source').value;
    if(compiledSource!==source){trace=null;compiledSource=source;}
    try{model=Picot.compile(source);}catch(e){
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
    el('joins').innerHTML=m.joins.length?m.joins.map(j=>'<p><button class="ref-link" data-track="'+j.event+'">查 E'+j.event+' ↗</button> '+escape(Picot.witness(j))+'</p>').join(''):'没有接点。';
    el('all').innerHTML=m.steps.map(s=>'<li>'+escape(Drawing.detail(s))+'　<small>'+Picot.loc(s)+'</small></li>').join('');
    drawStep();
  }
  function load(name,source){
    trace=null;active=name;el('library').value=name;el('source').value=source;current=1;el('notice').textContent='';compile();
  }
  function setStep(value){if(!model)return;trace=null;current=Math.max(1,Math.min(model.steps.length,value));drawStep();}
  function download(file,body,type){
    const a=document.createElement('a'),url=URL.createObjectURL(new Blob([body],{type}));
    a.href=url;a.download=file;a.click();setTimeout(()=>URL.revokeObjectURL(url),1500);
  }
  function filename(){return (model?.title||'图样草稿').replace(/[<>:"/\\|?*\x00-\x1F]/g,'_').slice(0,64);}
  el('step').onchange=e=>setStep(+e.target.value);el('next').onclick=()=>setStep(current+1);el('back').onclick=()=>setStep(current-1);
  function fromLedger(e){
    const b=e.target.closest('button');if(!b)return;
    if(b.dataset.return){traceJoin(+b.dataset.return);focusArea('detail');return;}
    if(b.dataset.track)traceJoin(+b.dataset.track);
    else if(b.dataset.ear)traceEar(b.dataset.ear);
    else return;
    focusArea('trace');
  }
  el('detail').onclick=fromLedger;el('joins').onclick=fromLedger;
  el('chart').onclick=e=>{
    const b=e.target.closest('[data-picot],[data-join],[data-step]');if(!b)return;
    if(b.dataset.picot)traceEar(b.dataset.picot);
    else if(b.dataset.join)traceJoin(+b.dataset.join);
    else setStep(+b.dataset.step);
  };
  el('trace').onclick=e=>{
    const b=e.target.closest('button');if(!b||!trace)return;
    if(b.hasAttribute('data-clear')){trace=null;drawStep();el('step').focus();return;}
    if(b.dataset.branch)traceJoin(+b.dataset.branch);
    else if(b.dataset.to)traceJoin(trace.join.event,b.dataset.to);
    focusArea('detail');
  };
  el('source').oninput=()=>{remember();clearTimeout(timer);timer=setTimeout(compile,180);};
  el('edit').onclick=()=>{el('editor').hidden=false;el('source').focus();};
  el('hide-code').onclick=()=>{el('editor').hidden=true;el('edit').focus();};
  el('check').onclick=()=>{compile();el('notice').textContent=model&&!model.errors.length?'核对完成，全谱接点均有在先出处。':'';};
  el('library').onchange=e=>{const id=e.target.value;remember();load(id,drafts[id]??Samples[id]);};
  el('save').onclick=()=>{compile();download(filename()+'.picot',el('source').value,'text/plain;charset=utf-8');};
  el('svg').onclick=()=>{compile();if(model&&!model.errors.length)download(filename()+'.svg',Drawing.sheet(model),'image/svg+xml;charset=utf-8');};
  el('open').onclick=()=>el('upload').click();
  el('upload').onchange=async e=>{const f=e.target.files[0];if(!f)return;
    try{if(f.size>320000)throw Error('文件过大，记谱限 80000 字符');const body=await f.text();if(body.length>80000)throw Error('文件超过 80000 字符');openScore(body,f.name);}catch(err){el('notice').textContent=err.message;}finally{e.target.value='';}
  };
  load(active,drafts[active]??Samples[active]??Samples.tideflower);
})();
