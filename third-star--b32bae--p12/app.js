'use strict';
const $ = id => document.getElementById(id);
const S = Sphere;
const stars = [
  {id:'C', name:'北纬星',lat:30, sample:75},
  {id:'D', name:'赤道星',lat:0, sample:45},
  {id:'E', name:'近赤道星',lat:1,sample:46}
];
const presets = ['standard','touch','miss','same','opposite','near','date'];
const initialView = () => ({lat:60,lon:-20});
function initial(preset) {
  const a={lat:0,lon:0,h:30}, b={lat:0,lon:90,h:30};
  let starLon=45,view=initialView();
  if (preset==='touch') a.h=b.h=45;
  if (preset==='miss') a.h=b.h=60;
  if (preset==='same') b.lon=0;
  if (preset==='opposite') { b.lon=180; b.h=-30; }
  if (preset==='near') b.lon=.000001;
  if (preset==='date') { a.lon=135; b.lon=-135; starLon=180; view={lat:60,lon:150}; }
  return {a,b,starLon,choice:'C',observed:75,tolerance:1,applied:false,view,preset};
}
let state=initial('standard'), solution, rows, selectedPlan;
const getStar = item => ({...item,lon:state.starLon});
const currentStar = () => getStar(stars.find(s => s.id===state.choice));
const decimal = (n,digits=2) => (Math.abs(n)<.5*Math.pow(10,-digits)?0:n).toFixed(digits);
const fmt = (lat,lon,digits=1) => {
  const part=(v,positive,negative)=>decimal(Math.abs(v),digits)+'°'+(Math.abs(v)<.5*Math.pow(10,-digits)?'':v<0?negative:positive);
  return part(lat,'N','S')+' / '+(Math.abs(lat)===90?'经度任意':part(lon,'E','W'));
};
const labels={
  two:['两个交点','两处都符合 A、B 星高。比较下方第三星在两地的预测星高。'],
  one:['一个交点','两圈只共享一个地点。可用第三次测量核对。'],
  none:['没有交点','两圈分离。重新检查 A、B 的测高角或星下点坐标。'],
  parallel:['平行无解','平行的测高平面互相矛盾。修改其中一张星卡后重试。'],
  coincident:['等高圈重合','两次测量给出同一条圈，圈上无穷多点均符合。请改变一个星下点。'],
  uncertain:['数值难分','星下点过于接近平行、反平行或相切边界。请增大分离角后再判读。']
};
function notify(message) { $('feedback').hidden=!message; $('feedback').textContent=message; }
function markupSights() {
  $('sights').innerHTML=['a','b'].map((id,i)=>'<section class="sight"><div class="sight-label"><span class="sight-key '+id+'">'+id.toUpperCase()+'</span><label for="'+id+'Slide">已改正星高</label><output class="readout" id="'+id+'Out"></output></div><input id="'+id+'Slide" type="range" min="-90" max="90" step=".1"><details><summary id="'+id+'Summary"></summary><div class="geo-fields"><label>纬度（北正）<input type="number" min="-90" max="90" step="any" id="'+id+'lat"></label><label>经度（东正）<input type="number" min="-180" max="180" step="any" id="'+id+'lon"></label><label>精确星高（度）<input type="number" min="-90" max="90" step="any" id="'+id+'h"></label></div></details></section>').join('');
  ['a','b'].forEach(id=>{
    $(id+'Slide').addEventListener('input',e=>editSight(id,'h',e.target.valueAsNumber));
    for(const k of ['lat','lon','h']) $(id+k).addEventListener('change',e=>{
      if (!e.target.validity.valid || !Number.isFinite(e.target.valueAsNumber)) {
        notify('请在标示范围内输入有限数值，已恢复该项观测。');syncFields();return;
      }
      editSight(id,k,e.target.valueAsNumber);
    });
  });
}
function editSight(id,k,value) {
  state[id][k]=value;state.preset='custom';state.applied=false;notify('');syncFields();render();
}
function syncFields() {
  $('preset').value=state.preset;
  ['a','b'].forEach(id=>{
    const sight=state[id];
    $(id+'Slide').value=sight.h;
    $(id+'Out').textContent=decimal(sight.h,1)+'°';
    $(id+'Summary').textContent='星下点 '+fmt(sight.lat,sight.lon)+' · 编辑';
    for(const k of ['lat','lon','h']) $(id+k).value=sight[k];
  });
  $('observed').value=state.observed; $('tolerance').value=state.tolerance;
}
function calculateRows() {
  const star=currentStar();
  return solution.points.flatMap((pt,i)=>{
    const coords=S.coord(pt);
    return [['A',state.a,state.a.h],['B',state.b,state.b.h],[star.id,star,state.applied?state.observed:null]].map(([id,s,obs])=>{
      const pred=S.height(pt,S.vector(s.lat,s.lon));
      return {candidate:i===0?'甲':'乙',...coords,id,gLat:s.lat,gLon:s.lon,obs,pred,residual:obs===null?null:pred-obs};
    });
  });
}
function plot() { Chart.render($('sky'),state,solution,currentStar(),$('sky').clientWidth<580); }
function render() {
  solution=S.solve(state.a,state.b); rows=calculateRows();
  $('geoStatus').textContent=labels[solution.kind][0];$('explanation').textContent=labels[solution.kind][1];
  const digits = solution.points.length===2
    ? [2,4,6,8].find(d=>fmt(rows[0].lat,rows[0].lon,d)!==fmt(rows[3].lat,rows[3].lon,d))??8
    : 2;
  $('candidates').innerHTML=solution.points.map((p,i)=>{
    const r=rows[3*i+2];
    const verdict=state.applied?(S.keep(r.residual,state.tolerance)?'带内 · 保留':'带外 · 排除'):'待第三次观测';
    return '<article class="candidate"><h3>'+['○ 候选甲','◇ 候选乙'][i]+'</h3><div class="number '+(digits>2?'precise':'')+'">'+fmt(r.lat,r.lon,digits).split(' / ').map(v=>'<span>'+v+'</span>').join('<i> / </i>')+'</div><div class="forecast">'+state.choice+' 星预测　<b>'+decimal(r.pred,2)+'°</b></div><small>'+verdict+'</small></article>';
  }).join('') || '<p class="empty">当前条件没有可枚举的候选地点。</p>';
  const plans=stars.map(item=>{
    const g=S.vector(item.lat,state.starLon);
    return Plan.compare(solution.points.map(p=>S.height(p,g)),state.tolerance);
  });
  const best=Math.max(...plans.map(p=>p.delta??0));
  const recommended=stars.filter((s,i)=>Math.abs(plans[i].delta-best)<1e-10).map(s=>s.id);
  const guaranteed=stars.filter((s,i)=>plans[i].kind==='separate').map(s=>s.id);
  $('advice').textContent=solution.points.length!==2?'选择模拟星卡，查看有限候选的预测星高。':
    '预测差最大：'+recommended.join('、')+'（'+decimal(best,1)+'°）。按当前误差界，'+
    (guaranteed.length?guaranteed.join('、')+' 可保证区分两地。':'三颗星均可能给出含糊读数。');
  [...$('choices').children].forEach((btn,i)=>{
    const item=stars[i], plan=plans[i];
    btn.setAttribute('aria-pressed',String(state.choice===item.id));
    btn.innerHTML=item.id+' '+item.name+'<br><small>Δ '+(plan.delta===undefined?'—':decimal(plan.delta,1)+'°')+'</small>';
    btn.title='星下点 '+fmt(item.lat,state.starLon);
  });
  selectedPlan=plans[stars.findIndex(s=>s.id===state.choice)];
  renderPlan(selectedPlan);
  $('apply').disabled=!solution.points.length;
  const matches=rows.filter(r=>r.id===state.choice && r.residual!==null && S.keep(r.residual,state.tolerance)).length;
  $('filter').textContent=state.applied?'容许角差 ±'+state.tolerance+'°，保留 '+matches+' / '+solution.points.length+' 个候选。':'待检验 · '+state.choice+' 星下点 '+fmt(currentStar().lat,state.starLon);
  $('residuals').innerHTML=rows.map(r=>'<tr><td>'+r.candidate+'</td><td>'+r.id+'</td><td>'+(r.obs===null?'—':decimal(r.obs,3))+'</td><td>'+decimal(r.pred,3)+'</td><td>'+(r.residual===null?'待测':decimal(r.residual,3))+'</td></tr>').join('') || '<tr><td colspan="5">当前没有可逐点复算的残差。</td></tr>';
  plot();
}
function renderPlan(plan) {
  const available=plan.kind!=='unavailable';
  $('planner').hidden=!available;
  if (!available) return;
  const lo=Math.min(...plan.bands.map(b=>b[0])), hi=Math.max(...plan.bands.map(b=>b[1]));
  const pad=Math.max(1,(hi-lo)*.06), axisLo=Math.max(-90,lo-pad), axisHi=Math.min(90,hi+pad);
  const pos=x=>100*(x-axisLo)/(axisHi-axisLo);
  const angle=x=>Number(decimal(x,6))+'°';
  $('bandChart').innerHTML=plan.bands.map((band,i)=>{
    const label=['○ 甲','◇ 乙'][i];
    return '<div class="band-row"><span>'+label+'</span><div class="track"><i style="left:'+pos(band[0])+'%;width:'+(pos(band[1])-pos(band[0]))+'%"></i></div><strong>'+angle(band[0])+' ～ '+angle(band[1])+'</strong></div>';
  }).join('');
  let message;
  if (plan.kind==='separate') message='可保证区分。两条读数区间相隔 '+angle(plan.clearance)+'。';
  else if (plan.kind==='touch') message='可能含糊。两条读数区间共同包含端点 '+angle(plan.witness)+'。';
  else message='可能含糊。共同读数范围 '+angle(plan.shared[0])+' ～ '+angle(plan.shared[1])+'。';
  $('planVerdict').textContent=message;
  $('tryShared').hidden=plan.witness===undefined;
  $('tryShared').textContent=plan.witness===undefined?'':'试用共同读数 '+angle(plan.witness)+' →';
}
$('tryShared').onclick=()=>{
  if(selectedPlan.witness===undefined) return;
  state.observed=selectedPlan.witness;state.applied=true;
  $('observed').value=state.observed;notify('');render();
};
function serialize() { return {format:'third-star.observation',version:1,...state}; }
function validate(data) {
  if(!data || data.format!=='third-star.observation' || data.version!==1) throw Error('观测文件格式或版本不符');
  S.checkSight(data.a); S.checkSight(data.b);
  if(!stars.some(s=>s.id===data.choice) || !S.valid(data.starLon,-180,180) || !S.valid(data.observed,-90,90) || !S.valid(data.tolerance,0,180) || typeof data.applied!=='boolean' || !data.view || !S.valid(data.view.lat,-90,90) || !S.valid(data.view.lon,-180,180)) throw Error('观测字段不完整或超出范围');
  const copySight=s=>({lat:s.lat,lon:s.lon,h:s.h});
  const {a,b,starLon,choice,observed,tolerance,applied,view}=data;
  let preset=presets.includes(data.preset)?data.preset:'custom';
  if(preset!=='custom') {
    const base=initial(preset);
    if(['a','b'].some(k=>['lat','lon','h'].some(v=>data[k][v]!==base[k][v])) || base.starLon!==starLon) preset='custom';
  }
  if (applied && !S.solve(a,b).points.length) throw Error('退化记录不可标记为已逐点检验');
  return {a:copySight(a),b:copySight(b),starLon,choice,observed,tolerance,applied,view:{lat:view.lat,lon:view.lon},preset};
}
function download(text,type,name) {
  const url=URL.createObjectURL(new Blob([text],{type}));
  const link=document.createElement('a');link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
}
function chooseStar(index) {
  const star=stars[index];
  if(state.choice===star.id) return;
  state.choice=star.id;state.applied=false;state.observed=star.sample;
  notify('');syncFields();render();
}
markupSights();
stars.forEach((s,i)=>{
  const button=document.createElement('button');button.id='choose'+s.id;
  button.addEventListener('click',()=>chooseStar(i));$('choices').append(button);
});
$('preset').addEventListener('change',e=>{state=initial(e.target.value);syncFields();render();notify('');});
for(const [id,lo,hi] of [['observed',-90,90],['tolerance',0,180]]) {
  $(id).addEventListener('input',()=>{
    state.applied=false;
    const v=$(id).valueAsNumber;
    if(S.valid(v,lo,hi)) state[id]=v;
    render();
  });
  $(id).addEventListener('change',()=>{
    if(!S.valid($(id).valueAsNumber,lo,hi)) { notify('输入超出范围，已恢复上次有效值。'); $(id).value=state[id]; }
  });
}
$('apply').addEventListener('click',()=>{
  if(!S.valid($('observed').valueAsNumber,-90,90)||!S.valid($('tolerance').valueAsNumber,0,180)) return;
  state.applied=true;notify('');render();
});
$('save').onclick=()=>download(JSON.stringify(serialize(),null,2)+'\n','application/json','third-star.json');
$('open').onclick=()=>$('file').click();
$('file').onchange=async e=>{
  const file=e.target.files[0]; if(!file) return;
  try {
    if(file.size>65536) throw Error('文件超过 64 KiB');
    const restored=validate(JSON.parse(await file.text()));
    state=restored;syncFields();render();notify('已打开观测并重新计算全部结果。');
  } catch(err) {notify('打开失败，保留当前观测。'+err.message);}
  e.target.value='';
};
$('exportCsv').onclick=()=>{
  const header=['candidate','lat_deg','lon_deg','star','star_lat_deg','star_lon_deg','observed_deg','predicted_deg','residual_pred_minus_obs_deg','third_tolerance_deg','third_inside','possible_reading_min_deg','possible_reading_max_deg','two_site_band_relation'];
  const data=rows.map(r=>{
    const third=r.id===state.choice;
    const band=third?selectedPlan.bands[r.candidate==='甲'?0:1]:[];
    return [r.candidate,r.lat,r.lon,r.id,r.gLat,r.gLon,r.obs,r.pred,r.residual,third?state.tolerance:null,
      third&&r.residual!==null?S.keep(r.residual,state.tolerance):null,band[0],band[1],third?selectedPlan.kind:null];
  });
  download('\uFEFF'+[header,...data].map(line=>line.join(',')).join('\r\n')+'\r\n','text/csv;charset=utf-8','third-star-residuals.csv');
};
$('exportSvg').onclick=()=>{
  const svg=$('sky').cloneNode(true);
  svg.removeAttribute('style');svg.removeAttribute('tabindex');
  const desc=document.createElementNS('http://www.w3.org/2000/svg','desc');desc.textContent=JSON.stringify(serialize());
  svg.insertBefore(desc,svg.firstChild);
  download(new XMLSerializer().serializeToString(svg),'image/svg+xml','third-star-hemispheres.svg');
};
function rotate(lon,lat) {
  state.view.lon=S.wrap(lon);state.view.lat=Math.max(-90,Math.min(90,lat));plot();
}
$('home').onclick=()=>{state.view=state.preset==='date'?{lat:60,lon:150}:initialView();plot();};
let drag=null;
$('sky').addEventListener('pointerdown',e=>{
  if (e.button!==0) return;
  const box=$('sky').getBoundingClientRect();
  drag={x:e.clientX,y:e.clientY,...state.view,back:e.clientX-box.left>box.width/2};
  $('sky').setPointerCapture(e.pointerId);
});
$('sky').addEventListener('pointermove',e=>{
  if(drag) rotate(drag.lon-(e.clientX-drag.x)*.45,drag.lat+(drag.back?-1:1)*(e.clientY-drag.y)*.45);
});
$('sky').addEventListener('lostpointercapture',()=>drag=null);
$('sky').addEventListener('keydown',e=>{
  const moves={ArrowLeft:[-5,0],ArrowRight:[5,0],ArrowUp:[0,5],ArrowDown:[0,-5]};
  if(moves[e.key]){e.preventDefault();const [dx,dy]=moves[e.key];rotate(state.view.lon+dx,state.view.lat+dy);}
});
new ResizeObserver(()=>plot()).observe($('sky').parentElement);
syncFields();render();
