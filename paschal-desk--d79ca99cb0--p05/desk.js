'use strict';
const byId = id => document.getElementById(id);
const nameOfDay = day => Paschal.dayNames[Paschal.weekdays.indexOf(day)];
const calName = rule => rule === 'julian' ? '儒略历' : '格里历';
const signed = n => (n>0?'+':'')+n;
const textNode = (tag, text, cls) => {
  const el = document.createElement(tag);
  el.textContent = text;
  if (cls) el.className = cls;
  return el;
};
let mode = 'resolve';
let current = null;
for (const [id,[name,days]] of Object.entries(Paschal.feasts)) {
  byId('feast').add(new Option(name+'（'+signed(days)+' 天）',id));
}
byId('feast').value='ascension';
Paschal.weekdays.forEach((id,i)=>byId('weekday').add(new Option(Paschal.dayNames[i],id)));

function readInputs() {
  const q = {};
  for (const id of ['year','rule','feast','relation','weekday','label','civil']) q[id]=byId(id).value;
  return q;
}
function showSteps(parent,r) {
  parent.append(textNode('h3','日期推演 · '+calName(r.rule)));
  const list = document.createElement('ol');
  list.className='steps';
  const rows = [
    ['复活节',r.easter,'礼仪历表'],
    [Paschal.feasts[r.feast][0],r.feastDay,'复活节 '+signed(r.feastOffset)+' 天'],
    ['所求日期',r.date,'节日 '+signed(r.shift)+' 天']
  ];
  for (const [title,date,how] of rows) {
    const item = document.createElement('li');
    item.append(textNode('strong',title),textNode('time',date[r.rule]),textNode('span',how));
    list.append(item);
  }
  parent.append(list);
}
function renderRecord(parent,r) {
  const alt = r.rule==='julian' ? 'gregorian' : 'julian';
  parent.append(textNode('h2',mode==='verify'?'按文献条件推得':'文献所指日期'));
  const date = textNode('div',r.date[r.rule],'date');
  date.append(textNode('small',calName(r.rule)+' · '+nameOfDay(r.date.weekday)));
  parent.append(date,textNode('div','同一日　'+calName(alt)+' '+r.date[alt],'pair'));
  parent.append(textNode('p','正午日序 JDN '+r.date.jdn+(r.date.gregorian<'1582-10-15'?'　·　格里历标签为延算值':''),'note'));
  if (mode==='verify') {
    const status = r.matches?'相符':'不符';
    parent.append(textNode('p',status+' · 待核日为'+nameOfDay(r.observed.weekday)+'，距节日 '+signed(r.fromFeast)+' 天，距所求日期 '+signed(r.discrepancy)+' 天。','status'));
  }
  showSteps(parent,r);
}
function renderComparison(parent,r) {
  parent.append(textNode('h2',r.year+' 年 · 复活节历表对照'));
  parent.append(textNode('div',r.difference===0?'同日':Math.abs(r.difference)+' 天','date'));
  parent.append(textNode('p',r.difference===0?'两表在同一个民用日庆祝复活节。':'儒略历表的复活节'+(r.difference>0?'晚于':'早于')+'格里历表。','pair'));
  const table=document.createElement('table');
  table.className='comparison';
  const header=table.createTHead().insertRow();
  for (const title of ['教会历表及本历标签','统一格里历日期']) {
    const th=textNode('th', title);
    th.scope='col';
    header.append(th);
  }
  const body=table.createTBody();
  for (const key of ['gregorian','julian']) {
    const value=r[key], row=body.insertRow();
    const name=row.insertCell();
    name.append(textNode('span',calName(key)+'表'),textNode('small',value[key]));
    row.insertCell().append(textNode('strong',value.gregorian));
  }
  parent.append(table);
}
function update() {
  byId('audit-result').replaceChildren();
  const parent=byId('report');
  parent.replaceChildren();
  byId('weekday').disabled=byId('relation').value==='on';
  try {
    const results={resolve:Paschal.resolve,verify:Paschal.verify};
    current=mode==='compare'?Paschal.compare(byId('year').value):results[mode](readInputs());
    if (mode==='compare') renderComparison(parent,current);
    else renderRecord(parent,current);
  } catch (error) {
    current=null;
    parent.append(textNode('h2','请核对输入'),textNode('p',error.message,'error'));
  }
  byId('download').disabled=!current;
}
function selectMode(next) {
  mode=next;
  byId('export-hint').textContent=mode==='compare'
    ? 'JSON 收录两表的复活节、本历与格里历日期、日序及相差天数。'
    : 'JSON 包含所选规则、日期标签及日序。';
  document.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mode===mode)));
  document.querySelectorAll('.noncompare').forEach(el=>el.hidden=mode==='compare');
  byId('reverse-fields').hidden=mode!=='verify';
  update();
}
document.querySelector('header a').addEventListener('click',()=>{
  byId('references').open=true;
});
document.querySelectorAll('[data-mode]').forEach(b=>b.addEventListener('click',()=>selectMode(b.dataset.mode)));
byId('inputs').addEventListener('input',update);
byId('inputs').addEventListener('submit',e=>{e.preventDefault();update()});
byId('sample').addEventListener('click',()=>{
  selectMode('resolve');
  for(const [key,val] of Object.entries({year:'1325',rule:'julian',feast:'ascension',relation:'after',weekday:'mon',label:'1325-05-20',civil:'julian'}))
    byId(key).value=val;
  update();
});
byId('download').addEventListener('click',()=>{
  if (!current) return;
  const record=Paschal.record(mode,current);
  const url=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)+'\n'],{type:'application/json'}));
  const a=document.createElement('a');
  a.href=url; a.download='paschal-'+mode+'-'+current.year+'.json';
  a.click();setTimeout(()=>URL.revokeObjectURL(url),1500);
});
byId('choose-record').addEventListener('click',()=>byId('record-file').click());
let readSequence=0;
byId('record-file').addEventListener('change',async event=>{
  const file=event.target.files[0];
  if (!file) return;
  const sequence=++readSequence;
  event.target.value='';
  const notice=byId('audit-result');
  try {
    if (file.size>Paschal.maxRecordBytes) throw Error('请选择不超过 64 KiB 的核年记录');
    const replay=Paschal.audit(await file.text());
    if (sequence!==readSequence) return;
    const {mode:restoredMode,result:r}=replay.computed;
    const data={year:r.year,rule:r.rule,feast:r.feast,relation:r.relation,weekday:r.weekday,
      label:r.inputDate,civil:r.civil};
    for (const [key,value] of Object.entries(data)) {
      if (value!==undefined && value!==null) byId(key).value=value;
    }
    selectMode(restoredMode);
    const title=replay.consistent?'复核一致':'发现 '+replay.differences.length+' 处差异';
    notice.append(textNode('p',title+' · '+file.name,'status'));
    if (!replay.consistent) {
      notice.append(textNode('p','上方为重新计算的结果。以下按“文件值 → 重算值”显示差异。','hint'));
      const list=document.createElement('ul');
      for (const d of replay.differences.slice(0,12)) {
        list.append(textNode('li',d.path+'　'+String(d.stored)+' → '+String(d.computed)));
      }
      notice.append(list);
      if (replay.differences.length>12) notice.append(textNode('p','已列前 12 处，命令行可查看全部。','hint'));
    }
  } catch(error) {
    if (sequence===readSequence) notice.replaceChildren(textNode('p',error.message,'error'));
  }
});
update();
