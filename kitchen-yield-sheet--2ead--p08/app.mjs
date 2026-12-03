import {initialPlan, recipes, factors, products, forms, labels} from './catalog.mjs';
import {validate, calculate, available, exportCsv} from './engine.mjs';
const $=id=>document.getElementById(id);
const escape=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const storageKey='kitchen-yield-sheet.plan.v1';
let plan=initialPlan(), stored=false;
const opened=new Set([recipes[0].id]);
function message(text=''){ $('message').textContent=text; $('message').hidden=!text; }
try{
  const raw=localStorage.getItem(storageKey);
  if(raw){plan=validate(JSON.parse(raw));stored=true;}
}catch(e){message('无法读取原方案。当前显示教学菜单。'+e.message);}
function save(){
  try{localStorage.setItem(storageKey,JSON.stringify(plan));$('save').textContent='已保存在本机';}
  catch{$('save').textContent='本机保存失败，请备份方案';}
}
function makeMenu(){
  $('name').value=plan.name;
  $('recipes').innerHTML=recipes.map(r=>{
    const d=plan.dishes[r.id];
    return '<div class="dish"><label><input type="checkbox" data-dish="'+r.id+'" '+(d.on?'checked':'')+'><span><strong>'+r.name+'</strong><small>原配方 '+r.base+' 份</small></span></label><input class="serving" aria-label="'+r.name+'计划份数" inputmode="numeric" pattern="[0-9]+" maxlength="6" data-servings="'+r.id+'" value="'+d.servings+'" '+(d.on?'':'disabled')+'></div>';
  }).join('');
}
function planError(){
  if(!$('name').value.trim()) return '请填写方案名称';
  for(const el of document.querySelectorAll('[data-servings]:enabled')){
    if(!/^[1-9]\d{0,5}$/.test(el.value)||Number(el.value)>100000) return el.getAttribute('aria-label')+'应为 1 至 100000 的整数';
  }
  return '';
}
function commitForm(){
  const error=planError();
  for(const el of document.querySelectorAll('[data-servings]')){
    const valid=el.disabled||(/^[1-9]\d{0,5}$/.test(el.value)&&Number(el.value)<=100000);
    el.setAttribute('aria-invalid',String(!valid)); el.classList.toggle('invalid',!valid);
  }
  if(error){
    message(error);$('save').textContent='修改尚未保存';$('export').disabled=true;$('backup').disabled=true;
    $('totals').innerHTML='<p class="empty">修正输入后重新计算采购量。</p>';
    $('details').replaceChildren();$('line-count').textContent='';return;
  }
  plan.name=$('name').value.trim();
  document.querySelectorAll('[data-servings]:enabled').forEach(el=>{plan.dishes[el.dataset.servings].servings=Number(el.value);});
  message(); $('backup').disabled=false; render();save();
}
function showQty(q){return q.d===1n?q.show():q.show(4);}
function auditLine(row,all){
  const {factor:f,recipe:r,ingredient:i}=row,p=products[f.sku];
  const options=all.filter(opt=>opt.form===i.form).map(opt=>{
    const product=products[opt.sku];
    return '<option value="'+escape(opt.id)+'" '+(opt.id===f.id?'selected':'')+'>'+escape(product.form+' / '+(opt.local?'本地 · ':'')+opt.source)+'</option>';
  }).join('');
  const sourced=f.url?'<a target="_blank" rel="noreferrer" href="'+escape(f.url)+'">'+escape(f.source)+' ↗</a>':escape(f.source);
  return '<div class="audit-line"><h3>'+forms[i.form]+'</h3><div class="hint">原配方 '+i.q+' '+labels[i.unit]+' × '+row.servings+' / '+r.base+' 份</div><label for="f-'+row.key+'">供货形态与出成记录</label><select id="f-'+row.key+'" data-match="'+row.key+'">'+options+'</select><div class="source">'+(f.local?'本地记录 · ':'')+sourced+'　每 1 '+labels[p.unit]+' 采购品得 '+escape(f.value)+' '+labels[f.unit]+' 净料</div><div class="formula"><b>净料 '+showQty(row.ep)+' '+labels[i.unit]+'</b><span>→</span><b>采购当量 ≈ '+showQty(row.need)+' '+labels[p.unit]+'</b></div><div class="proof">精确采购当量 '+row.need.exact()+' '+labels[p.unit]+' · '+f.sku+'</div></div>';
}
function render(){
  const {groups,lines}=calculate(plan),all=available(plan);
  const active=recipes.filter(r=>plan.dishes[r.id].on);
  $('menu-count').textContent=active.length+' 道已选';$('line-count').textContent=lines.length+' 条净料记录';
  $('export').disabled=!groups.length;
  if(!groups.length){
    $('totals').innerHTML='<p class="empty">勾选一道菜品即可生成采购单。</p>';
    $('details').innerHTML='<p class="empty">菜单中的食材换算将在这里列出。</p>';return;
  }
  const rows=groups.map(g=>{
    const p=g.product,u=labels[p.unit], options=p.steps.map(s=>'<option '+(s===g.step.show()?'selected':'')+' value="'+s+'">'+s+' '+u+'</option>').join('');
    return '<tr data-sku="'+g.sku+'"><td><strong>'+p.name+'</strong><small>'+p.form+'</small><small>'+g.sku+'</small></td><td><span class="mobile-label">采购当量 ≈</span>'+showQty(g.need)+' '+u+'</td><td><span class="mobile-label">购买增量</span><select aria-label="'+g.sku+' 购买增量" data-step="'+g.sku+'">'+options+'</select></td><td><span class="mobile-label">订购量</span><div class="amount">'+g.order.show()+' <span class="unit">'+u+'</span></div><small>'+g.packs.exact()+' 个增量</small></td><td><span class="mobile-label">采购余量 ≈</span>'+showQty(g.left)+' '+u+'</td></tr>';
  }).join('');
  $('totals').innerHTML='<table class="table" aria-label="供应品采购汇总"><thead><tr><th>采购品 / 料号</th><th>采购当量 ≈</th><th>购买增量</th><th>订购量</th><th>采购余量 ≈</th></tr></thead><tbody>'+rows+'</tbody></table><p class="calc-note">余量以采购形态计。换算明细和导出文件保留精确分数。</p>';
  $('details').innerHTML=active.map(r=>{
    const part=lines.filter(l=>l.recipe.id===r.id);
    return '<details data-recipe="'+r.id+'" '+(opened.has(r.id)?'open':'')+'><summary><span class="audit-summary"><span><b>'+r.name+'</b><small>'+plan.dishes[r.id].servings+' 份 · '+part.length+' 项净料</small></span><span class="caret" aria-hidden="true">›</span></span></summary>'+part.map(row=>auditLine(row,all)).join('')+'</details>';
  }).join('');
  document.querySelectorAll('details').forEach(d=>d.addEventListener('toggle',()=>{
    if(!d.isConnected)return;
    if(d.open) opened.add(d.dataset.recipe); else opened.delete(d.dataset.recipe);
  }));
}
$('recipes').addEventListener('change',e=>{
  if(!e.target.dataset.dish)return;
  const id=e.target.dataset.dish; const d=plan.dishes[id];d.on=e.target.checked;
  const el=document.querySelector('[data-servings="'+id+'"]');el.disabled=!d.on;
  if(!d.on)el.value=d.servings;
  commitForm();
});
$('recipes').addEventListener('input',e=>{if(e.target.dataset.servings)commitForm();});
$('name').addEventListener('input',commitForm);
$('details').addEventListener('change',e=>{
  const key=e.target.dataset.match;if(!key)return;
  plan.choices[key]=e.target.value;commitForm();document.getElementById('f-'+key)?.focus();
});
$('totals').addEventListener('change',e=>{
  const key=e.target.dataset.step;if(!key)return;
  plan.increments[key]=e.target.value;commitForm();document.querySelector('[data-step="'+key+'"]')?.focus();
});
function download(name,type,data){
  const url=URL.createObjectURL(new Blob([data],{type}));
  const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
$('export').onclick=()=>download('净料采购单.csv','text/csv;charset=utf-8',exportCsv(plan));
$('backup').onclick=()=>download('净料方案.json','application/json',JSON.stringify(plan,null,2));
$('load').onclick=()=>$('file').click();
$('file').onchange=async()=>{
  const file=$('file').files[0];if(!file)return;
  try{
    if(file.size>150000) throw Error('文件超过 150 KB');
    const next=validate(JSON.parse(await file.text()));plan=next;makeMenu();commitForm();if($('save').textContent==='已保存在本机')$('save').textContent='方案已导入并保存在本机';
  }catch(e){message('导入失败，当前方案保留。'+e.message);}finally{$('file').value='';}
};
$('basis').innerHTML=factors.filter(f=>!f.identity).map(f=>'<option value="'+f.id+'">'+products[f.sku].name+'（'+products[f.sku].form+'）→ '+forms[f.form]+'</option>').join('');
function basisLabel(){const f=factors.find(x=>x.id===$('basis').value);$('yield-label').textContent='每 1 '+labels[products[f.sku].unit]+' 采购品可得净料（'+labels[f.unit]+'）';}
$('record').onclick=()=>{$('local-error').textContent='';$('local-form').reset();basisLabel();$('dialog').showModal();};
$('basis').onchange=basisLabel;$('cancel').onclick=()=>$('dialog').close();
$('local-form').onsubmit=e=>{
  e.preventDefault();
  try{
    if(planError())throw Error('请先修正菜单输入');
    const record={id:'local-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,8),basis:$('basis').value,value:$('yield').value.trim(),source:$('source').value.trim()};
    const next={...plan,local:[...plan.local,record]};validate(next);plan=next;commitForm();$('dialog').close();if($('save').textContent==='已保存在本机')$('save').textContent='已登记，可在逐菜换算中选用';
  }catch(err){$('local-error').textContent=err.message;}
};
makeMenu();render();$('save').textContent=stored?'已读取本机方案':'教学菜单 · 改动后自动保存';
