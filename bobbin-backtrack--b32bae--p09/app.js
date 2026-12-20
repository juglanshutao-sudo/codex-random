'use strict';
const $=id=>document.getElementById(id);
const esc=v=>String(v).replace(/[&<>"']/g,s=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[s]));
const clone=v=>JSON.parse(JSON.stringify(v));
const modeLabel={id:'线轴编号',color:'线色',topId:'上层线轴编号',topColor:'上层线色',direction:'越线方向'};
let c=clone(Samples.double), selected=null, result;
const notify=v=>{$('status').textContent=v;};
function stepName(step) {
  if(!step) return '起线';
  const m=result.plan[step-1];
  return m.name+' · 第 '+m.local+' 动作 '+m.op+'（全谱 '+step+'）';
}
function qName(q) {
  const m=result.plan[q.step-1], lane=q.mode==='id'||q.mode==='color'?'完成后第 '+q.slot+' 位':
    (m.op==='C'?'中间交叉':(q.slot===1?'左对交叉':'右对交叉'));
  return m.name+' · '+m.local+m.op+' · '+lane+'的'+modeLabel[q.mode];
}
const titleOf=h=>h.skip?'漏第 '+h.skip+' 步 '+result.plan[h.skip-1].op:'全对';
function opt(value,label,active=false){return '<option value="'+esc(value)+'"'+(active?' selected':'')+'>'+esc(label)+'</option>';}
function diagram(h,overlay,first=1,last=result.plan.length,printing=false) {
  const plan=result.plan.slice(first-1,last), N=c.colors.length, W=480,H=110+plan.length*42;
  const x=i=>119+i*(308/(N-1)), y=i=>50+i*42;
  const line=(a,b,cc,width,extra='')=>'<line x1="'+a[0]+'" y1="'+a[1]+'" x2="'+b[0]+'" y2="'+b[1]+'" stroke="'+cc+'" stroke-width="'+width+'" stroke-linecap="round" '+extra+'/>';
  const label=(tx,ty,v,size,color='#52594e',extra='')=>'<text x="'+tx+'" y="'+ty+'" font-size="'+size+'" fill="'+color+'" '+extra+'>'+esc(v)+'</text>';
  const at=(a,b,t)=>a.map((v,i)=>v+(b[i]-v)*t);
  let body=label(13,31,first===1?'起线':'段首线序',12);
  const startOrder=h.states[first-1];
  for(let i=0;i<N;i++){
    body+=line([x(i),40],[x(i),y(plan.length)+23],'#cbcbbf',0.9,'stroke-dasharray="2 4"');
    body+='<circle cx="'+x(i)+'" cy="26" r="11" fill="'+Lace.palette[c.colors[startOrder[i]]]+'"/>'+label(x(i),30,Lace.identity(startOrder[i]),13,'white','text-anchor="middle" font-weight="bold"');
    body+=line([x(i),38],[x(i),y(0)],Lace.palette[c.colors[startOrder[i]]],3.4);
  }
  plan.forEach((m,i)=>{
    const index=first-1+i,top=y(i),bottom=y(i+1),actual1=h.states[index],actual2=h.states[index+1];
    body+=line([8,bottom],[466,bottom],i+1===plan.length?'#979b8c':'#cacbbb',.8,'stroke-dasharray="2 4"');
    if(i===0 || m.local===1) body+=label(13,top+13,m.name.length>7?m.name.slice(0,7)+'…':m.name,12,'#545b51');
    body+=label(15,top+33,String(index+1).padStart(2,'0'),13,'#667063')+label(37,top+33,m.op,16,'#333e34','font-family="Georgia" font-weight="bold"');
    if(overlay){
      result.correct.states[index].forEach((id,j)=>{
        const end=result.correct.states[index+1].indexOf(id);
        body+=line([x(j),top],[x(end),bottom],'#7e8178',1.6,'stroke-dasharray="3 4"');
      });
    }
    actual1.forEach((id,j)=>{
      body+=line([x(j),top],[x(actual2.indexOf(id)),bottom],Lace.palette[c.colors[id]],3.8);
    });
    h.layers[index+1].forEach(cross=>{
      const a=[x(cross.overPos),top],b=[x(cross.underPos),bottom];
      body+=line(at(a,b,.38),at(a,b,.62),'#f0eee3',7.7)+line(at(a,b,.35),at(a,b,.65),Lace.palette[c.colors[cross.over]],3.8);
    });
    if(index+1===h.skip) body+=label(455,top+25,'漏',11,'#923e27','text-anchor="middle"');
  });
  body+=label(13,y(plan.length)+27,printing?'段末线序':'线尾位置',12);
  h.states[last].forEach((id,i)=>{
    body+=line([x(i),y(plan.length)],[x(i),y(plan.length)+12],Lace.palette[c.colors[id]],3.8);
    body+=label(x(i),y(plan.length)+29,printing?Lace.identity(id):i+1,13,'#444e43','text-anchor="middle"');
  });
  return '<div class="diagram-wrap"><svg class="diagram" viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+esc(overlay?'假设走线与计划叠图':'计划走线图')+'"'+(!printing&&plan.length>8?' style="min-height:'+Math.round(H*.76)+'px"':'')+'>'+body+'</svg></div>';
}
function record(q,value) {
  c.observations=c.observations.filter(o=>Lace.key(o)!==Lace.key(q));
  if(value!==null) c.observations.push({...q,value});
}
function render() {
  result=Lace.solve(c);
  if(!result.candidates.some(h=>h.skip===selected)) selected=null;
  const chosen=result.candidates.find(h=>h.skip===selected);
  $('caseName').textContent=c.title;
  $('chartTitle').textContent=chosen?'候选叠图 · '+titleOf(chosen):'计划走线图';
  $('chartMeta').textContent=c.title+'　/　'+c.pins.length+' 个针位　/　'+result.plan.length+' 个动作'+(chosen?'　·　虚线为计划，实线为候选':'');
  $('chart').innerHTML=diagram(chosen||result.correct,Boolean(chosen));
  $('legend').innerHTML=c.colors.map((v,i)=>'<span><i class="swatch" style="background:'+Lace.palette[v]+'"></i>'+Lace.identity(i)+' '+v+'</span>').join('');
  const last=result.plan.length;
  $('end-step').textContent='动作 '+last+' 之后';
  $('ends').innerHTML=c.colors.map((_,i)=>{
    const obs=c.observations.filter(o=>o.step===last&&o.slot===i+1&&['id','color'].includes(o.mode));
    const k=obs.length===1?obs[0].mode+'/'+obs[0].value:'';
    // Imported exercises may supply a number and a colour for the same tail.
    const both=obs.length>1;
    return '<div class="end"><label for="tail'+i+'">位置 '+(i+1)+'</label><select id="tail'+i+'" data-pos="'+(i+1)+'">'+
      (both?opt('combined',obs.map(o=>o.value).join(' · '),true):'')+opt('','未知',!both&&!k)+
      '<optgroup label="有标记的编号">'+c.colors.map((_,j)=>opt('id/'+Lace.identity(j),Lace.identity(j),k==='id/'+Lace.identity(j))).join('')+'</optgroup>'+
      '<optgroup label="可见的颜色">'+[...new Set(c.colors)].map(v=>opt('color/'+v,v,k==='color/'+v)).join('')+'</optgroup></select></div>';
  }).join('');
  const count=result.candidates.length;
  $('resultTitle').textContent=count?'保留 '+count+' 种可能':'当前假设无法解释';
  $('candidateHelp').hidden=!count;
  $('candidates').innerHTML=result.candidates.map(h=>'<button class="candidate" data-history="'+h.skip+'" aria-pressed="'+(h.skip===selected)+'">'+esc(titleOf(h))+' ↗</button>').join('');
  const next=result.next;
  let copy,desc,action='';
  if(!count){
    const audit=Lace.conflicts(c,result);
    copy='至少有 '+audit.minimum+' 项记录需要回看';
    desc='在全对或单漏假设内，有 '+audit.groups.length+' 组同样少改动的复核位置。多处漏步也可能产生冲突。';
    action='<button id="reviewConflicts" class="primary">比较复核位置 →</button>';
  }
  else if(count===1){copy=titleOf(result.candidates[0]);desc='只有这条历史符合已录证据。';action='<button id="inspectOnly" class="primary">查看叠图与反向卡</button>';}
  else if(next){copy='下一查　'+qName(next.q);desc='无论看到哪种结果，最多还剩 '+next.worst+' 种可能。';action='<button id="checkNext" class="primary">录入这项检查 →</button>';}
  else{copy='现有可见检查无法继续区分';desc='保留全部候选。若实物有新的可见位置，可在编辑针谱中添加可检查项。';}
  $('advice').innerHTML='<div class="advice-box"><p class="next-head">'+esc(copy)+'</p><p class="subtle">'+esc(desc)+'</p>'+action+'</div>';
  const more=c.observations.filter(o=>!(o.step===last&&['id','color'].includes(o.mode)));
  $('evidence').innerHTML=more.length?more.map(o=>'<div class="evidence-row"><span>'+esc(qName(o))+'　<b>'+esc(o.value)+'</b></span><button data-remove="'+esc(Lace.key(o))+'">撤回</button></div>').join(''):'<p class="subtle">尚未录入针位内的检查。</p>';
  $('foot-meta').textContent='最后确认点 · '+stepName(c.confirmed);
  $('undo').hidden=!chosen;
  $('printBook').innerHTML='';
  if(chosen) renderCards(chosen);
  if($('reviewConflicts')) $('reviewConflicts').onclick=openConflict;
  if($('checkNext')) $('checkNext').onclick=()=>openCheck(next.q);
  if($('inspectOnly')) $('inspectOnly').onclick=()=>{selected=result.candidates[0].skip;render();$('undo').scrollIntoView({block:'start'});};
}
function candidateBasis() {
  const count=result.candidates.length;
  return count===1?'按已录观测，仅此历史相容':'候选预演 · 仍有 '+count+' 条历史相容';
}
function skippedInstruction(card) {
  const lanes=card.op==='C'?['中间']:['左对','右对'];
  const recorded=lanes.map((lane,i)=>{
    const seen=c.observations.some(o=>o.step===card.step && o.slot===i+1 && o.value==='无交叉');
    return lane+'：'+(seen?'已观察无交叉':'未知');
  });
  return '按此候选略过。'+recorded.join('；')+'。';
}
function renderCards(h) {
  $('undoTitle').textContent='反向动作卡 · '+titleOf(h);
  const cards=Lace.reverseCards(c,h);
  const text=candidateBasis()+'。最后确认点为'+stepName(c.confirmed)+'。'+
    (cards.length?'逐步退到此处。':'全谱已确认，无待拆动作。');
  const rows=cards.map(r=>{
    const dir=r.skipped?skippedInstruction(r):r.crossings.map(v=>v.direction+'，把第 '+v.from+' 位的 '+v.over+' 越过 '+v.under+' 回到第 '+v.to+' 位').join('；')+'。';
    return '<li><b>'+esc(stepName(r.step))+'</b>　'+esc(dir)+'<small>退回后，从左到右　'+esc(r.after.join('　'))+'</small></li>';
  }).join('');
  $('undoBody').innerHTML='<p class="hint">'+esc(text)+'</p><ol class="cards">'+rows+'</ol><p class="subtle">已录证据　'+(c.observations.map(o=>esc(qName(o)+' = '+o.value)).join('　/　')||'无')+'</p>';
}
// Sheets follow physical undo order. Each page carries its own keyed diagram and the
// entry/exit thread orders, so cutting a page out does not lose its location.
function printSheets(selectedHistory) {
  const h=selectedHistory||result.correct, isUndo=Boolean(selectedHistory);
  const cards=new Map(isUndo?Lace.reverseCards(c,h).map(r=>[r.step,r]):[]);
  if(isUndo && !cards.size){
    return '<article class="print-sheet"><header><div>拆到哪一针　/　反向动作卡</div><div>第 1 / 1 页</div></header>'+
      '<h1>'+esc(c.title)+'</h1><div class="print-lead">全谱已确认，无待拆动作。</div><p>'+
      esc(candidateBasis()+'。最后确认点为'+stepName(c.confirmed)+'。')+'</p></article>';
  }
  const evidenceByStep=new Map();
  for(const o of c.observations){
    if(!evidenceByStep.has(o.step))evidenceByStep.set(o.step,[]);
    evidenceByStep.get(o.step).push(o);
  }
  const chunks=[];
  let steps=[],weight=0;
  const sequence=isUndo?cards.keys():result.plan.map((_,i)=>i+1);
  for(const n of sequence){
    const rows=evidenceByStep.get(n)||[];
    const cost=1+Math.ceil(rows.length/6)*.65+(result.plan[n-1].name.length>12?.45:0);
    if(steps.length && (steps.length===8 || weight+cost>9.5)){
      chunks.push(steps);steps=[];weight=0;
    }
    steps.push(n);weight+=cost;
  }
  chunks.push(steps);
  const order=n=>h.states[n].map(Lace.identity).join(' ');
  const shortMode={id:'位置/号',color:'位置/色',topId:'交叉/上层号',topColor:'交叉/上层色',direction:'交叉/方向'};
  return chunks.map((nums,i)=>{
    const hi=Math.max(...nums),lo=Math.min(...nums);
    const range=lo+'–'+hi;
    const row=n=>{
      const cStep=cards.get(n),m=result.plan[n-1];
      let instruction;
      if(!isUndo){
        instruction=h.layers[n].map(v=>v.direction+'：'+Lace.identity(v.over)+' 越过 '+Lace.identity(v.under)).join('　/　');
      }else if(cStep.skipped){
        instruction=skippedInstruction(cStep);
      }else{
        instruction=cStep.crossings.map(v=>v.direction+'：'+v.over+' 从位 '+v.from+' 越 '+v.under+' 至位 '+v.to).join('　/　');
      }
      const observed=evidenceByStep.get(n)||[];
      const groups=Lace.modes.map(mode=>{
        const items=observed.filter(q=>q.mode===mode);
        return items.length?shortMode[mode]+'　'+items.map(q=>q.slot+'='+q.value).join('、'):'';
      }).filter(Boolean);
      return '<tr><th scope="row">步 '+n+'　'+m.op+'<small>'+esc(m.name)+' · '+m.local+'</small></th><td>'+
        esc(instruction)+(groups.length?'<small>已录　'+esc(groups.join('　/　'))+'</small>':'')+'</td><td class="print-order">'+esc(order(isUndo?n-1:n))+'</td></tr>';
    };
    const context=isUndo?'本页从步 '+hi+' 的线序 <b>'+esc(order(hi))+'</b> 回看至步 '+(lo-1)+' 的线序 <b>'+esc(order(lo-1))+'</b>。':
      '本页从步 '+(lo-1)+' 的线序 <b>'+esc(order(lo-1))+'</b> 推演至步 '+hi+' 的线序 <b>'+esc(order(hi))+'</b>。';
    return '<article class="print-sheet"><header><div>拆到哪一针　/　'+(isUndo?'反向动作卡':'计划参考图')+'</div><div>第 '+(i+1)+' / '+chunks.length+' 页</div></header>'+
      '<h1>'+esc(c.title)+'</h1><div class="print-lead">'+esc(isUndo?titleOf(h)+'　·　'+candidateBasis():'计划走线，当前未选候选')+'　·　全谱 '+result.plan.length+' 步　·　图段 '+range+'</div>'+
      '<p>'+context+'最后确认点　'+esc(stepName(c.confirmed))+'。</p>'+
      diagram(h,isUndo,lo,hi,true)+'<p class="print-legend">'+(isUndo?'线图从上向下读，虚线为计划，实线为候选。表格按拆线次序排列。':'线图与表格均按计划顺序排列。')+
      esc(c.colors.map((v,j)=>Lace.identity(j)+' '+v).join('　'))+'</p>'+
      '<table><thead><tr><th>步号 / 针位</th><th>'+(isUndo?'反向越线':'计划越线')+'与本步观测</th><th>'+(isUndo?'步前线序':'步后线序')+'</th></tr></thead><tbody>'+nums.map(row).join('')+
      '</tbody></table></article>';
  }).join('');
}
function modal(title,body) {
  $('modalTitle').textContent=title;$('modalBody').onclick=null;$('modalBody').innerHTML=body;
  if(!$('modal').open) $('modal').showModal();
}
const closeModal=()=>$('modal').close();
$('close').onclick=closeModal;
$('modal').onclick=e=>{if(e.target===$('modal')){const r=$('modal').getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)closeModal();}};
$('ends').onchange=e=>{
  const slot=Number(e.target.dataset.pos); if(!slot||e.target.value==='combined') return;
  for(const mode of ['id','color']) record({step:result.plan.length,slot,mode},null);
  if(e.target.value){const [mode,value]=e.target.value.split('/');record({step:result.plan.length,slot,mode},value);}
  render();$('tail'+(slot-1)).focus();
};
$('evidence').onclick=e=>{
  const k=e.target.dataset.remove;if(!k)return;
  c.observations=c.observations.filter(o=>Lace.key(o)!==k);render();
};
$('candidates').onclick=e=>{
  if(!e.target.matches('[data-history]'))return;
  const id=Number(e.target.dataset.history);selected=selected===id?null:id;render();
  if(selected!==null&&matchMedia('(max-width:700px)').matches)$('chartTitle').scrollIntoView({block:'start'});
};
function locatorStrip(q){
  const m=result.plan[q.step-1],position=q.mode==='id'||q.mode==='color';
  let slots=[q.slot];
  if(!position) {
    const left=m.start+(m.op==='C'?1:2*(q.slot-1));
    slots=[left,left+1];
  }
  return '<div class="locator"><b>'+esc(m.name)+' · 全谱第 '+q.step+' 步 '+m.op+'</b><p>'+
    (position?'动作完成后的线位，从左向右数。':'观察高亮两根在本动作的交叉。')+'</p><div class="lane-map" aria-label="从左到右的位置">'+
    c.colors.map((_,i)=>'<span class="'+(slots.includes(i+1)?'active':'')+'">'+(i+1)+'</span>').join('')+'</div></div>';
}
function openConflict(){
  const audit=Lace.conflicts(c,result);
  if(!audit)return;
  const blocks=audit.groups.map((g,i)=>{
    const predictions=(o)=>[...new Set(g.histories.map(h=>Lace.observe(c,h,o)))].join(' 或 ');
    const list=g.mismatches.map(o=>'<div class="recheck"><p>'+esc(qName(o))+'<small>已记 '+esc(o.value)+'　·　此组历史需看到 '+esc(predictions(o))+'</small></p><button data-observation="'+esc(Lace.key(o))+'">回看此处</button></div>').join('');
    const prefix=g.prefix?'<div class="recheck"><p>最后确认点<small>已确认至全谱第 '+c.confirmed+' 步；此组含已确认区内的漏步。</small></p><button data-prefix>复核确认点</button></div>':'';
    return '<section class="conflict-group"><h3>复核方案 '+(i+1)+'</h3><p class="subtle">可能对应　'+esc(g.histories.map(titleOf).join('、'))+'</p>'+prefix+list+'</section>';
  }).join('');
  modal('比较冲突记录','<p>如果仍按全对或仅漏一步解释，至少须复核 <b>'+audit.minimum+' 项</b>。请在实物上辨认可见信息，再决定是否更改。每个观测和整段确认点各算一项。</p>'+blocks+
    '<p class="subtle">若现有记录都已复核无误，请检查多处漏步、错插针位或其他模型外情况。</p>');
  $('modalBody').onclick=e=>{
    const b=e.target.closest('[data-observation],[data-prefix]');
    if(!b)return;
    if(b.hasAttribute('data-prefix')){visibility();return;}
    const o=c.observations.find(v=>Lace.key(v)===b.dataset.observation);
    if(o) revisit(o);
  };
}
function revisit(o){
  modal('复核实物记录','<p>'+esc(qName(o))+'</p>'+locatorStrip(o)+'<label for="observedAgain">重新查看后，实际看到</label>'+
    '<select id="observedAgain">'+opt('','未知 / 撤回此项')+Lace.options(c,o).map(v=>opt(v,v,v===o.value)).join('')+'</select>'+
    '<div class="modal-actions"><button class="primary" id="applyAgain">保存复核结果</button><button id="backConflict">返回方案</button></div>');
  $('applyAgain').onclick=()=>{
    const {step,mode,slot}=o; record({step,mode,slot},$('observedAgain').value||null);
    closeModal();render();notify('已重新核对 · '+qName(o));
  };
  $('backConflict').onclick=openConflict;
}
function openCheck(preferred) {
  if(!c.checks.length){modal('录入针位检查','<p>这份小样没有开放针位内的检查。可在编辑针谱中增加实物上看得见的检查项。</p>');return;}
  modal('录入针位检查','<label for="which">可见的检查项</label><select id="which"></select><div id="checkMap"></div><label for="value">实物上看到的结果</label><select id="value"></select><div class="modal-actions"><button class="primary" id="commitCheck">保存观察</button></div>');
  $('which').innerHTML=c.checks.map((q,i)=>opt(i,qName(q),preferred&&Lace.key(preferred)===Lace.key(q))).join('');
  const update=()=>{
    const q=c.checks[+$('which').value],o=c.observations.find(v=>Lace.key(v)===Lace.key(q));
    $('checkMap').innerHTML=locatorStrip(q);
    $('value').innerHTML=opt('','未知 / 撤回此项',!o)+Lace.options(c,q).map(v=>opt(v,v,o&&o.value===v)).join('');
  };
  update();$('which').onchange=update;
  $('commitCheck').onclick=()=>{record(c.checks[+$('which').value],$('value').value||null);closeModal();render();};
}
$('manual').onclick=()=>openCheck();
function useCase(obj) {const next=clone(obj);Lace.validate(next);c=next;selected=null;render();}
$('library').onclick=()=>{
  const hints={double:'线尾 DCBA · 两处漏 C 的历史',cloth:'三步布针 · 单一漏步',mono:'四线同色 · 针位全遮挡',six:'三对线 · 交会窗口移动',conflicting:'同一尾序 · 两处记录相冲突'};
  modal('教学样本',Object.entries(Samples).map(([id,v])=>'<button class="library-item" data-sample="'+id+'">'+esc(v.title)+'<small>'+hints[id]+'</small></button>').join('')+'<p class="subtle">载入会替换桌面上的题目，可先保存当前记录。</p>');
  $('modalBody').onclick=e=>{const x=e.target.closest('[data-sample]');if(x){useCase(Samples[x.dataset.sample]);closeModal();notify('已打开样本 · '+c.title);}};
};
function editor() {
  modal('编辑针谱','<button id="design" class="library-item">针位、动作与线色<small>编辑每次相遇的两对线和计划动作串。</small></button><button id="visibility" class="library-item">可见检查与最后确认点<small>限定学员在实物上能检查的位置和信息。</small></button>');
  $('design').onclick=design;$('visibility').onclick=visibility;
}
$('setup').onclick=editor;
function design() {
  modal('针位、动作与线色','<label for="name">小样名称</label><input id="name" maxlength="64"><label for="num">起线根数</label><select id="num">'+[4,6,8,10,12].map(n=>opt(n,n,n===c.colors.length)).join('')+'</select><div class="cols" id="colorFields"></div><label for="pins">针位与动作，每针一行</label><p class="subtle">格式为 针名 | 最左位置 | 动作串。例如 第一针 | 1 | CTC。最左位置从 1 开始。</p><textarea id="pins"></textarea><p class="subtle">更改线色、根数或动作会清空这份题目的检查项和观测，确认点回到起线。</p><div class="form-error" role="alert" id="err"></div><div class="modal-actions"><button class="primary" id="apply">保存针谱</button><button id="back">返回</button></div>');
  $('name').value=c.title;$('pins').value=c.pins.map(p=>p.name+' | '+p.start+' | '+p.ops).join('\n');
  let colors=c.colors.slice();
  const update=()=>{
    colors=Array.from({length:+$('num').value},(_,i)=>colors[i]||'亚麻');
    $('colorFields').innerHTML=colors.map((v,i)=>'<div><label for="col'+i+'">线轴 '+Lace.identity(i)+'</label><select id="col'+i+'" data-i="'+i+'">'+Object.keys(Lace.palette).map(w=>opt(w,w,w===v)).join('')+'</select></div>').join('');
  };
  $('colorFields').onchange=e=>{colors[+e.target.dataset.i]=e.target.value;};
  update();$('num').onchange=update;$('back').onclick=editor;
  $('apply').onclick=()=>{
    try{
      const pins=$('pins').value.trim().split(/\n/).map(line=>{
        const v=line.split('|').map(x=>x.trim());if(v.length!==3) throw new Error('每行必须包含针名、最左位置、动作串三个字段。');
        return {name:v[0],start:Number(v[1]),ops:v[2].toUpperCase()};
      });
      const signature=p=>p.map(v=>v.start+' '+v.ops).join('|');
      const reset=signature(pins)!==signature(c.pins)||colors.join()!==c.colors.join();
      useCase({...c,title:$('name').value.trim(),pins,colors,...(reset?{checks:[],observations:[],confirmed:0}:{})});
      closeModal();notify(reset?'新针谱已保存。现在可添加可见检查和实物观测。':'针谱已保存。');
    }catch(e){$('err').textContent=e.message;}
  };
}
function visibility() {
  let checks=clone(c.checks);
  modal('可见检查与最后确认点','<label for="confirmed">从起线起连续确认无误，直到</label><select id="confirmed">'+[0,...result.plan.map((_,i)=>i+1)].map(n=>opt(n,stepName(n),n===c.confirmed)).join('')+'</select><label>允许检查的项目</label><div class="check-list" id="checkList"></div><label for="newStep">增加一项，选择动作</label><select id="newStep">'+result.plan.map((_,i)=>opt(i+1,stepName(i+1))).join('')+'</select><div class="cols"><div><label for="newMode">可见信息</label><select id="newMode">'+Lace.modes.map(m=>opt(m,modeLabel[m])).join('')+'</select></div><div><label for="newSlot">可见位置</label><select id="newSlot"></select></div></div><div class="modal-actions"><button id="addCheck">加入列表</button></div><p class="subtle">关闭检查只影响以后能查的位置。已录观测可在工作台撤回。</p><div id="err" class="form-error" role="alert"></div><div class="modal-actions"><button class="primary" id="apply">保存范围</button><button id="back">返回</button></div>');
  function list(){ $('checkList').innerHTML=checks.length?checks.map((q,i)=>'<div><span>'+esc(qName(q))+'</span><button data-drop="'+i+'">移除</button></div>').join(''):'<p class="subtle">针位内全部遮挡。</p>'; }
  function slots(){
    const q={step:+$('newStep').value,mode:$('newMode').value};
    const crosses=!['id','color'].includes(q.mode);
    const n=crosses?(result.plan[q.step-1].op==='C'?1:2):c.colors.length;
    $('newSlot').innerHTML=Array.from({length:n},(_,i)=>opt(i+1,crosses?(n===1?'中间交叉':i===0?'左对交叉':'右对交叉'):'位置 '+(i+1))).join('');
  }
  list();slots();$('newStep').onchange=slots;$('newMode').onchange=slots;
  $('checkList').onclick=e=>{if(e.target.matches('[data-drop]')){checks.splice(+e.target.dataset.drop,1);list();}};
  $('addCheck').onclick=()=>{
    const q={step:+$('newStep').value,mode:$('newMode').value,slot:+$('newSlot').value};
    if(checks.some(v=>Lace.key(v)===Lace.key(q))){$('err').textContent='此项已在列表中。';return;}
    $('err').textContent='';checks.push(q);list();
  };
  $('back').onclick=editor;$('apply').onclick=()=>{try{useCase({...c,confirmed:+$('confirmed').value,checks});closeModal();notify('可见检查和最后确认点已保存。');}catch(e){$('err').textContent=e.message;}};
}
const storageKey='bobbin-backtrack-library-v1';
function readLocal() {
  const a=JSON.parse(localStorage.getItem(storageKey)||'[]');
  if(!Array.isArray(a)) throw new Error('本机存档格式有误。');
  return a;
}
$('save').onclick=()=>{
  try{
    const entries=readLocal();
    entries.push({saved:new Date().toISOString(),item:clone(c)});
    localStorage.setItem(storageKey,JSON.stringify(entries));notify('已保存本机 · '+c.title);
  }catch(e){notify('本机保存失败，可导出题目。'+e.message);}
};
$('recall').onclick=()=>{
  try{
    const saved=readLocal();
    modal('打开本机存档',saved.length?saved.map((s,i)=>'<button class="library-item" data-saved="'+i+'">'+esc(s.item.title)+'<small>'+esc(new Date(s.saved).toLocaleString('zh-CN'))+'</small></button>').reverse().join(''):'<p>暂无本机存档。</p>');
    $('modalBody').onclick=e=>{const b=e.target.closest('[data-saved]');if(b){try{useCase(saved[+b.dataset.saved].item);closeModal();notify('已恢复存档。');}catch(err){notify(err.message);}}};
  }catch(e){notify('无法打开本机存档。'+e.message);}
};
$('download').onclick=()=>{
  const url=URL.createObjectURL(new Blob([JSON.stringify(c,null,2)+'\n'],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download=c.title+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);notify('已导出题目 · '+c.title);
};
$('upload').onclick=()=>$('file').click();
$('file').onchange=async()=>{
  const file=$('file').files[0];if(!file)return;
  try{if(file.size>512000)throw new Error('文件超过 500 KB。');useCase(JSON.parse(await file.text()));notify('已导入题目 · '+c.title);}
  catch(e){notify('导入失败，桌面记录已保留。'+e.message);}
  $('file').value='';
};
window.addEventListener('beforeprint',()=>{
  const chosen=result.candidates.find(h=>h.skip===selected);
  $('printBook').innerHTML=printSheets(chosen);
});
$('print').onclick=()=>window.print();
render();
