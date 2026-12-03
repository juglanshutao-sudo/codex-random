'use strict';
const $=id=>document.getElementById(id), R=window.Rope, levels=window.Plates.map(R.diagram);
const savedKey='rope-repair-p15-v1';
let saved={};
try {
  const parsed=JSON.parse(localStorage.getItem(savedKey));
  if(parsed && typeof parsed==='object' && !Array.isArray(parsed)) saved=parsed;
} catch {}
let level,history=[],current,ghost=true,highlight=null,notice='',play=null,possible=[],preview=false;
const point=v=>{const [x,y]=R.xy(v);return [43+x*57,33+y*57]};
const line=path=>path.map((v,i)=>(i?'L':'M')+point(v).join(' ')).join(' ');
const mid=f=>f.corners.map(point).reduce(([x,y],[a,b])=>[x+a/3,y+b/3],[0,0]);
const number=n=>String(n).padStart(2,'0');
const nameFace=i=>String.fromCharCode(65+Math.floor(i/2)%R.cols)+(Math.floor(i/(R.cols*2))+1)+(i%2?'b':'a');
function useLevel(index) {
  level=levels[index];play=null;highlight=null;preview=false;history=[];current=R.start(level);
  const old=saved[level.id];if(Array.isArray(old)) for(const id of old) {
    const r=R.move(level,current,id);if(!r.ok) break;
    current=r.state;history.push(id);
  }
  notice=R.same(current,level.goal)?'修复完成，所有绳段均与摹本吻合。':'点击绳旁的空心圈，拨动该三角片。';
  if(level.id==='fish' && !history.length){
    highlight=level.scramble.at(-1);
    notice='从带签的黄边三角起步，也可另选空心圈。';
  }
  $('tabs').innerHTML=levels.map((l,i)=>'<button aria-current="'+(l===level)+'" data-level="'+i+'"><b>'+number(i+1)+'</b>'+l.name+'</button>').join('');
  $('tabs').querySelectorAll('button').forEach(b=>b.onclick=()=>useLevel(+b.dataset.level));
  $('plateNo').textContent=number(index+1)+' / 03';$('levelName').textContent=level.name+' · '+level.subtitle;
  $('levelText').textContent=level.text;$('par').textContent=number(level.scramble.length);$('cross').textContent=number(level.crossings.length);
  const d=line(level.target);
  const overprint=level.crossings.map(c=>{
    const [a,b]=c.ports[c.over], p=point(c.node);
    const near=v=>point(v).map((w,i)=>p[i]+.20*(w-p[i])).join(' ');
    const segment='M'+near(a)+' L'+near(b);
    return '<path d="'+segment+'" stroke="#e9ead9" stroke-width="15"/><path d="'+segment+'" stroke="#254a3d" stroke-width="5"/>';
  }).join('');
  const extra={
    fish:'<circle cx="443" cy="182" r="5" fill="#254b41"/><path d="m360 148 6 15m3-11 6 15m-109 13 17 19-22-6"/>',
    sail:'<path d="m266 211 24-25m-11 26 13-13m-106 82h70m21 0h56"/>',
    key:'<ellipse cx="181" cy="203" rx="23" ry="34"/><path d="M305 164h130m-122 8h66"/>'
  }[level.id];
  $('reference').setAttribute('aria-label',level.name+'目标轮廓');
  $('reference').innerHTML='<defs><pattern id="hatch" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(32)"><path d="M0 0V9" stroke="#536b55" stroke-width="1.6"/></pattern></defs><g transform="translate(7,-10) scale(.40)"><path d="'+d+'" fill="url(#hatch)" fill-rule="evenodd" stroke="#254a3d" stroke-width="5" stroke-linejoin="round"/>'+overprint+'<g stroke="#3e6452" stroke-width="3.6" fill="none">'+extra+'</g></g>';
  render();
}
function save(){saved[level.id]=history.slice();try{localStorage.setItem(savedKey,JSON.stringify(saved))}catch{}}
function trial(id) {
  if(play) return;
  if(R.same(current,level.goal)){notice='这张图已修复。可撤一步，或选择另一张摹本。';render();return}
  const m=R.move(level,current,id);
  if(!m.ok){selectFace(id);return}
  current=m.state;history.push(id);save();highlight=null;
  notice=R.same(current,level.goal)?'修复完成！可在动作记录中逐帧回放。':nameFace(id)+(m.witness.added.length===3?' 已放出一角。':' 已收回一角。');
  render();
}
function hintStep(){
  const canonical=level.scramble.slice().reverse();
  const path=[...history.slice().reverse(),...canonical];
  // Walking this route always returns to a certified solution. Erase repeated states.
  let s=current, route=[],keys=[JSON.stringify(s)];
  for(const id of path){const m=R.move(level,s,id);s=m.state;const key=JSON.stringify(s);
    const last=keys.indexOf(key);
    if(last>=0){route=route.slice(0,last);keys=keys.slice(0,last+1)}
    else{route.push(id);keys.push(key)}
  }
  return route[0];
}
function cord(d){
  const coords=d.match(/-?[0-9]+(?:\.[0-9]+)?/g).map(Number);
  const marks=[];
  for(let i=0;i+3<coords.length;i+=2){
    const [x,y,u,v]=coords.slice(i,i+4),len=Math.hypot(u-x,v-y);
    const dx=(u-x)/len,dy=(v-y)/len;
    const set=(along,across)=>[(x+dx*along-dy*across).toFixed(2),(y+dy*along+dx*across).toFixed(2)].join(' ');
    for(let k=3;k<len-2;k+=5.7) marks.push('M'+set(k-1.7,-2.4)+' Q'+set(k+1.1,-1)+' '+set(k+1.6,2.45));
  }
  return '<path d="'+d+'" fill="none" stroke="#15392f" stroke-width="10" opacity=".8" transform="translate(0 1.8)"/><path d="'+d+'" fill="none" stroke="#a26a32" stroke-width="8"/><path d="'+d+'" fill="none" stroke="#ecc37b" stroke-width="6.3"/><path d="'+marks.join(' ')+'" fill="none" stroke="#9a6a38" stroke-width="1.15"/><path d="'+d+'" fill="none" stroke="#ffeac1" opacity=".45" stroke-width="1.05" transform="translate(-.8,-1.05)"/>';
}
const obstacleNames={empty:'空片',peg:'片内障碍钉',occupied:'角上有绳',anchor:'固定钉',crossing:'固定交叉',seam:'缝合钉',separate:'分开的绳段',invariant:'绳图约束'};
function selectFace(id) {
  const m=R.move(level,current,id);
  highlight=id;
  notice=m.ok?'已选 '+nameFace(id)+'。确认局部预览后可拨动。':nameFace(id)+' 无法拨动：'+m.reason+'。';
  render();
}
function selectionArt(f,m) {
  const [x,y]=mid(f), corners=f.corners.map(point);
  const polygon=corners.map(([a,b],i)=>(i?'L':'M')+(x+.76*(a-x))+' '+(y+.76*(b-y))).join(' ')+'Z';
  const color=m.ok?'#ffe49a':'#ffab83';
  let body='<path d="'+polygon+'" fill="none" stroke="#23443b" stroke-width="5.4" vector-effect="non-scaling-stroke"/><path class="spot-outline" d="'+polygon+'" stroke="'+color+'" fill="'+color+'" fill-opacity=".24"/>';
  if(m.ok){
    body+='<path d="'+line(m.witness.added)+'" stroke="#82f1e2" stroke-width="4" fill="none" stroke-dasharray="5 3"/>';
  }else{
    const o=m.obstacle, p=o.node===null?[x,y]:point(o.node);
    for(const strand of o.strands){body+='<path d="'+line(strand)+'" fill="none" stroke="#ffae81" stroke-width="2.8" stroke-dasharray="4 3"/>'}
    if(o.kind!=='empty')body+='<circle cx="'+p[0]+'" cy="'+p[1]+'" r="10" fill="none" stroke="#ffad84" stroke-width="3" vector-effect="non-scaling-stroke"/>';
  }
  const left=x>465?x-62:x+29, top=y<67?y+19:y-37;
  const label='<g class="board-badge" data-select="'+f.id+'"><path d="M'+x+' '+y+' L'+(left+21)+' '+(top+10)+'" stroke="'+color+'" stroke-width="1.5"/><rect x="'+left+'" y="'+top+'" width="43" height="21" rx="3" fill="'+color+'" stroke="#25463a"/><text x="'+(left+21.5)+'" y="'+(top+15.5)+'" text-anchor="middle">'+nameFace(f.id)+'</text></g>';
  return {body,label};
}
function detail(f,m){
  const o=m.obstacle, coords=f.corners.map(point), x=Math.min(...coords.map(p=>p[0]))-20,y=Math.min(...coords.map(p=>p[1]))-11;
  $('closeup').setAttribute('viewBox',[x,y,97,80].join(' '));
  const region=line([...f.corners,f.corners[0]]);
  let art='<path d="'+region+'" fill="#335b4f" stroke="#8ca99d" stroke-width="1.5"/>';
  if(m.ok){
    art+='<path d="'+line(m.witness.removed)+'" fill="none" stroke="#e9b66a" stroke-width="6" stroke-linejoin="round"/><path d="'+line(m.witness.added)+'" fill="none" stroke="#82f1e2" stroke-width="4" stroke-dasharray="5 3"/>';
    $('detailTitle').textContent=nameFace(f.id)+' · '+(m.witness.added.length===3?'放出一角':'收回一角');
    $('detailText').textContent='金色是原绳段，青色虚线是落点。';
  }else{
    const inside=new Set(f.edges);
    for(const [i,v] of current.path.slice(1).entries()){
      if(inside.has(R.edge(current.path[i],v)))art+='<path d="'+line([current.path[i],v])+'" stroke="#efc581" stroke-width="5"/>';
    }
    for(const arc of o.strands)art+='<path d="'+line(arc)+'" fill="none" stroke="#ffa987" stroke-width="3" stroke-dasharray="5 2"/>';
    const [a,b]=o.node===null?mid(f):point(o.node);
    if(o.kind!=='empty')art+='<circle cx="'+a+'" cy="'+b+'" r="6" stroke="#ffad84" fill="#583e31" stroke-width="3"/>';
    $('detailTitle').textContent=nameFace(f.id)+' · '+obstacleNames[o.kind];
    const explanations={
      empty:'三条片边都没有绳段可以拨动。',
      peg:'圈内的钉位于整片扫过的区域中。',
      occupied:'圈内格点已有绳通过，虚线标出占用绳段。',
      crossing:'圈内两股绳共享交点，四条入出边已固定。',
      anchor:'圈内的固定钉压住两边相接的绳角。',
      seam:'圈内是绳的起终点，两侧绳端在此缝合。',
      separate:'标出的绳段来自不同的连续弧。'
    };
    $('detailText').textContent=explanations[o.kind]||m.reason+'。';
  }
  $('closeup').innerHTML=art;$('applyMove').hidden=!m.ok;$('details').dataset.kind=m.ok?'move':o.kind;
}
function drawBoard(s) {
  const board=$('board'), solved=R.same(s,level.goal);
  possible=(!play&&!solved)?level.mesh.filter(f=>R.move(level,s,f.id).ok).map(f=>f.id):[];
  const parts=['<defs><pattern id="grain" width="12" height="12" patternUnits="userSpaceOnUse"><circle cx="2" cy="3" r=".65" fill="#d5d6b9" opacity=".21"/><circle cx="7" cy="9" r=".5" fill="#112e29" opacity=".25"/></pattern><radialGradient id="felt"><stop stop-color="#315d52"/><stop offset="1" stop-color="#234b44"/></radialGradient><radialGradient id="brass" cx="34%" cy="23%"><stop stop-color="#f8cca1"/><stop offset=".55" stop-color="#d18958"/><stop offset="1" stop-color="#9e5b3f"/></radialGradient></defs><rect width="600" height="408" fill="url(#felt)"/><rect width="600" height="408" fill="url(#grain)"/>'];
  parts.push('<g aria-hidden="true" fill="none" stroke="#9db09a" stroke-width=".7" opacity=".28">');
  for(const e of level.meshEdges){const [a,b]=e.split('-').map(Number);parts.push('<path d="'+line([a,b])+'"/>')}
  parts.push('</g><g aria-hidden="true" font-family="monospace" font-size="9" fill="#b2c0ab" text-anchor="middle">');
  for(let x=0;x<R.cols;x++)parts.push('<text x="'+(71.5+57*x)+'" y="20">'+String.fromCharCode(65+x)+'</text>');
  for(let y=0;y<R.rows;y++)parts.push('<text x="25" y="'+(64+57*y)+'">'+(y+1)+'</text>');
  parts.push('</g><g aria-hidden="true">');
  for(let y=0;y<=R.rows;y++)for(let x=0;x<=R.cols;x++){const [a,b]=point(R.vertex(x,y));parts.push('<circle cx="'+a+'" cy="'+b+'" r="1.75" fill="#8aa393" opacity=".75"/>')}
  for(const [cx,cy] of [[13,13],[587,13],[13,395],[587,395]]) parts.push('<circle cx="'+cx+'" cy="'+cy+'" r="3.7" fill="#788c75"/><path d="m'+(cx-1.5)+' '+(cy+1.5)+' 3 -3" stroke="#354e42" stroke-width="1.3"/>');
  parts.push('</g>');
  if(ghost)parts.push('<path aria-hidden="true" d="'+line(level.target)+'" fill="none" stroke="#e3e9ce" stroke-width="3.4" stroke-dasharray="6 5" stroke-linejoin="round"/>');
  parts.push('<g aria-hidden="true" stroke-linecap="round" stroke-linejoin="round">'+cord(line(s.path)));
  for(const c of level.crossings) {
    const [a,b]=c.ports[c.over], [x,y]=point(c.node);
    const local=[a,b].map(v=>{const [q,w]=point(v);return [(x+(q-x)*.29),(y+(w-y)*.29)]});
    const d='M'+local[0].join(' ')+' L'+local[1].join(' ');
    parts.push('<path d="'+d+'" fill="none" stroke="#244d44" stroke-width="14"/>'+cord(d));
  }
  parts.push('</g><g aria-hidden="true">');
  for(const id of level.pegs){const [x,y]=mid(level.mesh[id]);parts.push('<g transform="translate('+x+' '+y+')"><ellipse cy="3" rx="6.5" ry="4.5" fill="#162d25" opacity=".65"/><circle r="5.4" fill="url(#brass)" stroke="#633e2a" stroke-width="1"/><path d="m-2 1 4-2" stroke="#674831" stroke-width="1.2"/></g>')}
  for(const id of level.locked){const [x,y]=point(id);parts.push('<circle cx="'+x+'" cy="'+y+'" r="6.3" fill="url(#brass)" stroke="#543d28" stroke-width="1.6"/><circle cx="'+(x-1)+'" cy="'+(y-1)+'" r="1.7" fill="#ffe4ae"/>')}
  for(const id of possible){
    if(id===highlight)continue;
    const [x,y]=mid(level.mesh[id]);
    parts.push('<circle cx="'+x+'" cy="'+y+'" r="4.3" fill="#31574c" stroke="#abc9aa" stroke-width="1.8" opacity="'+(highlight===null?1:.53)+'"/>');
  }
  parts.push('</g>');
  const selected=highlight!==null&&!play&&!solved;
  $('details').hidden=!selected;
  let label='';
  if(selected){
    const f=level.mesh[highlight], m=R.move(level,s,highlight),art=selectionArt(f,m);
    parts.push('<g aria-hidden="true">'+art.body+'</g>');
    label=art.label;detail(f,m);
  }
  for(const f of level.mesh)parts.push('<path class="hit" data-face="'+f.id+'" d="'+line([...f.corners,f.corners[0]])+'" fill="transparent"><title>'+nameFace(f.id)+'</title></path>');
  parts.push(label);
  board.innerHTML=parts.join('');
}
function render(){
  const s=play?play.states[play.frame]:current,done=R.same(current,level.goal);
  const hits=new Set(R.edges(s.path)),want=R.edges(level.target);$('edgeCount').textContent='吻合 '+want.filter(e=>hits.has(e)).length+' / '+want.length+' 段';
  drawBoard(s);$('steps').textContent=number(play?play.frame:history.length);
  $('feedback').textContent=play?'回放中 · '+(play.frame===0?'原始绳图':nameFace(play.actions[play.frame-1])+' 拨动完毕'):notice;
  $('undo').disabled=!!play||!history.length;$('hint').disabled=!!play||done;
  $('replay').disabled=!!play||!history.length;$('reset').disabled=!!play||!history.length;
  $('inspect').disabled=!!play||done;$('preview').disabled=!!play||done;$('preview').setAttribute('aria-pressed',String(preview));$('preview').textContent=preview?'✓ 预览拨位':'预览拨位';
  $('demo').disabled=!!play;$('player').hidden=!play;
  $('ghost').textContent=(ghost?'✓ ':'○ ')+'显示摹线';$('ghost').setAttribute('aria-pressed',String(ghost));
  $('ledger').textContent=history.length?'最近拨位　'+history.slice(-4).map(nameFace).join(' → '):'拨动绳段后，这里会记下每一步。';
  if(play){$('replayLabel').textContent=play.title+'　'+play.frame+' / '+play.actions.length;$('back').disabled=play.frame===0;$('forward').disabled=play.frame===play.actions.length;}
}
function revealBoard(){
  const rect=$('board').getBoundingClientRect();
  if(rect.top<32 || rect.bottom>innerHeight-90) $('board').scrollIntoView({block:'center'});
}
function playback(actions,title){
  let s=R.start(level);const states=[s];
  for(const id of actions){const m=R.move(level,s,id);if(!m.ok)throw Error(m.reason);s=m.state;states.push(s)}
  play={states,actions:actions.slice(),frame:0,title};highlight=null;render();$('forward').focus({preventScroll:true});revealBoard();
}
$('board').addEventListener('click',e=>{
  if(play||R.same(current,level.goal))return;
  const badge=e.target.closest('[data-select]');
  const raw=badge?badge.dataset.select:e.target.dataset.face;
  if(raw===undefined)return;
  if(preview)selectFace(+raw);else trial(+raw);
});
$('applyMove').onclick=()=>{if(highlight!==null)trial(highlight)};
$('preview').onclick=()=>{
  preview=!preview;
  if(!preview)highlight=null;
  notice=preview?'点任意三角片，可以先看结果。':'点绳旁空心圈，即可直接拨动。';
  render();if(preview)revealBoard();
};
$('inspect').onclick=()=>{
  const found=new Map();
  for(const f of level.mesh){const m=R.move(level,current,f.id);if(!m.ok&&m.obstacle.kind!=='empty'&&!found.has(m.obstacle.kind))found.set(m.obstacle.kind,f.id)}
  const list=[...found.values()];if(list.length){selectFace(list[(list.indexOf(highlight)+1)%list.length]);revealBoard()}
};
$('board').addEventListener('keydown',e=>{
  if(!possible.length)return;
  if(['ArrowRight','ArrowDown','ArrowLeft','ArrowUp'].includes(e.key)){e.preventDefault();const forward=['ArrowRight','ArrowDown'].includes(e.key);let i=possible.indexOf(highlight);if(i<0)i=forward?-1:0;highlight=possible[(i+(forward?1:-1)+possible.length)%possible.length];notice='已选 '+nameFace(highlight)+'，按回车拨动。';render()}
  else if(e.key==='Enter'||e.key===' '){e.preventDefault();trial(highlight??possible[0])}
});
$('hint').onclick=()=>{highlight=hintStep();notice='黄边三角 '+nameFace(highlight)+' 已标出，点击该片或下方按钮。';render()};
$('undo').onclick=()=>{const id=history.pop(),m=R.move(level,current,id);current=m.state;save();highlight=null;notice='已撤回 '+nameFace(id)+'。';render()};
$('reset').onclick=()=>{history=[];current=R.start(level);highlight=null;notice='已回到初始绳图。';save();render()};
$('replay').onclick=()=>playback(history,'我的回放');$('demo').onclick=()=>playback(level.scramble.slice().reverse(),'标准回放');
$('back').onclick=()=>{play.frame--;render()};$('forward').onclick=()=>{play.frame++;render()};
$('endReplay').onclick=()=>{play=null;notice='已返回你的修复进度。';render()};
$('ghost').onclick=()=>{ghost=!ghost;render()};
$('helpBtn').onclick=()=>$('help').showModal();$('closeHelp').onclick=()=>$('help').close();
$('download').onclick=()=>{const certificate=R.cert(level,history);R.verify(level,certificate);const url=URL.createObjectURL(new Blob([JSON.stringify(certificate,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=level.id+'-rope.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
useLevel(0);
