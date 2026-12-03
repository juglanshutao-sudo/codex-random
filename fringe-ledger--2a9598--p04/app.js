"use strict";
const $=id=>document.getElementById(id), percent=r=>(100*r).toFixed(1)+'%';
const lookup=['#263549','#456483','#a3b6bd','#f0d99d','#d58848','#864d42','#263549'];
function blend(a,b,t) {
  const channel=(start)=>Math.round(parseInt(a.substr(start,2),16)*(1-t)+parseInt(b.substr(start,2),16)*t);
  return 'rgb('+[1,3,5].map(channel).join(',')+')';
}
const colors=Array.from({length:256},(_,v)=>{
  const h=v*6/256,i=Math.floor(h);return blend(lookup[i],lookup[i+1],h-i);
});
let result, selected, seed=7, edgeIndex=0, activeTrace=null;
const cell=12;
function coords(i) {return [i%result.data.width,Math.floor(i/result.data.width)];}
function ref(i) {return '('+coords(i).join(', ')+')';}
function dot(i) {return coords(i).map(x=>(x+.5)*cell);}
function draw(id,score,tree) {
  const {data}=result, canvas=$(id);
  canvas.width=data.width*cell;canvas.height=data.height*cell;
  const c=canvas.getContext('2d');
  for(let i=0;i<data.visible.length;i++) {
    const [x,y]=coords(i).map(n=>n*cell);
    if(!data.visible[i]) {
      c.fillStyle=(i+Math.floor(i/data.width))%2===0?'#484854':'#727078';
    } else if(!score) {
      c.fillStyle=colors[data.wrapped[i]+128];
    } else {
      const err=score.error[i];
      c.fillStyle=err>0?'#d27640':err<0?'#476280':'#dbdecd';
    }
    c.fillRect(x,y,cell,cell);
  }
  if(id==='measured' && $('showCharges').checked) {
    for(const {x,y,value} of result.charges) {
      const cx=(x+1)*cell,cy=(y+1)*cell;
      c.fillStyle=value>0?'#fff':'#222';c.fillRect(cx-4,cy-4,8,8);
      c.strokeStyle=value>0?'#222':'#fff';c.lineWidth=1.4;
      c.beginPath();c.moveTo(cx-2.6,cy);c.lineTo(cx+2.6,cy);
      if(value>0){c.moveTo(cx,cy-2.6);c.lineTo(cx,cy+2.6);}c.stroke();
    }
  }
  if(tree && selected!==null) {
    const {path,first}=Phase.trace(data,tree,selected);
    if(path.length) {
      c.beginPath();
      path.forEach((i,j)=>{const [x,y]=dot(i);if(j)c.lineTo(x,y);else c.moveTo(x,y);});
      c.strokeStyle='#fff9e5';c.lineWidth=5.4;c.stroke();
      c.strokeStyle='#222a2e';c.lineWidth=2.7;c.stroke();
    }
    if(first) {
      c.beginPath();c.moveTo(...dot(first[0]));c.lineTo(...dot(first[1]));
      c.strokeStyle='#f12e57';c.lineWidth=7;c.stroke();
    }
  }
  if(selected!==null) {
    const [x,y]=dot(selected);
    c.beginPath();c.arc(x,y,9,0,2*Math.PI);c.strokeStyle='#fff';c.lineWidth=5;c.stroke();c.strokeStyle='#181e29';c.lineWidth=2;c.stroke();
  }
}
function updateProbe(){
  const {data,scan,quality,scanScore,qualityScore}=result;
  draw('measured');draw('scan',scanScore,scan);draw('quality',qualityScore,quality);
  const active=data.visible[selected];
  $('quick').textContent='像素 '+ref(selected);
  $('quickError').textContent=active?'扫描 '+scanScore.error[selected]+' 周 · 质量 '+qualityScore.error[selected]+' 周':'遮挡 · 无观测';
  $('coord').textContent='x, y  '+ref(selected);
  $('reading').textContent=active ? '观测 '+data.wrapped[selected]+' 格 · 测量真值 '+data.truth[selected]+' 格' : '此格被遮挡，无观测值。';
  const row=(name,tree,score)=>{
    const {path,first}=Phase.trace(data,tree,selected);
    return name+'　'+(score.error[selected]>0?'+':'')+score.error[selected]+' 周 / '+(path.length-1)+' 边 / '+(first?'首错 '+ref(first[0])+' → '+ref(first[1]):'沿途无错误边');
  };
  $('pathDetails').replaceChildren();
  if(active) for (const line of [row('扫描',scan,scanScore),row('质量',quality,qualityScore)]) {
    const div=document.createElement('div');div.textContent=line;$('pathDetails').append(div);
  }
  const anchor=active?' 当前锚点 '+ref(scan.anchor[selected])+'。':'';
  const split=scan.components>1?' 两岸各自固定锚点，岸间的整周偏移不可由观测确定。':'';
  const jump=$('step').value==='256'?' 与无台阶场景逐格比较，包裹值相同。':'';
  prepareTrace();
  $('notes').textContent=scan.components+' 个连通分量，'+result.charges.length+' 个非零闭环残差。'+anchor+split+jump+($('showCharges').checked?' 白底 + 为正环流，黑底 − 为负环流。':'');
}
function compute(){
  if($('seed').checkValidity() && $('seed').value) seed=Number($('seed').value);
  const amplitude=Number($('amp').value);
  const options={seed,amplitude,step:Number($('step').value),mask:$('mask').value};
  result=Phase.run(options,$('baseline').value);
  const witness=Phase.witnesses(options);
  $('witnessDetail').textContent=witness.observed+' 个有效像素中，'+witness.truthsChanged+' 个真值相差一周，'+witness.observationsChanged+' 个包裹值不同。';
  if(selected==null) selected=24*result.data.width+64;
  $('ampLabel').textContent=amplitude;
  $('scanRate').textContent=percent(result.scanScore.rate);
  $('qualityRate').textContent=percent(result.qualityScore.rate);
  $('shape').textContent='80 × 40 像素　/　'+result.scanScore.valid+' 格有效';
  updateProbe();
}
for (const id of ['measured','scan','quality']) {
  const canvas=$(id);
  canvas.onclick=e=>{
    const r=canvas.getBoundingClientRect(),w=result.data.width,h=result.data.height;
    const x=Math.min(w-1,Math.max(0,Math.floor((e.clientX-r.left)*w/r.width)));
    const y=Math.min(h-1,Math.max(0,Math.floor((e.clientY-r.top)*h/r.height)));
    selected=y*w+x;$('fine').classList.add('open');updateProbe();
  };
  canvas.onkeydown=e=>{
    const step={ArrowRight:[1,0],ArrowLeft:[-1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
    if(!step)return;
    e.preventDefault();
    move(...step);
  };
}
function move(dx,dy) {
  const [x,y]=coords(selected),{width:w,height:h}=result.data;
  selected=Math.min(h-1,Math.max(0,y+dy))*w+Math.min(w-1,Math.max(0,x+dx));
  updateProbe();
}
document.querySelectorAll('[data-move]').forEach(button=>{
  button.onclick=()=>move(...button.dataset.move.split(',').map(Number));
});
$('hideFine').onclick=()=>$('fine').classList.remove('open');
for(const id of ['amp','step','mask','baseline'])$(id).oninput=compute;
$('seed').onchange=()=>{
  if(!$('seed').checkValidity() || !$('seed').value){$('seed').value=seed;}
  compute();
};
$('reset').onclick=()=>{
  $('amp').value=120;$('mask').value='none';$('step').value=0;$('seed').value=7;
  $('showCharges').checked=false;$('baseline').value='scan';$('edgeMethod').value='scan';$('fine').classList.remove('open');selected=null;compute();
};
$('showCharges').oninput=updateProbe;
function prepareTrace() {
  const tree=result[$('edgeMethod').value];
  activeTrace=Phase.trace(result.data,tree,selected);
  const {path,first}=activeTrace;
  edgeIndex=first?path.indexOf(first[1]):Math.max(0,path.length-1);
  renderEdge();
}
function renderEdge() {
  const {path,first}=activeTrace;
  $('previousEdge').disabled=edgeIndex<=1;
  $('nextEdge').disabled=edgeIndex>=path.length-1;
  $('findFirst').disabled=!first;
  if(path.length<=1){
    $('edgeDetail').textContent=path.length?'当前像素是分量锚点，没有积分边。':'当前像素被遮挡。';
    return;
  }
  const a=path[edgeIndex-1],b=path[edgeIndex],d=result.data;
  const observed=Phase.gradient(d.wrapped,a,b), actual=d.truth[b]-d.truth[a];
  const contribution=(observed-actual)/256;
  $('edgeDetail').textContent='第 '+edgeIndex+' / '+(path.length-1)+' 边　'+ref(a)+' → '+ref(b)+'　｜　观测边差 '+observed+' 格，真实边差 '+actual+' 格，本边贡献 '+contribution+' 周。'+(first && a===first[0] && b===first[1]?' 这是第一条错误边。':'');
}
$('edgeMethod').oninput=prepareTrace;
$('previousEdge').onclick=()=>{edgeIndex--;renderEdge();};
$('nextEdge').onclick=()=>{edgeIndex++;renderEdge();};
$('findFirst').onclick=()=>{edgeIndex=activeTrace.path.indexOf(activeTrace.first[1]);renderEdge();};
for(const [id,step] of [['witnessA',0],['witnessB',256]]) {
  $(id).onclick=()=>{
    $('step').value=step;compute();
    $('measured').scrollIntoView({block:'center'});
    if(matchMedia('(max-width:700px)').matches) $('fine').classList.add('open');
  };
}
const last=columnSummary.at(-1);
$('posthoc').textContent='同样的 32 个种子、振幅 120、同一锚点，将扫描改成沿列积分，错格数由 '+pairedSummary[3].rowErrors.toLocaleString('en-US')+' 降到 '+last.column.toLocaleString('en-US')+'。质量引导仍错 '+last.quality.toLocaleString('en-US')+' 格，改善缩至 '+((last.column-last.quality)/last.count*100).toFixed(2)+' 个百分点。用图上的扫描方向选择器可检查每个种子。';
for (const r of pairedSummary) {
  const tr=document.createElement('tr');
  for (const value of [r.amplitude,percent(r.rowRate),percent(r.qualityRate),[r.wins,r.ties,r.losses].join(' / ')]) {
    const td=document.createElement('td');td.textContent=value;tr.append(td);
  }
  $('summary').append(tr);
}
$('delta').textContent=(pairedSummary[3].pairedDifference*100).toFixed(2);
compute();
