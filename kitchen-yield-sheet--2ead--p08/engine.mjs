import {products, recipes, factors, labels, forms, menuRecipes} from './catalog.mjs';

function gcd(a,b) { while(b) [a,b]=[b,a%b]; return a<0n ? -a : a; }
export class Q {
  constructor(n,d=1n){
    if(d===0n) throw Error('分母必须大于零');
    const g=gcd(n,d)*(d<0n?-1n:1n); this.n=n/g; this.d=d/g;
  }
  static from(value){
    if(typeof value!=='number' && typeof value!=='string') throw Error('数量格式无效');
    const s=String(value);
    if(!/^(0|[1-9]\d{0,6})(\.\d{1,6})?$/.test(s)) throw Error('数量请填写最多六位小数的正数');
    const [a,b='']=s.split('.'); return new Q(BigInt(a+b),10n**BigInt(b.length));
  }
  mul(x){return new Q(this.n*x.n,this.d*x.d);}
  div(x){return new Q(this.n*x.d,this.d*x.n);}
  plus(x){return new Q(this.n*x.d+x.n*this.d,this.d*x.d);}
  minus(x){return new Q(this.n*x.d-x.n*this.d,this.d*x.d);}
  up(step){
    const x=this.div(step);
    return new Q((x.n+x.d-1n)/x.d).mul(step);
  }
  exact(){return this.d===1n ? String(this.n) : this.n+'/'+this.d;}
  show(places=4){
    const scale=10n**BigInt(places);
    const rounded=(2n*this.n*scale+this.d)/(2n*this.d);
    const part=(rounded%scale).toString().padStart(places,'0').replace(/0+$/,'');
    return String(rounded/scale)+(part?'.'+part:'');
  }
}
const weight={lb:new Q(45359237n,100000n),oz:new Q(45359237n,1600000n),g:new Q(1n),kg:new Q(1000n)};
export function convert(q,from,to){
  if(!Object.hasOwn(labels,from)||!Object.hasOwn(labels,to)) throw Error('未知单位');
  if(from===to) return q;
  if(Object.hasOwn(weight,from)&&Object.hasOwn(weight,to)) return q.mul(weight[from]).div(weight[to]);
  throw Error('容量、件数与重量之间需要该食材的专属出成记录');
}
function dictionary(x){return x!==null && typeof x==='object' && !Array.isArray(x);}
function requireOnly(obj,allowed,msg){
  if(!dictionary(obj)||Object.keys(obj).some(k=>!allowed.includes(k))) throw Error(msg);
}
function positive(value){
  const q=Q.from(value); if(q.n<=0n) throw Error('数量必须大于零'); return q;
}
const countedUnits=new Set(['each','can']);
function shortText(value,max){return typeof value==='string' && value.trim().length>0 && value.length<=max;}
export function planCatalog(plan){
  const stock={...products}, prep={...forms}, mappings=[...factors];
  const supplies=plan.supplies??[];
  if(!Array.isArray(supplies)||supplies.length>80) throw Error('每份方案最多登记 80 个供货料号');
  for(const item of supplies){
    requireOnly(item,['sku','name','apForm','epForm','apUnit','epUnit','steps','value','source','url','identity','linkForm','origin'],'供货记录字段无效');
    if(typeof item.sku!=='string'||!/^[A-Z][A-Z0-9_-]{1,19}$/.test(item.sku)||Object.hasOwn(stock,item.sku)) throw Error('采购料号重复或无效，使用 2 至 20 位大写字母、数字、横线或下划线');
    if(![item.name,item.apForm,item.epForm].every(x=>shortText(x,50))||!shortText(item.source,100)) throw Error('请填写采购品名、供货形态、净料形态与出成出处');
    if(!Object.hasOwn(labels,item.apUnit)||!Object.hasOwn(labels,item.epUnit)) throw Error('未知采购或净料单位');
    if(!['published','kitchen','supplier'].includes(item.origin)) throw Error('请选择出成出处类型');
    if(typeof item.identity!=='boolean') throw Error('请选择出成模式');
    const yieldAmount=positive(item.value);
    if(item.identity && (item.apUnit!==item.epUnit||yieldAmount.exact()!=='1')) throw Error('同形态直用要求相同单位，出成值为 1');
    if(!Array.isArray(item.steps)||!item.steps.length||item.steps.length>8) throw Error('请输入 1 至 8 个购买增量');
    const increments=item.steps.map(step=>{
      if(typeof step!=='string') throw Error('请用十进制字符串记录购买增量');
      const n=positive(step);
      if(countedUnits.has(item.apUnit)&&n.d!==1n) throw Error('按个或罐购买的增量应为整数');
      return n.show(6);
    });
    if(new Set(increments).size!==increments.length) throw Error('购买增量重复');
    if(typeof item.url!=='string'||item.url.length>400) throw Error('出处网址过长或无效');
    if(item.url){
      let u;try{u=new URL(item.url);}catch{throw Error('出处网址应为完整 HTTP(S) 链接');}
      if(!['http:','https:'].includes(u.protocol)) throw Error('出处网址应为 HTTP(S) 链接');
    }
    if(typeof item.linkForm!=='string')throw Error('净料形态关联无效');
    const form=item.linkForm||'form-'+item.sku;
    if(item.linkForm){
      const linked=mappings.find(f=>f.form===item.linkForm);
      if(!linked) throw Error('关联净料形态缺少出成记录');
      convert(Q.from(1),item.epUnit,linked.unit);
      if(item.epForm!==prep[form]) throw Error('关联净料的名称与记录不一致');
    }else{
      if(Object.values(prep).some(name=>normalizedName(name)===normalizedName(item.epForm))) throw Error('已有同名净料形态，请选择关联或填写不同名称');
      prep[form]=item.epForm.trim();
    }
    stock[item.sku]={name:item.name.trim(),form:item.apForm.trim(),unit:item.apUnit,steps:increments};
    mappings.push({id:'spec-'+item.sku,sku:item.sku,form,unit:item.epUnit,value:item.value,source:item.source.trim(),url:item.url,identity:item.identity,origin:item.origin});
  }
  return {products:stock,forms:prep,factors:mappings};
}
export function resolveLocal(record,catalog={products,factors}){
  requireOnly(record,['id','basis','value','source'],'本地记录的字段不正确');
  if(typeof record.id!=='string'||!/^local-[a-zA-Z0-9-]{1,64}$/.test(record.id)) throw Error('本地记录编号无效');
  const basis=catalog.factors.find(f=>f.id===record.basis);
  if(!basis || basis.identity) throw Error('同形态采购品不能重复扣除损耗');
  const val=positive(record.value);
  if(basis.unit===catalog.products[basis.sku].unit && Object.hasOwn(products,basis.sku) && val.n>val.d) throw Error('本表生鲜净料重量不能超过采购重量');
  if(typeof record.source!=='string'||!record.source.trim()||record.source.length>100) throw Error('本地记录需注明来源，最多 100 字');
  return {...basis,id:record.id,value:record.value,source:record.source.trim(),url:undefined,local:true,origin:'kitchen'};
}
export function originLabel(factor){
  const names={published:'公开出成表',kitchen:'厨房称量',supplier:'供货规格'};
  return names[factor.origin??(factor.identity?'supplier':'published')];
}
export function available(plan,catalog=planCatalog(plan)){
  return [...catalog.factors,...plan.local.map(record=>resolveLocal(record,catalog))];
}
function normalizedName(value){return value.normalize('NFKC').trim().toLocaleLowerCase('zh-CN');}
function checkRecipes(plan,all,formNames){
  if(!Array.isArray(plan.custom)||plan.custom.length>50) throw Error('每份方案最多保存 50 道自有食谱');
  const ids=new Set(recipes.map(r=>r.id)), names=new Set(recipes.map(r=>normalizedName(r.name)));
  for(const recipe of plan.custom){
    requireOnly(recipe,['id','name','base','lines'],'自有食谱字段无效');
    if(typeof recipe.id!=='string'||!/^recipe-[a-z0-9-]{1,64}$/.test(recipe.id)||ids.has(recipe.id)) throw Error('食谱编号重复或无效');
    if(typeof recipe.name!=='string'||!recipe.name.trim()||recipe.name.length>50) throw Error('菜名请填写 1 至 50 字');
    if(names.has(normalizedName(recipe.name))) throw Error('已有同名菜品，请用不同名称区分');
    ids.add(recipe.id); names.add(normalizedName(recipe.name));
    if(!Number.isSafeInteger(recipe.base)||recipe.base<1||recipe.base>100000) throw Error('原配方产份应为 1 至 100000 的整数');
    if(!Array.isArray(recipe.lines)||!recipe.lines.length||recipe.lines.length>24) throw Error('每道食谱需 1 至 24 行净料');
    recipe.lines.forEach((line,index)=>{
      requireOnly(line,['form','q','unit'],'净料行字段无效');
      if(typeof line.form!=='string'||!Object.hasOwn(formNames,line.form)) throw Error('第 '+(index+1)+' 行缺少已登记的净料形态及出成记录');
      try{
        const quantity=positive(line.q);
        const factor=all.find(f=>f.form===line.form);
        if(!factor) throw Error('缺少出成记录');
        convert(quantity,line.unit,factor.unit);
      }catch(error){throw Error('第 '+(index+1)+' 行：'+error.message);}
    });
  }
}
export function storeRecipe(plan,recipe,selected){
  const editing=plan.custom.some(r=>r.id===recipe.id);
  const custom=editing?plan.custom.map(r=>r.id===recipe.id?recipe:r):[...plan.custom,recipe];
  const dishes={...plan.dishes,[recipe.id]:plan.dishes[recipe.id]??{on:true,servings:recipe.base}};
  const choices=Object.fromEntries(Object.entries(plan.choices).filter(([key])=>!key.startsWith(recipe.id+'.')));
  selected.forEach((id,i)=>{choices[recipe.id+'.'+i]=id;});
  return validate({...plan,custom,dishes,choices});
}
export function validate(plan){
  if(plan?.version===1 && !Object.hasOwn(plan,'custom')) plan={...plan,version:2,custom:[]};
  if(plan?.version===2 && !Object.hasOwn(plan,'supplies')) plan={...plan,version:3,supplies:[]};
  requireOnly(plan,['version','name','dishes','choices','increments','local','custom','supplies'],'方案格式不正确');
  if(plan.version!==3 || typeof plan.name!=='string'||!plan.name.trim()||plan.name.length>60) throw Error('方案版本或名称无效');
  if(!Array.isArray(plan.local)||plan.local.length>100) throw Error('本地出成记录最多 100 条');
  if(!Array.isArray(plan.supplies)) throw Error('供货登记清单无效');
  const catalog=planCatalog(plan);
  const all=available(plan,catalog), ids=new Set(), values=new Set();
  for(const f of all){
    if(ids.has(f.id)) throw Error('出成记录编号重复');
    ids.add(f.id);
    const key=JSON.stringify([f.sku,f.form,Q.from(f.value).exact(),f.source]);
    if(values.has(key)) throw Error('同一因子和来源已经登记');
    values.add(key);
  }
  checkRecipes(plan,all,catalog.forms);
  const menu=menuRecipes(plan);
  requireOnly(plan.dishes,menu.map(r=>r.id),'菜谱编号无效');
  requireOnly(plan.choices,menu.flatMap(r=>r.lines.map((_,i)=>r.id+'.'+i)),'配方行编号无效');
  requireOnly(plan.increments,Object.keys(catalog.products),'商品编号无效');
  for(const [sku,step] of Object.entries(plan.increments)){
    if(!catalog.products[sku].steps.includes(step)) throw Error('该商品没有此购买增量');
  }
  for(const r of menu){
    const d=plan.dishes[r.id];
    requireOnly(d,['on','servings'],'缺少菜谱份数');
    if(typeof d.on!=='boolean'||!Number.isSafeInteger(d.servings)||d.servings<1||d.servings>100000) throw Error(r.name+'的份数应为 1 至 100000 的整数');
    r.lines.forEach((l,i)=>{
      const key=r.id+'.'+i;
      if(Object.hasOwn(plan.choices,key) && !all.some(f=>f.id===plan.choices[key]&&f.form===l.form)) throw Error('出成记录与配方形态不匹配');
    });
  }
  return plan;
}
export function calculate(plan){
  plan=validate(plan);
  const catalog=planCatalog(plan), all=available(plan,catalog), lines=[], groups=new Map();
  for(const recipe of menuRecipes(plan)){
    const d=plan.dishes[recipe.id]; if(!d.on) continue;
    recipe.lines.forEach((ingredient,i)=>{
      const key=recipe.id+'.'+i, candidates=all.filter(f=>f.form===ingredient.form);
      const factor=candidates.find(f=>f.id===plan.choices[key])??candidates[0];
      const ep=Q.from(ingredient.q).mul(Q.from(d.servings)).div(Q.from(recipe.base));
      const need=convert(ep,ingredient.unit,factor.unit).div(positive(factor.value));
      const row={key,recipe,ingredient,factor,ep,need,servings:d.servings,formLabel:catalog.forms[ingredient.form],product:catalog.products[factor.sku]};
      lines.push(row);
      const sku=factor.sku;
      if(!groups.has(sku)) groups.set(sku,{sku,product:catalog.products[sku],need:Q.from(0),lines:[]});
      const group=groups.get(sku); group.need=group.need.plus(need); group.lines.push(row);
    });
  }
  for(const g of groups.values()){
    g.step=Q.from(plan.increments[g.sku]??g.product.steps[0]);
    g.order=g.need.up(g.step); g.packs=g.order.div(g.step); g.left=g.order.minus(g.need);
  }
  return {lines,groups:[...groups.values()]};
}
function csvCell(value){
  let s=String(value??'');
  if(/^[\s]*[=+@-]/.test(s)) s="'"+s;
  return '"'+s.replaceAll('"','""')+'"';
}
export function exportCsv(plan){
  const {groups,lines}=calculate(plan);
  if(!lines.length) throw Error('请先选择菜品');
  const rows=[
    ['方案',plan.name],
    ['料号','采购品','供货形态','采购单位','未进位需求（精确）','购买增量','增量数','订购量','采购余量（精确）'],
    ...groups.map(g=>[g.sku,g.product.name,g.product.form,labels[g.product.unit],g.need.exact(),g.step.show(6),g.packs.exact(),g.order.show(6),g.left.exact()]),
    [],['菜品','基准份数','安排份数','净料形态','基准用量','净料量（精确）','净料单位','采购料号','每采购单位产出','出成单位','采购当量（精确）','采购单位','记录来源','出处链接','出处类型'],
    ...lines.map(l=>[l.recipe.name,l.recipe.base,l.servings,l.formLabel,l.ingredient.q,l.ep.exact(),labels[l.ingredient.unit],l.factor.sku,l.factor.value,labels[l.factor.unit],l.need.exact(),labels[l.product.unit],l.factor.source,l.factor.url,originLabel(l.factor)])
  ];
  return '\ufeff'+rows.map(row=>row.map(csvCell).join(',')).join('\r\n')+'\r\n';
}
