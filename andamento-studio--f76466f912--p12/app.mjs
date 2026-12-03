import {W,H,COLORS,colorNames,presets,fresh,validate,layout,split,paint,svgText,pts} from './geometry.mjs';
const $=id=>document.getElementById(id), canvas=$('canvas'), key='andamento-studio-v1';
let inspecting=false;
let state=fresh(), model,mode='nodes',node=0,target=null,drag=null,trail=[],history=[],initialNote='';
try{
  const saved=localStorage.getItem(key);
  if(saved){const parsed=JSON.parse(saved);if(!validate(parsed))throw new Error();state=parsed;initialNote='已恢复本机草稿';}
}catch{initialNote='草稿未能读取，已打开起稿';}
const clone=()=>JSON.stringify(state);
const say=msg=>{$('status').textContent=msg;};
function save(){
  try{localStorage.setItem(key,clone());$('saved').textContent='草稿已存于本机';}
  catch{$('saved').textContent='本机存储不可用';}
}
function remember(before){
  if(before===clone())return;
  history.push(before);if(history.length>35)history.shift();
  save();$('undo').disabled=false;
}
function selected(){
  return target&&model.stones.find(s=>s.row===target.row&&target.at>=s.lo&&target.at<s.hi);
}
function selectStone(st){
  inspecting=false;
  say('');
  target=st?{row:st.row,at:(st.lo+st.hi)/2}:null;
}
function render(){
  model=layout(state);
  $('tiles').innerHTML=model.stones.map(s=>'<polygon data-stone="'+s.id+'" points="'+pts(s.poly)+'" fill="'+s.fill+'"/>').join('');
  $('total').textContent=model.stones.length;
  $('rowCount').textContent=presets[state.preset].rows.length;
  $('artName').textContent=presets[state.preset].name;
  $('preset').value=state.preset;
  for(const k of ['pitch','gap']){$(k).value=state[k];$(k+'Value').textContent=state[k].toFixed(1)+' u';}
  $('stagger').setAttribute('aria-pressed',state.stagger);
  $('align').setAttribute('aria-pressed',!state.stagger);
  const reasons={};
  model.holes.forEach(h=>reasons[h.reason]=(reasons[h.reason]||0)+1);
  $('warning').textContent=model.short?'路径过短，请重画或拉开控制点。':model.holes.length?'留空 '+model.holes.length+' 处 · '+Object.entries(reasons).map(([r,n])=>r+' '+n).join(' / ')+'。可缩小行宽或拉平曲线。':'';
  const {min,narrow}=model.seams;
  $('clearance').textContent=min?min.distance.toFixed(3):'—';
  $('seamInfo').textContent=min?(narrow.length?'有 '+narrow.length+' 对石缘低于目标 '+state.gap.toFixed(1)+' u。':'石缘净距均达到目标。'):'需要至少两片石。';
  $('locate').disabled=!min;
  $('repair').disabled=!state.repair&&(!min||!narrow.length);
  $('repair').setAttribute('aria-pressed',Boolean(state.repair));
  $('repair').textContent=state.repair?'取消修边':'修整窄缝';
  if(state.repair&&min)$('seamInfo').textContent+=' 已修整 '+(model.changed||0)+' 片。';
  controls();
}
function controls(){
  const st=selected();
  canvas.dataset.mode=mode;
  document.querySelectorAll('[data-tool]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.tool===mode));
  const line=model.table.filter((_,i)=>i%3===0).map(p=>p.xy);
  if(model.table.length)line.push(model.table.at(-1).xy);
  $('guides').innerHTML=mode==='nodes'?'<polyline fill="none" stroke="#fdf9e6" stroke-width="1.6" stroke-dasharray="5 6" points="'+pts(line)+'"/>'+state.points.map((p,i)=>'<g><circle cx="'+p[0]+'" cy="'+p[1]+'" r="'+(i===node?7:5.3)+'" fill="'+(i===node?'#ffca78':'#fff5d3')+'" stroke="#392e24" stroke-width="2"/><circle data-node="'+i+'" cx="'+p[0]+'" cy="'+p[1]+'" r="19" fill="transparent"/></g>').join(''):'';
  $('marks').innerHTML=(mode!=='view'?model.holes.map(h=>'<path d="M-3 -3l6 6m-6 0 6-6" stroke="#ffab76" stroke-width="2" transform="translate('+h.center.join(' ')+')"><title>'+h.reason+'</title></path>').join(''):'')+(mode==='stone'&&st?'<polygon fill="none" stroke="#ffe998" stroke-width="3" pointer-events="none" points="'+pts(st.poly)+'"/>':'');
  $('detail').hidden=true;
  function lens(point,ids,title,description){
    const [x,y]=point,r=26;
    $('lens').setAttribute('viewBox',[x-r,y-r,2*r,2*r].join(' '));
    const visible=model.stones.filter(st=>st.box[0]<x+r&&st.box[2]>x-r&&st.box[1]<y+r&&st.box[3]>y-r);
    $('lens').innerHTML=visible.map(st=>'<polygon points="'+pts(st.poly)+'" fill="'+st.fill+'" '+(ids.includes(st.id)?'stroke="#ffe293" stroke-width="1.6"':'')+'/>').join('');
    $('detailTitle').textContent=title;$('detailText').textContent=description;$('detail').hidden=false;
  }
  if(mode==='stone'&&st){
    const [x,y]=[(st.box[0]+st.box[2])/2,(st.box[1]+st.box[3])/2];
    const order=model.stones.filter(s=>s.row===st.row).indexOf(st)+1;
    lens([x,y],[st.id],'所选石片 · 第 '+(st.row+1)+' 行 / 第 '+order+' 片',colorNames[st.color]+' · 亮边标出当前可着色或拆分的轮廓。');
    $('marks').insertAdjacentHTML('beforeend','<g pointer-events="none" fill="none"><circle cx="'+x+'" cy="'+y+'" r="20" stroke="#251d18" stroke-width="5"/><circle cx="'+x+'" cy="'+y+'" r="20" stroke="#ffe39a" stroke-width="2.5"/></g>');
  }
  if(mode==='stone'&&inspecting&&!st&&model.seams.min){
    const seam=model.seams.min;
    const [a,b]=[seam.a,seam.b].map(id=>model.stones.find(st=>st.id===id));
    const x=(seam.first[0]+seam.second[0])/2,y=(seam.first[1]+seam.second[1])/2;
    lens([x,y],[a.id,b.id],'最窄缝 · '+seam.distance.toFixed(3)+' u',(a.row===b.row?'同在第 '+(a.row+1)+' 行。':'分属第 '+(a.row+1)+'、'+(b.row+1)+' 行。')+'亮边标出参与量测的两片。');
    $('marks').insertAdjacentHTML('beforeend',[a,b].map(st=>'<polygon pointer-events="none" fill="none" stroke="#ffcd71" stroke-width="2.2" points="'+pts(st.poly)+'"/>').join('')+'<circle pointer-events="none" cx="'+x+'" cy="'+y+'" r="20" fill="none" stroke="#ffcd71" stroke-width="3" stroke-dasharray="5 3"/>');
  }
  $('help').textContent={nodes:'拖动圆点改变石带。键盘用 [ ] 选点，方向键微调。',stone:'点选一片石，再换色或拆分。键盘用 [ ] 逐片选取。',draw:'在画板上连续划出新线，松手铺石。原有修片按相对位置保留。',view:'成品预览。导出的 SVG 只包含已铺石片和砂浆底色。'}[mode];
  $('split').disabled=mode!=='stone'||!st;
  $('stoneLabel').textContent=mode==='stone'&&st?'第 '+(st.row+1)+' 行 · '+colorNames[st.color]+' · '+((st.hi-st.lo)*model.length).toFixed(1)+' u':'选取石片后可换色或拆分。';
  document.querySelectorAll('[data-color]').forEach(b=>{b.disabled=mode!=='stone'||!st;b.setAttribute('aria-pressed',Boolean(mode==='stone'&&st&&st.color===Number(b.dataset.color)));});
}
$('swatches').innerHTML=COLORS.map((c,i)=>'<button style="background:'+c+'" data-color="'+i+'" aria-label="换为'+colorNames[i]+'" title="'+colorNames[i]+'"></button>').join('');
$('locate').onclick=()=>{const seam=model.seams.min;if(!seam)return;mode='stone';inspecting=true;target=null;controls();say('环内两片的最近石缘相距 '+seam.distance.toFixed(3)+' u。');};
const moveMode=m=>{mode=m;inspecting=false;say('');controls();};
document.querySelectorAll('[data-tool]').forEach(b=>b.onclick=()=>moveMode(b.dataset.tool));
function edit(fn){const before=clone();fn();remember(before);render();}
$('preset').onchange=e=>edit(()=>{state=fresh(Number(e.target.value));node=0;selectStone(null);mode='nodes';say('已切换起稿，可撤销。');});
$('repair').onclick=()=>edit(()=>{state.repair=!state.repair;inspecting=false;say(state.repair?'已按最近石缘修整窄缝。':'已恢复修边前轮廓。');});
$('stagger').onclick=()=>edit(()=>{state.stagger=true;});
$('align').onclick=()=>edit(()=>{state.stagger=false;});
for(const k of ['pitch','gap']){
  let before=null;
  $(k).oninput=e=>{before??=clone();state[k]=Number(e.target.value);render();};
  $(k).onchange=()=>{if(before!==null){remember(before);before=null;}};
}
$('undo').onclick=()=>{
  if(!history.length)return;
  state=JSON.parse(history.pop());node=Math.min(node,state.points.length-1);target=null;
  save();render();$('undo').disabled=!history.length;say('已撤销上一步。');
};
$('swatches').onclick=e=>{
  const b=e.target.closest('[data-color]'),st=selected();
  if(!b||!st||mode!=='stone')return;
  edit(()=>{say(paint(state,st,Number(b.dataset.color))?'已为石片换色。':'已达到手工配色上限。');});
};
$('split').onclick=()=>{
  const st=selected();if(!st)return;
  edit(()=>{if(split(state,st,model.length)){target.at=st.lo+(st.hi-st.lo)*.25;say('已将石片分成两片。');}else say('石片太短或达到拆分上限。');});
};
function coords(e){
  const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(canvas.getScreenCTM().inverse());
  return [Math.max(0,Math.min(W,p.x)),Math.max(0,Math.min(H,p.y))].map(Math.round);
}
canvas.addEventListener('pointerdown',e=>{
  if(e.button!==0||drag)return;
  canvas.focus({preventScroll:true});
  if(mode==='stone'){
    const el=e.target.closest('[data-stone]');selectStone(el&&model.stones.find(s=>s.id===el.dataset.stone));
    controls();return;
  }
  if(mode==='view')return;
  if(mode==='nodes'){
    const el=e.target.closest('[data-node]');if(!el)return;
    node=Number(el.dataset.node);controls();
  }else trail=[coords(e)];
  drag={id:e.pointerId,before:clone()};canvas.setPointerCapture(e.pointerId);
});
canvas.addEventListener('pointermove',e=>{
  if(!drag||e.pointerId!==drag.id)return;
  const p=coords(e);
  if(mode==='nodes'){state.points[node]=p;render();}
  else{if(Math.hypot(p[0]-trail.at(-1)[0],p[1]-trail.at(-1)[1])<2)return;trail.push(p);$('trace').innerHTML='<polyline fill="none" stroke="#ffcf80" stroke-width="3" points="'+pts(trail)+'"/>';}
});
function fitTrail(points,n){
  const sums=[0];
  for(let i=1;i<points.length;i++)sums.push(sums[i-1]+Math.hypot(points[i][0]-points[i-1][0],points[i][1]-points[i-1][1]));
  if(sums.at(-1)<45)return null;
  let j=1;
  return Array.from({length:n},(_,i)=>{
    const d=sums.at(-1)*i/(n-1);while(j<sums.length-1&&sums[j]<d)j++;
    const t=(d-sums[j-1])/(sums[j]-sums[j-1]||1);
    return points[j].map((v,k)=>Math.round(points[j-1][k]+(v-points[j-1][k])*t));
  });
}
function release(e){
  if(!drag||e.pointerId!==drag.id)return;
  const {before}=drag;drag=null;
  if(e.type==='pointercancel'){state=JSON.parse(before);say('已取消这次笔画。');}
  else{
    if(mode==='draw'){
      const end=coords(e);if(trail.at(-1).some((v,k)=>v!==end[k]))trail.push(end);
      const path=fitTrail(trail,state.points.length);
      if(path){state.points=path;node=0;target=null;mode='nodes';say('已沿笔迹重新铺石。');}else say('笔迹过短，请划出更长的线。');
    }
    remember(before);
  }
  $('trace').replaceChildren();trail=[];render();
}
canvas.addEventListener('pointerup',release);canvas.addEventListener('pointercancel',release);
canvas.addEventListener('keydown',e=>{
  if(e.key==='['||e.key===']'){
    const step=e.key===']'?1:-1;
    if(mode==='nodes')node=(node+step+state.points.length)%state.points.length;
    if(mode==='stone'&&model.stones.length){
      const count=model.stones.length, current=model.stones.indexOf(selected());
      const start=current===-1&&step<0?0:current;
      selectStone(model.stones[(start+step+count)%count]);
    }
    controls();e.preventDefault();return;
  }
  const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
  if(mode==='nodes'&&d){e.preventDefault();edit(()=>{state.points[node]=state.points[node].map((v,i)=>Math.min([W,H][i],Math.max(0,v+d[i]*(e.shiftKey?10:1))));});}
});
$('export').onclick=()=>{
  const url=URL.createObjectURL(new Blob([svgText(state,model)],{type:'image/svg+xml'}));
  const a=document.createElement('a');a.href=url;a.download='andamento-'+(state.preset+1)+'.svg';a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);say('已导出 '+model.stones.length+' 片。');
};
render();if(initialNote)$('saved').textContent=initialNote;
