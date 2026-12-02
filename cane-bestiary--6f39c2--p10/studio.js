'use strict';
const $=id=>document.getElementById(id);
let recipe, request=0, frame=0;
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
}
function install(r) {
  Cane.validate(r);recipe=r;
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
