'use strict';
const $=id=>document.getElementById(id);
const presets={flush:Gore.defaults,skew:{D:160,d:100,h:95,dx:26,dy:-30,n:18,angle:35,tab:8},tube:{D:80,d:80,h:75,dx:0,dy:0,n:12,angle:0,tab:6}};
const storageKey='eccentric-gore.cfd2505b6a.job.v1';
let model=null,view='flat';
for(const [k,label] of Object.entries(Gore.labels)){
  const wrap=document.createElement('label'), field=document.createElement('input');
  wrap.textContent=label+(k==='angle'?' / °':'');field.id=k;field.type='number';field.required=true;
  [field.min,field.max]=Gore.limits[k];field.step=k==='n'?'1':'any';
  wrap.append(field);$('D d h dx dy'.split(' ').includes(k)?'first':'second').append(wrap);
}
function status(msg,bad=false){$('state').textContent=msg;$('state').className=bad?'bad':'';}
function drawSelection(){
  if(!model)return;
  const m=model,i=Number($('station').value)-1,flat=view==='flat';
  $('viewTitle').textContent=flat?'放样图':'成形线框';
  $('flatBtn').setAttribute('aria-pressed',flat);$('formBtn').setAttribute('aria-pressed',!flat);
  const drawWidth=$('canvas').clientWidth*.95;
  const drawHeight=window.innerWidth<=640?220:Math.max(260,Math.min(395,window.innerWidth*.26));
  const scale=Math.min(drawWidth/m.width,drawHeight/(m.height-18));
  $('canvas').innerHTML=flat?'<svg role="img" aria-label="三角带展开图，金色为选中分片" viewBox="'+[m.x,m.y,m.width,m.height-18].join(' ')+'">'+Drawing.body(m,i,scale)+'</svg>':Drawing.profile(m,i);
  $('part').textContent=String(i+1).padStart(2,'0')+' / '+m.p.n;
  $('reading').textContent='起边 '+m.gens[i].toFixed(2)+' mm · 对角 '+m.rows[6*i+1].xyz.toFixed(2)+' mm';
  $('edgeTable').innerHTML=m.rows.slice(i*6,i*6+6).map(e=>'<tr><td>'+e.id+'</td><td>'+e.edge+'</td><td>'+e.xyz.toFixed(4)+'</td><td>'+e.flat.toFixed(4)+'</td></tr>').join('');
}
window.addEventListener('resize',drawSelection);
function populate(p){
  Gore.unfold(p);
  for(const k in Gore.labels)$(k).value=p[k];
  compute();
}
function compute(){
  const p={};
  for(const k in Gore.labels)p[k]=$(k).valueAsNumber;
  try{
    model=Gore.unfold(p);
    $('station').max=p.n;
    $('station').disabled=false;
    $('preset').value=Object.keys(presets).find(name=>Object.keys(p).every(k=>p[k]===presets[name][k]))||'custom';
    const m=model;
    $('jobId').textContent=m.id;
    const length=(ring)=>ring.slice(1).reduce((s,a,i)=>s+Gore.dist(a,ring[i]),0);
    const metrics=[
      ['母线真长范围',Math.min(...m.gens).toFixed(1)+'–'+Math.max(...m.gens).toFixed(1),'各分点的最短与最长母线'],
      ['大口周长缩短',m.gaps[0].toFixed(3),'弦长和 '+length(m.bottom).toFixed(2)+' / 圆周 '+(Math.PI*p.D).toFixed(2)],
      ['小口周长缩短',m.gaps[1].toFixed(3),'弦长和 '+length(m.upper).toFixed(2)+' / 圆周 '+(Math.PI*p.d).toFixed(2)],
      ['最大边长残差',m.error.toExponential(1),'已比对 '+m.rows.length+' 条三角边']];
    $('metrics').innerHTML=metrics.map(([k,v,s])=>'<div class="metric"><span>'+k+'</span><strong>'+v+' <small>mm</small></strong><em>'+s+'</em></div>').join('');
    drawSelection();$('printArea').innerHTML='';
    const layout=Drawing.plan(m);
    const pages=layout.count;
    $('printPlan').textContent=layout.rows+' 行 × '+layout.cols+' 列 · 图向 '+layout.turn+'°'+(layout.turn?' · 省 '+(layout.straightCount-pages)+' 张':'');
    $('printBtn').textContent='打印 A4 拼图 · '+pages+' 页 ↗';
    document.querySelectorAll('[data-output]').forEach(el=>el.disabled=false);
    try{localStorage.setItem(storageKey,JSON.stringify(p));status('✓ 尺寸已在本机保存');}catch{status('尺寸已计算，可保存工单');}
  }catch(e){
    model=null;$('jobId').textContent='';$('printPlan').textContent='';
    $('canvas').innerHTML='<p>等待有效尺寸</p>';$('station').disabled=true;$('part').textContent='';
    $('metrics').textContent='请修正尺寸后检验。';
    for(const id of ['reading','edgeTable','printArea'])$(id).textContent='';
    document.querySelectorAll('[data-output]').forEach(el=>el.disabled=true);
    status(e.message,true);
  }
}
function download(name,type,data){
  const url=URL.createObjectURL(new Blob([data],{type})),a=document.createElement('a');
  a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1500);status('已生成 '+name);
}
$('params').oninput=compute;$('params').onsubmit=e=>e.preventDefault();
$('preset').onchange=()=>{const p=presets[$('preset').value];if(p)populate(p);};
$('station').oninput=drawSelection;
$('flatBtn').onclick=()=>{view='flat';drawSelection();};
$('formBtn').onclick=()=>{view='form';drawSelection();};
$('svgBtn').onclick=()=>download(model.id+'-pattern.svg','image/svg+xml',Drawing.svg(model));
$('csvBtn').onclick=()=>download(model.id+'-edges.csv','text/csv;charset=utf-8','triangle,edge,true_mm,flat_mm,x1_mm,y1_mm,x2_mm,y2_mm\r\n'+model.rows.map(e=>[e.id,e.edge,...[e.xyz,e.flat,...e.a,...e.b].map(v=>v.toFixed(7))].join(',')).join('\r\n')+'\r\n');
$('saveJob').onclick=()=>download(model.id+'-job.json','application/json',JSON.stringify({format:'eccentric-gore/1',id:model.id,scale:'1:1',calibration_mm:50,params:model.p},null,2));
$('openJob').onclick=()=>$('file').click();
$('file').onchange=async()=>{
  try{
    const f=$('file').files[0];if(!f)return;
    if(f.size>50000)throw Error('工单文件过大。');
    const j=JSON.parse(await f.text());if(j?.format!=='eccentric-gore/1')throw Error('请选择放样尺保存的版本 1 工单。');
    if(j.id!==undefined && j.id!==Gore.jobId(j.params))throw Error('工单编号与尺寸不符。');
    populate(j.params);status('已打开 '+f.name);
  }catch(e){status('打开失败：'+e.message,true);}
  finally{$('file').value='';}
};
function preparePrint(){$('printArea').innerHTML=model?Drawing.pages(model).html:'请修正工件尺寸后打印。';}
window.addEventListener('beforeprint',preparePrint);$('printBtn').onclick=()=>{preparePrint();window.print();};
try{const saved=JSON.parse(localStorage.getItem(storageKey));populate(saved||Gore.defaults);}catch{populate(Gore.defaults);}
