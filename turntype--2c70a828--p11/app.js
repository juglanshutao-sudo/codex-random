'use strict';
const byId = id=>document.getElementById(id);
const G=TurnGeometry, M=TurnModel, key='turntype.draft.v1';
let project=M.sample('mom'), turned=false, selected=0, ink=true;
let cursor=[3,4], stroke=null, keyboard=false, recovery='';
const undo=[], redo=[];
function snapshot(){return JSON.stringify({project,turned,selected});}
function loadSnapshot(raw){
  const data=JSON.parse(raw), next=M.read(data.project);
  project=next; turned=data.turned===true;
  selected=Number.isInteger(data.selected)&&data.selected>=0&&data.selected<next.front.length?data.selected:0;
}
try{const draft=localStorage.getItem(key);if(draft)loadSnapshot(draft);}
catch{recovery='草稿未能读取，已打开原创样版。';}
function status(msg){byId('status').textContent=msg;}
function persist(msg='草稿已保存在此浏览器'){
  try{localStorage.setItem(key,snapshot());status(msg);}
  catch{status('无法保存本机草稿，请使用「保存工程」下载。');}
}
function remember(previous){
  if(previous===snapshot())return;
  undo.push(previous);
  if(undo.length>100)undo.shift();
  redo.length=0;persist();historyButtons();
}
function historyButtons(){byId('undo').disabled=!undo.length;byId('redo').disabled=!redo.length;}
function historyStep(source,dest){
  if(!source.length)return;
  dest.push(snapshot());loadSnapshot(source.pop());render();persist();
}
function flip(){
  turned=!turned;selected=project.front.length-1-selected;cursor=[6-cursor[0],8-cursor[1]];
  render();persist('已切换至 '+(turned?'180°':'0°')+' 编辑视角');
}
const rowsSVG=rows=>M.rects([rows]);
function drawBoard(){
  const front=turned?project.back:project.front;
  const rows=M.view(project,turned)[selected], template=M.guide(front[selected]);
  const sub=[];
  for(let y=0;y<G.rows;y++) for(let x=0;x<G.cols;x++){
    const filled=rows[y][x]==='1';
    sub.push('<rect x="'+x+'" y="'+y+'" width="1" height="1" fill="'+(filled?'#782b45':'#fff6de')+'" stroke="'+(filled?'#8c4359':'#cabaa6')+'" stroke-width=".036"/>');
    if(byId('overlay').checked&&template[y][x]==='1')
      sub.push('<rect x="'+(x+.18)+'" y="'+(y+.18)+'" width=".64" height=".64" fill="none" stroke="'+(filled?'#fff6de':'#625b4e')+'" stroke-width=".07" stroke-dasharray=".13 .07"/>');
  }
  if(keyboard) sub.push('<rect x="'+(cursor[0]+.08)+'" y="'+(cursor[1]+.08)+'" width=".84" height=".84" fill="none" stroke="#2684b1" stroke-width=".14"/>');
  byId('board').innerHTML=sub.join('');
}
function proofs(){
  const n=project.front.length,active=turned?project.back:project.front,other=turned?project.front:project.back;
  byId('sheet').innerHTML=M.exportSvg(project,turned);
  byId('mini').innerHTML='<svg role="img" aria-label="'+other+' 对向读样" viewBox="0 0 '+G.width(n)+' 9" fill="currentColor">'+M.rects(M.view(project,!turned))+'</svg>';
  const oppositeSlot=n-1-selected;
  byId('peer').innerHTML=rowsSVG(M.view(project,!turned)[oppositeSlot]);
  byId('peer-label').textContent=(turned?'0°':'180°')+' 对向刻样';
  byId('peer-flip').setAttribute('aria-label','转到'+(turned?'正':'倒')+'向第 '+(oppositeSlot+1)+' 格 '+other[oppositeSlot]);
  byId('face').textContent=turned?'180°':'0°';byId('spec').textContent=active+' / '+n+' GLYPHS';
  byId('otherLabel').textContent=(turned?'0°':'180°')+' 对向读样 · '+other;
  byId('paperSize').textContent=((G.width(n)+12)*3)+' × 57 mm  ·  矢量纸签';
}
function render(){
  const active=turned?project.back:project.front, other=turned?project.front:project.back;
  const pair=active[selected]+' ↔ '+other[active.length-1-selected];
  byId('paircount').textContent=(selected+1)+' / '+active.length;
  byId('pairs').innerHTML='';
  [...active].forEach((ch,i)=>{
    const btn=document.createElement('button');btn.textContent=ch;
    btn.setAttribute('aria-pressed',String(i===selected));
    btn.setAttribute('aria-label','第 '+(i+1)+' 格 '+ch+' 对 '+other[active.length-1-i]);
    btn.addEventListener('click',()=>{selected=i;render();persist();byId('pairs').children[i].focus();});
    byId('pairs').appendChild(btn);
  });
  byId('editing').textContent=pair+'　'+(turned?'180°':'0°')+' 刻版';
  byId('g1label').textContent=(turned?'180°':'0°')+' 原模 '+active[selected];
  byId('g2label').textContent=(turned?'0°':'180°')+' 原模 '+other[active.length-1-selected];
  byId('g1').innerHTML=rowsSVG(M.guide(active[selected]));
  byId('g2').innerHTML=rowsSVG(M.guide(other[active.length-1-selected]));
  drawBoard();proofs();historyButtons();
}
function chooseBrush(add){ink=add;byId('paint').setAttribute('aria-pressed',String(ink));byId('erase').setAttribute('aria-pressed',String(!ink));}
function cell(event){
  const rect=byId('board').getBoundingClientRect();
  const x=Math.floor((event.clientX-rect.left)/rect.width*7),y=Math.floor((event.clientY-rect.top)/rect.height*9);
  return x>=0&&x<7&&y>=0&&y<9?[x,y]:null;
}
function mark(point){return M.dot(project,turned,selected,...point,ink);}
function paintTo(point){
  if(!point){stroke.last=null;return;}
  let [x,y]=stroke.last||point;
  const [tx,ty]=point,dx=Math.abs(tx-x),dy=-Math.abs(ty-y);
  const sx=x<tx?1:-1,sy=y<ty?1:-1;let error=dx+dy, dirty=false;
  while(true){
    dirty=mark([x,y])||dirty;if(x===tx&&y===ty)break;
    const twice=2*error;
    if(twice>=dy){error+=dy;x+=sx;}
    if(twice<=dx){error+=dx;y+=sy;}
  }
  cursor=point;stroke.last=point;if(dirty){proofs();drawBoard();}
}
const board=byId('board');
board.onfocus=()=>{keyboard=true;drawBoard();};
board.onpointerdown=e=>{
  if(e.button!==0||stroke)return;e.preventDefault();board.focus();keyboard=false;drawBoard();
  board.setPointerCapture(e.pointerId);stroke={id:e.pointerId,before:snapshot(),last:null};paintTo(cell(e));
};
board.onpointermove=e=>{if(stroke&&stroke.id===e.pointerId)paintTo(cell(e));};
function endStroke(e){if(stroke&&stroke.id===e.pointerId){remember(stroke.before);stroke=null;}}
board.onpointerup=endStroke;board.onpointercancel=endStroke;board.onlostpointercapture=endStroke;
board.onkeydown=e=>{
  const shifts={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
  if(e.key in shifts){e.preventDefault();keyboard=true;const [dx,dy]=shifts[e.key];cursor=[Math.min(6,Math.max(0,cursor[0]+dx)),Math.min(8,Math.max(0,cursor[1]+dy))];drawBoard();}
  if(e.key===' '||e.key==='Enter'){e.preventDefault();keyboard=true;const prev=snapshot();mark(cursor);remember(prev);render();}
  if(e.key.toLowerCase()==='b')chooseBrush(true);if(e.key.toLowerCase()==='e')chooseBrush(false);
};
board.onblur=()=>{keyboard=false;drawBoard();};
byId('overlay').onchange=drawBoard;
byId('paint').onclick=()=>chooseBrush(true);byId('erase').onclick=()=>chooseBrush(false);
byId('undo').onclick=()=>historyStep(undo,redo);byId('redo').onclick=()=>historyStep(redo,undo);byId('flip').onclick=flip;
byId('peer-flip').onclick=flip;
document.addEventListener('keydown',e=>{
  if(stroke||byId('create').open||e.target instanceof HTMLInputElement)return;
  if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'){e.preventDefault();if(e.shiftKey)historyStep(redo,undo);else historyStep(undo,redo);}
});
function replace(p){
  const previous=snapshot();project=p;turned=false;selected=0;render();remember(previous);persist();
}
byId('new').onclick=()=>{byId('creator').reset();byId('formError').textContent='';byId('create').showModal();byId('front').focus();};
byId('cancel').onclick=()=>byId('create').close();
byId('creator').onsubmit=e=>{
  e.preventDefault();
  try{replace(M.project(byId('front').value,byId('back').value));byId('create').close();}
  catch(err){byId('formError').textContent=err.message;}
};
document.querySelectorAll('[data-sample]').forEach(btn=>btn.onclick=()=>{replace(M.sample(btn.dataset.sample));byId('create').close();});
function download(content,mime,filename){
  const url=URL.createObjectURL(new Blob([content],{type:mime}));const a=document.createElement('a');
  a.href=url;a.download=filename;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),10000);
}
byId('save').onclick=()=>{download(JSON.stringify(project,null,2)+'\n','application/json',project.front+'-'+project.back+'.turntype.json');status('已下载可再次编辑的工程');};
byId('export').onclick=()=>{download(M.exportSvg(project,turned),'image/svg+xml',project.front+'-'+project.back+'-'+(turned?'180':'0')+'.svg');status('已按当前方向导出 SVG 名签');};
byId('open').onclick=()=>byId('file').click();
byId('file').onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  try{
    if(file.size>100000)throw Error('工程文件超过 100 KB。');
    let parsed;try{parsed=JSON.parse(await file.text());}catch{throw Error('文件不是有效的 JSON。');}
    if(parsed?.format==='turntype-proof'){
      const proof=TurnProof.read(parsed);
      replace(proof.project);ProofDesk.start(project,proof);status('已恢复校样及当时字版');
    }else{replace(M.read(parsed));status('已打开工程 '+project.front+' / '+project.back);}
  }catch(err){status('打开失败 · '+err.message+' 当前字版已保留。');}
  e.target.value='';
};
render();status(recovery||'本地字版 · 编辑后自动保存');
