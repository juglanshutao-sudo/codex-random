'use strict';
const by=id=>document.getElementById(id);
const cnFace={core:'书芯',front:'正面',back:'反面'};
const operations={start:'起针',move:'过孔',spine:'绕脊',head:'绕天头',tail:'绕地脚',finish:'回芯',tie:'收结'};
let params={...Bindery.defaults}, book=Bindery.make(params), done=0, face='front', invalid=false;
const pretty=n=>Number(n.toFixed(2));
for(const [key,name] of Object.entries({width:'书宽',height:'书高',thickness:'厚度',spine:'脊边距',end:'天地留边'})){
 const label=document.createElement('label'),[min,max]=Bindery.limits[key];
 label.innerHTML=name+'<span class="input-wrap"><input id="'+key+'" type="number" step="any" min="'+min+'" max="'+max+'" value="'+params[key]+'" aria-describedby="error"><small>mm</small></span>';
 by('numbers').append(label);
}
const timeline=by('timeline');
book.steps.forEach((s,i)=>{
 const b=document.createElement('button'); b.title='第 '+(i+1)+' 针 · '+s.title;
 b.setAttribute('aria-label','预习'+b.title); b.addEventListener('click',()=>seek(i,true)); timeline.append(b);
});
function render(){
 const next=book.steps[done],finished=!next;
 by('illustration').innerHTML=showPlate(params,book,done,face);
 by('plate-label').textContent=cnFace[face]+'图';
 by('front').setAttribute('aria-pressed',face==='front');by('back').setAttribute('aria-pressed',face==='back');
 by('format').textContent=params.width+' × '+params.height+' mm';
 by('step-count').textContent=finished?'14 / 14 完成':String(done+1).padStart(2,'0')+' / 14';
 [...timeline.children].forEach((el,i)=>{el.classList.toggle('done',i<done);if(i===done)el.setAttribute('aria-current','step');else el.removeAttribute('aria-current')});
 by('phase').textContent=finished?'收结完成':operations[next.kind]+'  /  第 '+next.hole+' 孔';
 by('instruction').textContent=finished?'全书穿毕':next.title;
 by('explain').textContent=finished?'翻到另一面核对三段直线、四道绕脊线和两端包边。':next.detail;
 const wrap=next&&['head','tail','spine'].includes(next.kind);
 const via=wrap?(' → <span>'+cnFace[next.face==='front'?'back':'front']+' · '+next.hole+'</span>'):'';
 by('travel').innerHTML=finished?'<span>书芯已收结</span>':('<span>'+cnFace[next.startFace]+' · '+next.startHole+'</span>'+via+' → <span>'+cnFace[next.face]+' · '+next.hole+'</span>');
 by('advance').innerHTML=(finished?'重新练习':'完成这一针')+'<i aria-hidden="true">'+(finished?'↺':'→')+'</i>';
 by('prev').disabled=done===0; by('replay').disabled=done===0;
 by('cut').innerHTML=book.cut+' <small>cm</small>';
 by('lengths').innerHTML=Object.entries({run:'两面纵向走线',wrap:'两面至边缘',edge:'横过书边厚度',bore:'穿过书芯厚度'}).map(([k,v])=>'<dt>'+v+'</dt><dd>'+pretty(book.totals[k])+' mm</dd>').join('')+'<dt>路线上净用线</dt><dd>'+pretty(book.length)+' mm</dd><dt>额外操作余线</dt><dd>120 mm</dd>';
 by('a6').classList.toggle('active',params.width===105&&params.height===148);
 by('a5').classList.toggle('active',params.width===148&&params.height===210);
}
function seek(n,preview=false){
 done=Math.max(0,Math.min(n,book.steps.length));
 if(by('follow').checked){
   const s=preview?book.steps[done]:book.steps[Math.max(0,done-1)];
   const candidate=preview?s?.startFace:s?.face;
   face=candidate==='core'?(done>=12?'back':'front'):candidate||'front';
 }
 render();
}
by('advance').onclick=()=>seek(done===14?0:done+1);
by('prev').onclick=()=>seek(done-1);by('replay').onclick=()=>seek(0);
by('front').onclick=()=>{face='front';render()};by('back').onclick=()=>{face='back';render()};
by('follow').onchange=()=>{if(by('follow').checked)seek(done)};
function update(){
 const draft={side:document.querySelector('[name=side]:checked').value};
 for(const key of Object.keys(Bindery.limits))draft[key]=by(key).valueAsNumber;
 const err=Bindery.validate(draft);invalid=!!err;
 by('error').textContent=err?err+' 图示保留上一次有效尺寸。':'';
 by('download').disabled=invalid;
 if(!invalid){params=draft;book=Bindery.make(params);render()}
}
for(const el of document.querySelectorAll('#settings input'))el.addEventListener('input',update);
for(const [id,w,h] of [['a6',105,148],['a5',148,210]])by(id).onclick=()=>{by('width').value=w;by('height').value=h;update()};
by('download').onclick=()=>{
 if(invalid)return;
 const blob=new Blob([punchGuide(params)],{type:'application/pdf'}),url=URL.createObjectURL(blob);
 const a=document.createElement('a');a.href=url;a.download='four-hole-'+params.width+'x'+params.height+'-'+params.side+'.pdf';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
};
render();

matchMedia('(max-width:640px)').addEventListener('change',render);

const recordKey='four-hole-rehearsal.print-check.v1';
const calInputs=['measured-x','measured-y','printed-percent','auto-fit','printer'];
let savedRecord=null;
function measure(){
 const x=by('measured-x').valueAsNumber,y=by('measured-y').valueAsNumber;
 const current=by('printed-percent').valueAsNumber,unknown=by('auto-fit').checked;
 by('printed-percent').disabled=unknown;
 if(!by('measured-x').value||!by('measured-y').value||(!unknown&&!by('printed-percent').value))
   return {state:'empty',title:'等待读数',detail:'填入纸上两条标尺的实际长度，核对能否按这张纸样打孔。'};
 const result=PunchCalibration.assess(x,y,unknown?100:current);
 if(unknown&&['adjust','precision','range'].includes(result.state))
   return {state:'unknown',title:'以已知倍率重新试印',detail:'上一次使用了自动缩放或倍率未知。关闭适应页面，以 A4、100% 实际大小试印并复量两轴，再计算修正倍率。'};
 if(unknown&&result.state==='pass')return {...result,detail:'这张纸的两轴读数合格。裁切前复量外框；下次更改打印设置后仍需重新测量。'};
 return result;
}
function measurementFields(){
 return calInputs.map(id=>id==='auto-fit'?by(id).checked:by(id).value);
}
function showMeasurement(){
 const result=measure();
 by('cal-title').textContent=result.title;by('cal-advice').textContent=result.detail;
 by('cal-live').dataset.state=result.state;by('save-cal').disabled=['empty','invalid'].includes(result.state);
 const same=savedRecord&&JSON.stringify(measurementFields())===JSON.stringify(savedRecord.values);
 by('saved-status').textContent=savedRecord?(same?'已保存在此浏览器 · ':'当前修改未保存 · 上次保存于 ')+new Date(savedRecord.date).toLocaleString('zh-CN'):'记录保存在此浏览器。';
}
for(const id of calInputs)by(id).addEventListener('input',showMeasurement);
try{
 const r=JSON.parse(localStorage.getItem(recordKey));
 if(r&&Array.isArray(r.values)&&r.values.length===calInputs.length&&r.values.every((v,i)=>i===3?typeof v==='boolean':typeof v==='string')&&Number.isFinite(Date.parse(r.date))){
   calInputs.forEach((id,i)=>{if(id==='auto-fit')by(id).checked=r.values[i];else by(id).value=r.values[i]});
   savedRecord=r;
 }
}catch(_){/* An unavailable store does not prevent measurement. */}
by('save-cal').onclick=()=>{
 const result=measure();
 if(['empty','invalid'].includes(result.state))return;
 const record={date:new Date().toISOString(),values:measurementFields(),result};
 try{localStorage.setItem(recordKey,JSON.stringify(record));savedRecord=record;showMeasurement()}
 catch(_){by('saved-status').textContent='此浏览器无法保存。请手动记下两轴读数、本次倍率与核对结果。'}
};
showMeasurement();
