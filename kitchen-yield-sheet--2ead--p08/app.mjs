import {initialPlan, recipes, labels, menuRecipes} from './catalog.mjs';
import {validate, calculate, available, exportCsv, storeRecipe, planCatalog, originLabel} from './engine.mjs';
const $=id=>document.getElementById(id);
const escape=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const storageKey='kitchen-yield-sheet.plan.v1';
let plan=initialPlan(), stored=false;
let {products,forms,factors}=planCatalog(plan);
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
  ({products,forms,factors}=planCatalog(plan));
  $('name').value=plan.name;
  $('recipes').innerHTML=[...plan.custom,...recipes].map(r=>{
    const d=plan.dishes[r.id];
    return '<div class="dish"><label><input type="checkbox" data-dish="'+r.id+'" '+(d.on?'checked':'')+'><span><strong>'+escape(r.name)+'</strong><small>原配方 '+r.base+' 份</small></span></label><input class="serving" aria-label="'+escape(r.name)+'计划份数" inputmode="numeric" pattern="[0-9]+" maxlength="6" data-servings="'+r.id+'" value="'+d.servings+'" '+(d.on?'':'disabled')+'>'+(r.id.startsWith('recipe-')?'<button type="button" class="edit-recipe" data-edit="'+r.id+'">编辑食谱</button>':'')+'</div>';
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
    return '<option value="'+escape(opt.id)+'" '+(opt.id===f.id?'selected':'')+'>'+escape(opt.sku+' · '+product.form+' / '+originLabel(opt)+' · '+opt.source)+'</option>';
  }).join('');
  const sourced=f.url?'<a target="_blank" rel="noreferrer" href="'+escape(f.url)+'">'+escape(f.source)+' ↗</a>':escape(f.source);
  return '<div class="audit-line"><h3>'+escape(forms[i.form])+'</h3><div class="hint">原配方 '+i.q+' '+labels[i.unit]+' × '+row.servings+' / '+r.base+' 份</div><label for="f-'+row.key+'">供货形态与出成记录</label><select id="f-'+row.key+'" data-match="'+row.key+'">'+options+'</select><div class="source">'+originLabel(f)+' · '+sourced+'　每 1 '+labels[p.unit]+' 采购品得 '+escape(f.value)+' '+labels[f.unit]+' 净料</div><div class="formula"><b>净料 '+showQty(row.ep)+' '+labels[i.unit]+'</b><span>→</span><b>采购当量 ≈ '+showQty(row.need)+' '+labels[p.unit]+'</b></div><div class="proof">精确采购当量 '+row.need.exact()+' '+labels[p.unit]+' · '+f.sku+'</div></div>';
}
function render(){
  const {groups,lines}=calculate(plan),all=available(plan);
  const active=menuRecipes(plan).filter(r=>plan.dishes[r.id].on);
  $('menu-count').textContent=active.length+' 道已选';$('line-count').textContent=lines.length+' 条净料记录';
  $('export').disabled=!groups.length;
  if(!groups.length){
    $('totals').innerHTML='<p class="empty">勾选一道菜品即可生成采购单。</p>';
    $('details').innerHTML='<p class="empty">菜单中的食材换算将在这里列出。</p>';return;
  }
  const rows=groups.map(g=>{
    const p=g.product,u=labels[p.unit], options=p.steps.map(s=>'<option '+(s===g.step.show(6)?'selected':'')+' value="'+s+'">'+s+' '+u+'</option>').join('');
    return '<tr data-sku="'+g.sku+'"><td><strong>'+escape(p.name)+'</strong><small>'+escape(p.form)+'</small><small>'+g.sku+'</small></td><td><span class="mobile-label">采购当量 ≈</span>'+showQty(g.need)+' '+u+'</td><td><span class="mobile-label">购买增量</span><select aria-label="'+g.sku+' 购买增量" data-step="'+g.sku+'">'+options+'</select></td><td><span class="mobile-label">订购量</span><div class="amount">'+g.order.show(6)+' <span class="unit">'+u+'</span></div><small>'+g.packs.exact()+' 个增量</small></td><td><span class="mobile-label">采购余量 ≈</span>'+showQty(g.left)+' '+u+'</td></tr>';
  }).join('');
  $('totals').innerHTML='<table class="table" aria-label="供应品采购汇总"><thead><tr><th>采购品 / 料号</th><th>采购当量 ≈</th><th>购买增量</th><th>订购量</th><th>采购余量 ≈</th></tr></thead><tbody>'+rows+'</tbody></table><p class="calc-note">余量以采购形态计。换算明细和导出文件保留精确分数。</p>';
  $('details').innerHTML=active.map(r=>{
    const part=lines.filter(l=>l.recipe.id===r.id);
    return '<details data-recipe="'+r.id+'" '+(opened.has(r.id)?'open':'')+'><summary><span class="audit-summary"><span><b>'+escape(r.name)+'</b><small>'+plan.dishes[r.id].servings+' 份 · '+part.length+' 项净料</small></span><span class="caret" aria-hidden="true">›</span></span></summary>'+part.map(row=>auditLine(row,all)).join('')+'</details>';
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
    if(file.size>1048576) throw Error('文件超过 1 MiB');
    const next=validate(JSON.parse(await file.text()));plan=next;makeMenu();commitForm();if($('save').textContent==='已保存在本机')$('save').textContent='方案已导入并保存在本机';
  }catch(e){message('导入失败，当前方案保留。'+e.message);}finally{$('file').value='';}
};
function basisLabel(){const f=factors.find(x=>x.id===$('basis').value);$('yield-label').textContent='每 1 '+labels[products[f.sku].unit]+' 采购品可得净料（'+labels[f.unit]+'）';}
$('record').onclick=()=>{$('basis').replaceChildren(...factors.filter(f=>!f.identity).map(f=>makeOption(f.id,products[f.sku].name+'（'+products[f.sku].form+'）→ '+forms[f.form])));$('local-error').textContent='';$('local-form').reset();basisLabel();$('dialog').showModal();};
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

let editingId=null;
const newId=prefix=>prefix+'-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,8);
function makeOption(value,label){
  const opt=document.createElement('option');opt.value=value;opt.textContent=label;return opt;
}
function addIngredient(line={form:'melon',q:'',unit:'lb'},selected){
  const list=$('ingredient-list'), row=document.createElement('fieldset');
  row.innerHTML='<legend>净料</legend><label>净料形态<select class="i-form"></select></label><button type="button" class="supply-from-line">登记缺少的食材</button><div class="ingredient-quantity"><label>基准净料量<input class="i-qty" inputmode="decimal" required></label><label>单位<select class="i-unit"></select></label></div><label>供货规格与出成记录<select class="i-factor"></select></label><button type="button" class="remove-line">移除此行</button>';
  const form=row.querySelector('.i-form'), factor=row.querySelector('.i-factor'), unit=row.querySelector('.i-unit');
  form.append(...Object.entries(forms).map(([id,label])=>makeOption(id,label)));
  unit.append(...Object.entries(labels).map(([id,label])=>makeOption(id,label)));
  form.value=line.form;unit.value=line.unit;row.querySelector('.i-qty').value=line.q;
  function listFactors(){
    const matches=available(plan).filter(f=>f.form===form.value);
    factor.replaceChildren(...matches.map(f=>makeOption(f.id,f.sku+' · '+products[f.sku].form+' · '+f.source)));
    return matches;
  }
  listFactors();if(selected)factor.value=selected;
  row.querySelector('.supply-from-line').onclick=()=>openSupply(row);
  form.onchange=()=>{const matches=listFactors();if(matches[0])unit.value=matches[0].unit;};
  row.querySelector('.remove-line').onclick=()=>{row.remove();numberRows();};
  list.append(row);numberRows();
}
function numberRows(){
  const rows=$('ingredient-list').querySelectorAll('fieldset');
  rows.forEach((row,index)=>{
    row.querySelector('legend').textContent='净料 '+(index+1);
    row.querySelector('.remove-line').disabled=rows.length===1;
  });
  $('add-line').disabled=rows.length>=24;
}
function openRecipe(id=null){
  if(planError()){message('请先修正菜单中的输入');return;}
  editingId=id;
  const r=plan.custom.find(item=>item.id===id);
  $('editor-title').textContent=r?'编辑食谱':'新建食谱';
  $('recipe-name').value=r?.name??'';$('recipe-base').value=r?.base??'20';
  $('ingredient-list').replaceChildren();$('recipe-error').textContent='';
  if(r)r.lines.forEach((l,i)=>addIngredient(l,plan.choices[r.id+'.'+i]));else addIngredient();
  $('recipe-dialog').showModal();$('recipe-name').focus();
}
$('add-recipe').onclick=()=>openRecipe();
$('recipes').addEventListener('click',e=>{if(e.target.dataset.edit)openRecipe(e.target.dataset.edit);});
$('discard').onclick=()=>$('recipe-dialog').close();
$('add-line').onclick=()=>addIngredient();
$('recipe-form').onsubmit=e=>{
  e.preventDefault();
  const rows=[...$('ingredient-list').querySelectorAll('fieldset')];
  const id=editingId??newId('recipe');
  const recipe={id,name:$('recipe-name').value.trim(),base:Number($('recipe-base').value),lines:rows.map(row=>({
    form:row.querySelector('.i-form').value,q:row.querySelector('.i-qty').value.trim(),unit:row.querySelector('.i-unit').value
  }))};
  try{
    plan=storeRecipe(plan,recipe,rows.map(row=>row.querySelector('.i-factor').value));
    opened.add(id);makeMenu();commitForm();$('recipe-dialog').close();
    document.querySelector('[data-edit="'+id+'"]').focus();
  }catch(error){$('recipe-error').textContent=error.message;}
};

const stockUnits=Object.entries(labels).map(([value,label])=>({value,label}));
for(const field of ['stock-ap-unit','stock-ep-unit']){
  $(field).append(...stockUnits.map(({value,label})=>makeOption(value,label)));
}
function updateSupplyFields(){
  const direct=$('stock-identity').checked;
  if(direct){
    $('stock-ep-unit').value=$('stock-ap-unit').value;
    $('stock-value').value='1';
  }
  $('stock-value').readOnly=direct;$('stock-ep-unit').disabled=direct;
  const linked=$('stock-link').value;
  $('stock-ep').hidden=Boolean(linked);
  $('stock-ep').required=!linked;
  $('stock-value-label').textContent='每 1 '+labels[$('stock-ap-unit').value]+' 采购品产出的净料（'+labels[$('stock-ep-unit').value]+'）';
}
let supplyDraftRow=null;
function openSupply(row=null){
  supplyDraftRow=row;
  if(planError()){message('请先修正菜单中的输入');return;}
  $('supply-form').reset();$('stock-link').replaceChildren(makeOption('','新建净料形态'),...Object.entries(forms).map(([k,v])=>makeOption(k,v)));
  $('stock-error').textContent='';$('stock-ap-unit').value='kg';$('stock-ep-unit').value='kg';
  updateSupplyFields();$('supply-dialog').showModal();$('stock-name').focus();
}
$('new-supply').onclick=()=>openSupply();
$('stock-link').onchange=()=>{
  const linked=factors.find(f=>f.form===$('stock-link').value);
  if(linked)$('stock-ep-unit').value=linked.unit;
  updateSupplyFields();
};
for(const field of ['stock-identity','stock-ap-unit','stock-ep-unit'])$(field).onchange=updateSupplyFields;
$('cancel-supply').onclick=()=>$('supply-dialog').close();
$('supply-form').onsubmit=e=>{
  e.preventDefault();
  const linkForm=$('stock-link').value;
  const item={
    sku:$('stock-sku').value.trim().toUpperCase(),name:$('stock-name').value.trim(),apForm:$('stock-ap').value.trim(),
    linkForm,epForm:linkForm?forms[linkForm]:$('stock-ep').value.trim(),
    apUnit:$('stock-ap-unit').value,epUnit:$('stock-ep-unit').value,
    origin:$('stock-origin').value,steps:$('stock-steps').value.trim().split(/[,，\s]+/),
    value:$('stock-value').value.trim(),source:$('stock-source').value.trim(),url:$('stock-url').value.trim(),identity:$('stock-identity').checked
  };
  try{
    plan=validate({...plan,supplies:[...plan.supplies,item]});makeMenu();commitForm();$('supply-dialog').close();
    if(supplyDraftRow){
      for(const select of $('ingredient-list').querySelectorAll('.i-form')){
        const selected=select.value;
        select.replaceChildren(...Object.entries(forms).map(([id,label])=>makeOption(id,label)));
        select.value=selected;
      }
      const target=supplyDraftRow.querySelector('.i-form');
      target.value=item.linkForm||'form-'+item.sku;target.dispatchEvent(new Event('change'));
      supplyDraftRow.querySelector('.i-factor').value='spec-'+item.sku;
      supplyDraftRow.querySelector('.i-unit').value=item.epUnit;
      supplyDraftRow.querySelector('.i-qty').focus();
    }
    if($('save').textContent==='已保存在本机')$('save').textContent='供货食材已保存，可在食谱中选用';
  }catch(error){$('stock-error').textContent=error.message;}
};
