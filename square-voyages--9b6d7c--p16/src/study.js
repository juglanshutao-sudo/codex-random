'use strict';
const groups=JSON.parse(document.getElementById('study-data').textContent);
const studyNames=['先越右边','同时触边','先越上边'];
let speedIndex=0, pointIndex=0;

function wordText(cert) {
  return cert.kind==='vertex'?'R、U 同时':cert.word.join(' → ');
}
function orbitText(cert) {
  return cert.orbit?[...cert.orbit,cert.orbit[0]].join(' → '):'首触 '+cert.vertex.corner;
}
function showStudy(focusRow=false) {
  const trials=groups[speedIndex], cert=trials[pointIndex];
  $('study-rows').innerHTML=trials.map((c,i)=>'<tr class="'+(i===pointIndex?'active':'')+'">'+
    '<td><button type="button" aria-pressed="'+(i===pointIndex)+'" data-point="'+i+'">('+
    c.input.x+', '+c.input.y+')</button></td><td>'+wordText(c)+'</td><td>'+orbitText(c)+
    '</td><td>'+(c.kind==='vertex'?'首触 ':'首返 ')+c.time+'</td></tr>').join('');
  if(focusRow) $('study-rows').querySelector('[aria-pressed=true]').focus({preventScroll:true});
  const labels={R:'右',U:'上'};
  const steps=cert.segments;
  const explanation=cert.kind==='vertex'?
    '在 t = '+cert.time+' 同时到达两条边，落在 V'+cert.vertex.class+'。这里没有完整的单回合穿边词。':
    '首回合先在 t = '+steps[0].t1+' 越'+labels[steps[0].edge]+'边，再在 t = '+steps[1].t1+
    ' 越'+labels[steps[1].edge]+'边。回合末位于方格 '+cert.unit_permutation[cert.input.sheet-1]+
    '，共需 '+cert.orbit.length+' 回合 × '+cert.base_period+' 时间单位。';
  $('order-name').textContent=studyNames[pointIndex];
  $('order-reading').textContent=explanation;
  document.querySelectorAll('[data-speed]').forEach(b=>b.setAttribute('aria-pressed',Number(b.dataset.speed)===speedIndex+1));
  present(cert);
}
$('study-rows').addEventListener('click',event=>{
  const button=event.target.closest('[data-point]');
  if(button) {pointIndex=Number(button.dataset.point);showStudy(true);}
});
document.querySelector('.velocity').addEventListener('click',event=>{
  const button=event.target.closest('[data-speed]');
  if(button) {speedIndex=Number(button.dataset.speed)-1;showStudy();}
});
$('study-save').addEventListener('click',()=>$('save').click());
showStudy();
