'use strict';
const $=id=>document.getElementById(id);
const {plan,defaults,instruction,range}=Shaper;
const hints={M1:'两枚自由针之间挑横线，耗 0 针、成 1 针。',kfb:'同一枚自由针织前后两次，耗 1 针、成 2 针。',k2tog:'两枚相邻自由针合织，耗 2 针、成 1 针。'};
let result, checked=new Set(), page=0, pages=[], dirty=false, owner=null, conflict=false, busy=false;
const mobile=window.matchMedia('(max-width:740px)');
function getForm(){
  const data={};
  for(const k of ['name','old','target','edges','motifs']) data[k]=$(k).value;
  data.method=document.querySelector('[name=method]:checked').value;
  return data;
}
function setForm(data){
  for(const k of ['name','old','target','edges','motifs']) $(k).value=data[k];
  document.querySelector('[value="'+data.method+'"][type=radio]').checked=true;
  $('methodHint').textContent=hints[data.method];
}
function setDirty(value){
  dirty=value;
  updateControls();
}
function notice(message){$('notice').textContent=message;}
function drawChart(){
  const limit=mobile.matches?8:28;
  let used=0, group=[];
  pages=[];
  for(const unit of result.units){
    const size=Math.max(unit.inputs.length,unit.outputs.length);
    if(used+size>limit && group.length) {pages.push(group);group=[];used=0;}
    group.push(unit);used+=size;
  }
  if(group.length) pages.push(group);
  page=Math.max(0,Math.min(page,pages.length-1));
  const units=pages[page], slots=units.reduce((sum,u)=>sum+Math.max(u.inputs.length,u.outputs.length),0);
  const width=slots*25+48, start=44, cell=25;
  function label(x,y,value,extra=''){
    return '<text x="'+x+'" y="'+y+'" '+extra+'>'+value+'</text>';
  }
  let bands='', lines='', stitches='', offset=0;
  for(const u of units){
    const w=Math.max(u.inputs.length,u.outputs.length);
    const protectedStitch=['edge','motif'].includes(u.type);
    const operation=['M1','k2tog','kfb'].includes(u.type);
    const color=operation?'#914025':protectedStitch?'#285238':'#61755e';
    function positions(items){return items.map((_,i)=>start+(offset+(w-items.length)/2+i+0.5)*cell);}
    const top=positions(u.inputs),bottom=positions(u.outputs);
    if(protectedStitch) bands+='<rect x="'+(start+offset*cell)+'" y="0" width="'+(w*cell)+'" height="110" fill="url(#hatch)"/>';
    if(operation) bands+='<rect x="'+(start+offset*cell)+'" y="0" width="'+(w*cell)+'" height="110" fill="#f5deca"/>';
    for (const x of top) for(const y of bottom) lines+='<path d="M'+x+' 39 C'+x+' 53 '+y+' 56 '+y+' 70" fill="none" stroke="'+color+'" stroke-width="'+(operation?2.5:1)+'"/>';
    if(u.type==='M1') lines+=label(bottom[0],56,'+','fill="'+color+'" font-size="18"');
    function loop(x,y) {return '<path d="M'+(x-5)+' '+(y-8)+' Q'+(x-8)+' '+(y+1)+' '+x+' '+(y+5)+' Q'+(x+8)+' '+(y+1)+' '+(x+5)+' '+(y-8)+' L'+x+' '+(y+2)+' Z" stroke="'+color+'" fill="none" stroke-width="1.4"/>';}
    top.forEach((x,i)=>{stitches+=loop(x,33)+label(x,15,u.inputs[i]);});
    bottom.forEach((x,i)=>{stitches+=loop(x,77)+label(x,102,u.outputs[i]);});
    offset+=w;
  }
  $('graphic').style.setProperty('--units',slots);
  $('graphic').innerHTML='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+width+' 110" role="img" aria-label="针位连接，第 '+(page+1)+' 段，共 '+pages.length+' 段"><defs><pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="#cee1c7"/><path d="M-2 2l4-4M0 8L8 0m-2 10l4-4" stroke="#b1caaa" stroke-width=".7"/></pattern></defs><g font-family="system-ui, sans-serif" font-size="11" fill="#324737" text-anchor="middle">'+bands+lines+stitches+label(18,36,'原行')+label(18,81,'新行')+'</g></svg>';
  $('pages').hidden=pages.length===1;
  $('pageNumber').textContent=(page+1)+' / '+pages.length;
  $('prev').disabled=page===0;$('next').disabled=page===pages.length-1;$('graphic').scrollLeft=0;
}
function updateProgress(){
  $('progress').textContent='已织 '+checked.size+' / '+result.steps.length+' 段';
}
function updateControls(){
  $('save').disabled=busy || dirty || conflict;
  $('openSave').disabled=busy;
  $('export').disabled=$('print').disabled=dirty;
  $('form').querySelectorAll('input,button').forEach(control=>control.disabled=busy);
  $('steps').querySelectorAll('input').forEach(control=>control.disabled=busy || dirty);
  $('library').querySelectorAll('button').forEach(control=>control.disabled=busy);
  $('conflict').hidden=!conflict;
  $('conflict').querySelectorAll('button').forEach(control=>control.disabled=busy || dirty);
}
async function storageAction(work, failure='本机存储不可用。本页进度仍在，可打印或导出。'){
  if (busy) return;
  busy=true;updateControls();
  let feedback;
  try { await work(); }
  catch(error){
    if(error.name==='WorksheetConflict'){
      conflict=true;feedback=$('conflict');notice('检测到另一页的新版本。请选择使用哪份进度。');
    }else {feedback=$('notice');notice(failure);}
  }finally{
    busy=false;updateControls();
    if(feedback){feedback.focus({preventScroll:true});feedback.scrollIntoView({block:'center'});}
  }
}
async function persist(activate){
  const record=await Papers.save(owner,result.config,checked,{activate});
  owner={id:record.id, revision:record.revision};
}
function useRecord(record){
  apply(record.config,record.done,{id:record.id,revision:record.revision});
}
function render(){
  const {config:c}=result;
  $('sheetName').textContent=c.name;
  $('count').innerHTML=c.old+' <em>→</em> '+c.target+' <small>针</small>';
  $('notation').textContent=result.anchors.length?c.method+' × '+result.anchors.length:'平织 · 0 次';
  drawChart();
  const locations=result.anchors.map(a=>c.method==='M1'?a+' 与 '+(a+1):c.method==='k2tog'?a+'–'+(a+1):a);
  $('anchorLine').textContent=locations.length?(c.method==='M1'?'原针间隙':c.method==='k2tog'?'原针并针位置':'原针加针位置')+'　'+locations.join('、'):'本行按原针数织，无需加减。';
  const list=$('steps');list.replaceChildren();
  result.steps.forEach((s,i)=>{
    const item=document.createElement('li'),row=document.createElement('label'), box=document.createElement('input');
    const op=Shaper.methods.includes(s.type);
    row.className='step'+(op?' accent':'');
    box.type='checkbox';box.checked=checked.has(i);box.setAttribute('aria-label','第 '+(i+1)+' 段，'+instruction(s));
    const text=document.createElement('strong'),where=document.createElement('small');
    if(op){const code=document.createElement('b');code.textContent=s.type;text.append(code);}
    text.append(instruction(s));
    where.textContent=(s.type==='M1'?'原 '+s.after+' 与 '+(s.after+1)+' 间':'原 '+range(s.inputs))+'　→　新 '+range(s.outputs);
    row.append(box,text,where);item.append(row);list.append(item);
    box.onchange=()=>{
      if(box.checked) checked.add(i);else checked.delete(i);
      updateProgress();
      if(owner && !conflict) storageAction(()=>persist(false));
    };
  });
  updateProgress();
  $('checksum').textContent='针数核对　耗 '+result.consumed+' 针　·　成 '+result.produced+' 针　·　保留 '+result.kinds.filter(k=>k!=='knit').length+' 针';
}
function apply(data,done=[],identity=null){
  const fresh=plan(data);
  result=fresh;checked=new Set(done.filter(i=>Number.isInteger(i)&&i>=0&&i<fresh.steps.length));
  owner=identity;conflict=false;page=0;$('error').textContent='';
  setForm(fresh.config);render();setDirty(false);
}
$('form').oninput=()=>{
  $('methodHint').textContent=hints[getForm().method]; $('error').textContent='';
  setDirty(true);notice('参数已修改。生成后可跟织和保存；下方仍为上一份纸样。');
};
$('form').onsubmit=e=>{
  e.preventDefault();
  try{
    apply(getForm());notice('已生成本行编织单。');
    if(mobile.matches){$('settings').open=false;$('settings').querySelector('summary').focus();}
  }catch(error){setDirty(true);$('error').textContent=error.message;notice('请修正编排参数。下方仍为上一份纸样。');}
};
$('save').onclick=()=>storageAction(async()=>{
  await persist(true);notice('已保存纸样。勾选进度会随纸样保存。');
});
function openPaper(id){
  return storageAction(async()=>{
    useRecord(await Papers.open(id));$('library').close();
    notice('已打开已存纸样和跟织进度。');
  }).then(()=>{if(!$('library').open) $('openSave').focus();});
}
function showLibrary(records){
  const list=$('libraryList');
  list.replaceChildren();
  for(const paper of records){
    const item=document.createElement('button');
    const title=document.createElement('strong'), detail=document.createElement('span'), date=document.createElement('small');
    const {name,old,target,method}=paper.config;
    title.textContent=name;
    detail.textContent=old+' → '+target+' 针 · '+method+' · 已织 '+paper.done.length+' 段';
    date.textContent=new Date(paper.updated).toLocaleString('zh-CN',{month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit'})+
      ' · '+(paper.id===owner?.id?'本页纸样':'存档 '+paper.id.slice(-5));
    item.append(title,detail,date);item.onclick=()=>openPaper(paper.id);list.append(item);
  }
  $('library').showModal();
}
$('openSave').onclick=()=>storageAction(async()=>{
  const records=await Papers.list();
  if(records.length===1){
    useRecord(await Papers.open(records[0].id));notice('已打开已存纸样和跟织进度。');
  }else if(records.length){showLibrary(records);}
  else notice('此浏览器还没有已存纸样。');
});
$('closeLibrary').onclick=()=>$('library').close();
$('useLatest').onclick=()=>storageAction(async()=>{
  useRecord(await Papers.open(owner.id));notice('已载入此纸样的最新进度。');
});
$('keepCopy').onclick=()=>storageAction(async()=>{
  const config={...result.config,name:result.config.name.slice(0,55)+'（副本）'};
  const copy=await Papers.save(null,config,checked,{activate:true});
  useRecord(copy);notice('本页进度已另存成副本，原纸样仍可打开。');
});
$('print').onclick=()=>window.print();
$('export').onclick=()=>{
  const out={format:'motif-shaping/1',...result,completedSteps:[...checked].sort((a,b)=>a-b).map(i=>i+1)};
  const url=URL.createObjectURL(new Blob([JSON.stringify(out,null,2)],{type:'application/json;charset=utf-8'}));
  const a=document.createElement('a');a.href=url;a.download=result.config.name+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);notice('已导出本行说明与逐针映射。');
};
$('prev').onclick=()=>{page--;drawChart();};$('next').onclick=()=>{page++;drawChart();};
mobile.addEventListener('change',()=>{page=0;drawChart();});
$('settings').open=!mobile.matches;
apply(defaults);
storageAction(async()=>{
  const record=await Papers.resume();
  if(record){useRecord(record);notice('已恢复本机纸样和跟织进度。');}
},'本机纸样无法读取，现已打开双麻花示例。仍可打印或导出。');
