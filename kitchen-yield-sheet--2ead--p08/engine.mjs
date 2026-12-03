import {products, recipes, factors, labels, forms} from './catalog.mjs';

function gcd(a,b) { while(b) [a,b]=[b,a%b]; return a<0n ? -a : a; }
export class Q {
  constructor(n,d=1n){
    if(d===0n) throw Error('分母必须大于零');
    const g=gcd(n,d)*(d<0n?-1n:1n); this.n=n/g; this.d=d/g;
  }
  static from(value){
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
export function resolveLocal(record){
  requireOnly(record,['id','basis','value','source'],'本地记录的字段不正确');
  if(typeof record.id!=='string'||!/^local-[a-zA-Z0-9-]{1,64}$/.test(record.id)) throw Error('本地记录编号无效');
  const basis=factors.find(f=>f.id===record.basis);
  if(!basis || basis.identity) throw Error('同形态采购品不能重复扣除损耗');
  const val=positive(record.value);
  if(basis.unit===products[basis.sku].unit && val.n>val.d) throw Error('本表生鲜净料重量不能超过采购重量');
  if(typeof record.source!=='string'||!record.source.trim()||record.source.length>100) throw Error('本地记录需注明来源，最多 100 字');
  return {...basis,id:record.id,value:record.value,source:record.source.trim(),url:undefined,local:true};
}
export function available(plan){return [...factors,...plan.local.map(resolveLocal)];}
export function validate(plan){
  requireOnly(plan,['version','name','dishes','choices','increments','local'],'方案格式不正确');
  if(plan.version!==1 || typeof plan.name!=='string'||!plan.name.trim()||plan.name.length>60) throw Error('方案版本或名称无效');
  if(!Array.isArray(plan.local)||plan.local.length>100) throw Error('本地出成记录最多 100 条');
  const all=available(plan), ids=new Set(), values=new Set();
  for(const f of all){
    if(ids.has(f.id)) throw Error('出成记录编号重复');
    ids.add(f.id);
    const key=JSON.stringify([f.sku,f.form,Q.from(f.value).exact(),f.source]);
    if(values.has(key)) throw Error('同一因子和来源已经登记');
    values.add(key);
  }
  requireOnly(plan.dishes,recipes.map(r=>r.id),'菜谱编号无效');
  requireOnly(plan.choices,recipes.flatMap(r=>r.lines.map((_,i)=>r.id+'.'+i)),'配方行编号无效');
  requireOnly(plan.increments,Object.keys(products),'商品编号无效');
  for(const [sku,step] of Object.entries(plan.increments)){
    if(!products[sku].steps.includes(step)) throw Error('该商品没有此购买增量');
  }
  for(const r of recipes){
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
  validate(plan);
  const all=available(plan), lines=[], groups=new Map();
  for(const recipe of recipes){
    const d=plan.dishes[recipe.id]; if(!d.on) continue;
    recipe.lines.forEach((ingredient,i)=>{
      const key=recipe.id+'.'+i, candidates=all.filter(f=>f.form===ingredient.form);
      const factor=candidates.find(f=>f.id===plan.choices[key])??candidates[0];
      const ep=Q.from(ingredient.q).mul(Q.from(d.servings)).div(Q.from(recipe.base));
      const need=convert(ep,ingredient.unit,factor.unit).div(positive(factor.value));
      const row={key,recipe,ingredient,factor,ep,need,servings:d.servings};
      lines.push(row);
      const sku=factor.sku;
      if(!groups.has(sku)) groups.set(sku,{sku,product:products[sku],need:Q.from(0),lines:[]});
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
    ...groups.map(g=>[g.sku,g.product.name,g.product.form,labels[g.product.unit],g.need.exact(),g.step.show(),g.packs.exact(),g.order.show(),g.left.exact()]),
    [],['菜品','基准份数','安排份数','净料形态','基准用量','净料量（精确）','净料单位','采购料号','每采购单位产出','出成单位','采购当量（精确）','采购单位','记录来源','出处链接'],
    ...lines.map(l=>[l.recipe.name,l.recipe.base,l.servings,forms[l.ingredient.form],l.ingredient.q,l.ep.exact(),labels[l.ingredient.unit],l.factor.sku,l.factor.value,labels[l.factor.unit],l.need.exact(),labels[products[l.factor.sku].unit],l.factor.source,l.factor.url])
  ];
  return '\ufeff'+rows.map(row=>row.map(csvCell).join(',')).join('\r\n')+'\r\n';
}
