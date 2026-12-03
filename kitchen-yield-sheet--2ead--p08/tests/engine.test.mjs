import {test} from 'node:test';
import assert from 'node:assert/strict';
import {initialPlan} from '../catalog.mjs';
import {calculate, convert, Q, validate, exportCsv} from '../engine.mjs';
const testLocal={id:'local-1',basis:'melon-whole',value:'0.7',source:'校内称量表，示例'};
test('复核 USDA 西瓜及茄子示例',()=>{
  const plan=initialPlan();plan.dishes.melon.on=false;
  const {groups}=calculate(plan);
  assert.deepEqual(groups.map(g=>[g.sku,g.need.exact(),g.order.show()]),[['WM-01','200/61','3.5'],['AP-01','75/13','6'],['EG-01','1000/81','12.5']]);
});
test('以精确净料量按料号合并后单次进位',()=>{
  const {groups}=calculate(initialPlan()), melon=groups[0];
  assert.equal(melon.need.exact(),'325/61');assert.equal(melon.order.exact(),'11/2');assert.equal(melon.left.exact(),'21/122');
  assert.equal(melon.lines.reduce((q,l)=>q.plus(l.need.up(melon.step)),Q.from(0)).show(),'6');
});
test('重新分餐及修改增量',()=>{
  const p=initialPlan();p.dishes.fruit.servings=10;p.increments['WM-01']='5';
  const {lines,groups}=calculate(p);assert.equal(lines[0].ep.exact(),'1');assert.equal(groups[0].packs.exact(),'1');assert.equal(groups[0].order.show(),'5');
});
test('同名不同料号分开。同形态已净料按一比一',()=>{
  const p=initialPlan();p.choices['melon.0']='melon-diced';
  const {groups}=calculate(p);assert.equal(groups.length,4);const g=groups.find(x=>x.sku==='WM-02');
  assert.equal(g.need.exact(),'5/4');assert.equal(g.order.show(),'2');assert.equal(g.lines[0].factor.identity,true);
});
test('单位有维度，杯量只能使用所选食材记录',()=>{
  assert.equal(convert(Q.from(16),'oz','lb').exact(),'1');
  assert.equal(convert(Q.from(1),'lb','g').exact(),'45359237/100000');
  assert.throws(()=>convert(Q.from(1),'cup','lb'),/专属/);
  const p=initialPlan();p.dishes.carrot.on=p.dishes.bean.on=true;
  const {groups}=calculate(p);
  assert.equal(groups.find(g=>g.sku==='CT-01').need.exact(),'40/43');
  assert.equal(groups.find(g=>g.sku==='BN-10').need.exact(),'20/31');
  assert.equal(groups.find(g=>g.sku==='BN-10').order.show(),'1');
  p.choices['bean.0']='carrot-cup';assert.throws(()=>calculate(p),/形态不匹配/);
});
test('本地记录仅在选择后生效，重复来源与因子被拦截',()=>{
  const p=initialPlan();p.local.push(testLocal);
  assert.equal(calculate(p).lines[0].need.exact(),'200/61');
  p.choices['fruit.0']='local-1';assert.equal(calculate(p).lines[0].need.exact(),'20/7');
  p.local.push({...testLocal,id:'local-2',value:'0.70'});assert.throws(()=>validate(p),/已经登记/);
});
test('无效记录、单位、包装及份数会阻止计算',()=>{
  for(const patch of [{value:'0'},{value:'-1'},{value:'1.2'},{basis:'melon-diced'},{source:' '}]) {
    const p=initialPlan();p.local.push({...testLocal,...patch});assert.throws(()=>validate(p));
  }
  for(const n of [0,-1,1.5,100001,'10']){const p=initialPlan();p.dishes.fruit.servings=n;assert.throws(()=>calculate(p));}
  const p=initialPlan();p.increments['WM-01']='0';assert.throws(()=>calculate(p));
  assert.throws(()=>convert(Q.from(1),'ton','lb'));
});
test('恰好整包不会多订，每次进位满足上下界',()=>{
  for(let ep=1;ep<=120;ep++)for(const s of ['0.5','1','5']){
    const p=initialPlan();p.dishes.fruit.servings=ep;p.increments['WM-01']=s;
    for(const g of calculate(p).groups){
      assert.ok(g.left.n>=0n);assert.ok(g.left.n*g.step.d<g.step.n*g.left.d);
      assert.equal(g.order.minus(g.need).exact(),g.left.exact());assert.equal(g.packs.d,1n);
    }
  }
  assert.equal(Q.from('2').up(Q.from('0.5')).exact(),'2');
});
test('空菜单、完整字段、引号及公式字符导出',()=>{
  const p=initialPlan();p.local.push({...testLocal,source:'=食堂,"A"'});p.choices['fruit.0']='local-1';
  const csv=exportCsv(p);assert.ok(csv.includes('20/7'));assert.ok(csv.includes('"\'=食堂,""A"""'));
  assert.ok(csv.includes('西瓜 · 去皮半英寸丁'));assert.ok(csv.includes('https://foodbuyingguide'));
  for(const d of Object.values(p.dishes))d.on=false;
  assert.equal(calculate(p).lines.length,0);assert.throws(()=>exportCsv(p),/选择菜品/);
});

test('厨房自有食谱可跨菜归并、编辑、恢复，旧备份仍可载入',async()=>{
  const {storeRecipe}=await import('../engine.mjs');
  const old=initialPlan();old.version=1;delete old.custom;delete old.supplies;
  let p=validate(old);
  const dish={id:'recipe-local',name:'厨房双拼',base:12,lines:[{form:'melon',unit:'oz',q:'12'},{form:'bean',unit:'cup',q:'3'}]};
  p=storeRecipe(p,dish,['melon-whole','bean-can']);
  assert.equal(calculate(p).groups.find(g=>g.sku==='WM-01').need.exact(),'400/61');
  assert.equal(calculate(validate(JSON.parse(JSON.stringify(p)))).lines.at(-1).need.exact(),'15/62');
  assert.throws(()=>storeRecipe(p,{...dish,id:'recipe-copy',name:' 厨房双拼 '},[]),/同名/);
  assert.throws(()=>storeRecipe(p,{...dish,lines:[{form:'melon',unit:'cup',q:'1'}]},[]),/第 1 行/);
  assert.throws(()=>storeRecipe(p,{...dish,lines:[{form:'squash',unit:'cup',q:'1'}]},[]),/缺少/);
  p=storeRecipe(p,{...dish,lines:[dish.lines[1]]},['bean-can']);
  assert.equal(p.choices['recipe-local.0'],'bean-can');assert.ok(!Object.hasOwn(p.choices,'recipe-local.1'));
});

test('西兰花两条供餐线复核官方 7 lb 采购及实际 CSV',async()=>{
  const {readFileSync}=await import('node:fs');
  const p=JSON.parse(readFileSync(new URL('../examples/school-lunch.json',import.meta.url)));
  const {groups:[g]}=calculate(p);
  assert.equal(g.lines.length,2);assert.equal(g.need.exact(),'125/18');assert.equal(g.order.show(),'7');assert.equal(g.left.exact(),'1/18');
  assert.equal(g.lines.reduce((s,l)=>s.plus(l.need.up(g.step)),Q.from(0)).show(),'7.5');
  assert.equal(exportCsv(p),readFileSync(new URL('../examples/school-order.csv',import.meta.url),'utf8'));
  for(const bad of [
    {sku:'WM-01'}, {url:'not an address'}, {steps:['0.5','0.5000']},
    {apUnit:'can'}, {epForm:'西瓜 · 去皮半英寸丁'}, {linkForm:'missing'},
    {identity:true}
  ]){
    const copy=structuredClone(p);Object.assign(copy.supplies[0],bad);assert.throws(()=>validate(copy));
  }
  const p2=structuredClone(p);
  p2.supplies.push({...p2.supplies[0],sku:'BR-02',apForm:'已修整分装',linkForm:'form-BR-01',identity:true,value:'1',steps:['1'],source:'供货标签'});
  p2.choices['recipe-side.0']='spec-BR-02';
  assert.equal(calculate(p2).groups[1].need.exact(),'13/8');
});
test('厨房用公制、整件和微量包装，订购增量保留六位小数',async()=>{
  const {readFileSync}=await import('node:fs');
  const p=JSON.parse(readFileSync(new URL('../examples/school-lunch.json',import.meta.url)));
  Object.assign(p.supplies[0],{apUnit:'kg',epUnit:'g',value:'810',steps:['0.000001']});
  const {groups:[g]}=calculate(p);assert.equal(g.step.exact(),'1/1000000');assert.ok(exportCsv(p).includes('"0.000001"'));
  Object.assign(p.supplies[0],{apUnit:'each',steps:['6']});
  assert.equal(calculate(p).groups[0].order.div(Q.from('6')).d,1n);
});
