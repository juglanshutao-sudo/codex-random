'use strict';
const $=id=>document.getElementById(id);
let recipe, request=0, frame=0, point=null, pendingPoint=null;
const drafts=new Map();
const showError=m=>{$('error').hidden=!m;$('error').textContent=m;};
const status=m=>{$('status').textContent=m;};
function options(select,items,selected) {
  select.replaceChildren(...items.map(([v,t])=>new Option(t,v,false,String(v)===String(selected))));
}
function draw() {
  frame=0;
  $('print').innerHTML=Cane.plate(recipe);
  $('print').setAttribute('aria-busy','false');
  inspect(false);
  const stages=$('stages');
  stages.replaceChildren(...recipe.stages.map((id,i)=>{
    const b=document.createElement('button');
    b.setAttribute('aria-pressed',String(id===$('node').value));
    b.innerHTML=Cane.section(recipe,id,'s'+i+'_');
    b.append(document.createTextNode(recipe.nodes[id].label));
    b.onclick=()=>{$('node').value=id;nodeControls();draw();};
    return b;
  }));
}
function cursor() {
  const print=$('print'), pos=pendingPoint||point;
  print.querySelector('.target')?.remove();
  if(!pos)return;
  const marker=document.createElement('span');marker.className='target';marker.setAttribute('aria-hidden','true');
  marker.style.left=pos.x/720*100+'%';marker.style.top=pos.y/540*100+'%';print.append(marker);
}
function inspect(selectLeaf) {
  const panel=$('probePanel');
  cursor();
  $('miniEditor').hidden=true;
  if(!point){panel.hidden=true;return;}
  const hit=Cane.locate(recipe,point.x,point.y);
  panel.hidden=false;
  const detail=$('detail');
  if(!hit) {
    detail.replaceChildren();detail.hidden=true;$('branch').replaceChildren();
    $('probeTitle').textContent='此处为版纸。请在一枚玻璃切片内取样。';return;
  }
  const leaf=hit.branch.at(-1).id;
  if(selectLeaf) {
    $('node').value=leaf;nodeControls();
    $('slice').value=String(hit.index);sliceControls();
    for(const [i,b] of [...$('stages').children].entries()) b.setAttribute('aria-pressed',String(recipe.stages[i]===leaf));
  }
  const diameter=recipe.layout[hit.index].r*.38;
  detail.hidden=false;detail.innerHTML=Cane.plate(recipe,'lens_');
  const svg=detail.firstElementChild;
  svg.setAttribute('viewBox',[point.x-diameter/2,point.y-diameter/2,diameter,diameter].join(' '));
  svg.setAttribute('width','92');svg.setAttribute('height','92');
  svg.setAttribute('aria-label','取样点周围的局部放大');
  $('miniEditor').hidden=false;
  $('miniDetail').src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(new XMLSerializer().serializeToString(svg));
  $('miniCaption').textContent='切片 '+(hit.index+1)+' · 取样位置';
  $('probeTitle').textContent='切片 '+(hit.index+1)+' · '+recipe.nodes[leaf].label+' · '+recipe.nodes[leaf].fill.toUpperCase();
  $('branch').replaceChildren(...hit.branch.map(({id,child},i)=>{
    const b=document.createElement('button');
    b.textContent=recipe.nodes[id].label;
    b.setAttribute('aria-pressed',String(id===$('node').value));
    b.title=child===null?'此点的可见填色':'本层第 '+(child+1)+' 根子棒';
    b.onclick=()=>{
      $('node').value=id;nodeControls();
      if(child!==null){$('child').value=String(child);childControls();}
      draw();$('branch').children[i]?.focus({preventScroll:true});
    };
    return b;
  }));
}
$('print').onclick=e=>{
  if(!recipe)return;
  const rect=$('print').getBoundingClientRect();
  point={x:(e.clientX-rect.left)*720/rect.width,y:(e.clientY-rect.top)*540/rect.height};
  pendingPoint=null;inspect(true);
};
$('print').onkeydown=e=>{
  if(!recipe || !['ArrowUp','ArrowDown','ArrowLeft','ArrowRight','Enter',' '].includes(e.key))return;
  e.preventDefault();
  const l=recipe.layout[Number($('slice').value)];
  const old=pendingPoint||point||{x:l.x,y:l.y};
  if(e.key==='Enter'||e.key===' '){point={...old};pendingPoint=null;inspect(true);return;}
  const delta=e.shiftKey?12:2;
  const dx=e.key==='ArrowLeft'?-delta:e.key==='ArrowRight'?delta:0;
  const dy=e.key==='ArrowUp'?-delta:e.key==='ArrowDown'?delta:0;
  pendingPoint={x:Math.max(0,Math.min(720,old.x+dx)),y:Math.max(0,Math.min(540,old.y+dy))};
  cursor();
};
$('placeForm').onsubmit=e=>{
  e.preventDefault();
  const i=Number($('slice').value);
  const next={...recipe.layout[i],x:$('posX').valueAsNumber,y:$('posY').valueAsNumber,r:$('radius').valueAsNumber};
  const layout=recipe.layout.slice();layout[i]=next;
  try{Cane.validate({...recipe,layout});}
  catch(err){$('placementError').textContent=err.message;return;}
  recipe.layout=layout;
  options($('slice'),layout.map((l,k)=>[k,'切片 '+(k+1)+' · 半径 '+l.r]),i);
  sliceControls();changed('已更新切片的位置与半径');
};
function changed(message) {
  Cane.validate(recipe);
  if(!frame) frame=requestAnimationFrame(draw);
  status(message);
}
function childControls() {
  const c=recipe.nodes[$('node').value].children[Number($('child').value)];
  for(const id of ['childAngle','childScale']) $(id).disabled=!c;
  if(!c){$('childDeg').value='—';$('childWidth').value='—';return;}
  $('childAngle').value=c.angle;$('childDeg').value=c.angle+'°';
  $('childScale').value=Math.abs(c.sx);$('childWidth').value=Math.abs(c.sx).toFixed(3);
}
function nodeControls() {
  const n=recipe.nodes[$('node').value];
  $('color').value=n.fill;$('hex').value=n.fill.toUpperCase();
  options($('child'),n.children.length?n.children.map((c,i)=>[i,(i+1)+' · '+recipe.nodes[c.ref].label]):[['','无子棒']],0);
  $('child').disabled=!n.children.length;childControls();
}
function sliceControls() {
  const l=recipe.layout[Number($('slice').value)];
  $('angle').value=l.angle;$('deg').value=l.angle+'°';
  $('posX').value=l.x;$('posY').value=l.y;$('radius').value=l.r;$('placementError').textContent='';
}
function install(r) {
  Cane.validate(r);recipe=r;point=null;pendingPoint=null;
  $('number').textContent=r.number;$('artTitle').textContent=r.title;$('latin').textContent=r.latin;$('note').textContent=r.note;
  options($('node'),Object.entries(r.nodes).map(([id,n])=>[id,n.label]),Object.hasOwn(r.nodes,'pupil')?'pupil':r.root);
  options($('slice'),r.layout.map((l,i)=>[i,'切片 '+(i+1)+' · 半径 '+l.r]),0);
  nodeControls();sliceControls();draw();showError('');status('');
}
async function switchRecipe(id) {
  const token=++request;
  try{
    if(!drafts.has(id)){
      const res=await fetch('recipes/'+id+'.json'); if(!res.ok) throw Error('配方读取失败');
      drafts.set(id,Cane.validate(await res.json()));
    }
    if(token!==request) return;
    install(drafts.get(id));
    for(const b of document.querySelectorAll('[data-kind]')) b.setAttribute('aria-pressed',String(b.dataset.kind===id));
  }catch(e){if(token===request)showError(e.message+'。请使用 HTTP 启动本工作室。');}
}
for(const b of document.querySelectorAll('[data-kind]')) b.onclick=()=>switchRecipe(b.dataset.kind);
$('node').onchange=()=>{nodeControls();draw();};
$('child').onchange=childControls;$('slice').onchange=sliceControls;
$('color').oninput=e=>{recipe.nodes[$('node').value].fill=e.target.value;$('hex').value=e.target.value.toUpperCase();changed('已更新全部同源截面');};
$('angle').min=-360;$('angle').max=360;
$('angle').oninput=e=>{recipe.layout[Number($('slice').value)].angle=Number(e.target.value);sliceControls();changed('已旋转切片');};
for(const id of ['childAngle','childScale']) $(id).oninput=()=>{
  const c=recipe.nodes[$('node').value].children[Number($('child').value)];
  if(!c)return;
  if(id==='childAngle') c.angle=Number($(id).value);
  else c.sx=Math.sign(c.sx)*Number($(id).value);
  childControls();changed('已更新组束');
};
function download(blob,filename) {
  const url=URL.createObjectURL(blob), link=document.createElement('a');
  link.href=url;link.download=filename;link.click();setTimeout(()=>URL.revokeObjectURL(url),1500);
}
$('svg').onclick=()=>download(new Blob([Cane.plate(recipe)],{type:'image/svg+xml'}),recipe.id+'.svg');
$('saveLineage').onclick=()=>download(new Blob([Cane.lineage(recipe)],{type:'image/svg+xml'}),recipe.id+'-lineage.svg');
$('save').onclick=()=>download(new Blob([JSON.stringify(recipe,null,2)],{type:'application/json'}),recipe.id+'.json');
$('png').onclick=async()=>{
  const r=recipe, url=URL.createObjectURL(new Blob([Cane.plate(r)],{type:'image/svg+xml'}));
  try{
    const img=new Image();img.src=url;await img.decode();
    const canvas=document.createElement('canvas');canvas.width=1440;canvas.height=1080;
    canvas.getContext('2d').drawImage(img,0,0,1440,1080);
    const blob=await new Promise(ok=>canvas.toBlob(ok));if(!blob)throw Error('PNG 编码失败');
    download(blob,r.id+'.png');status('已导出 1440 × 1080 图版');
  }catch(e){showError(e.message);}finally{URL.revokeObjectURL(url);}
};
$('open').onchange=async e=>{
  const f=e.target.files[0];if(!f)return;
  const token=++request;
  try{
    if(f.size>524288)throw Error('配方上限 512 KiB');
    const r=Cane.validate(JSON.parse(await f.text()));
    if(token!==request)return;
    install(r);for(const b of document.querySelectorAll('[data-kind]'))b.setAttribute('aria-pressed','false');
    status('已载入 '+f.name);
  }catch(err){if(token===request)showError('载入失败：'+err.message);}finally{e.target.value='';}
};
switchRecipe('owl');
