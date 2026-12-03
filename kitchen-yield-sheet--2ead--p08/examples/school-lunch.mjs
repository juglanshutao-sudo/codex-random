// Generate the self-contained training fixtures from the documented kitchen plan.
import {writeFileSync} from 'node:fs';
import {initialPlan,urls} from '../catalog.mjs';
import {storeRecipe,exportCsv} from '../engine.mjs';
const plan=initialPlan();
plan.name='双线午餐 · 西兰花';
for(const d of Object.values(plan.dishes))d.on=false;
plan.supplies.push({
  sku:'BR-01',name:'鲜西兰花',apForm:'未修整整颗',epForm:'西兰花 · 清理待烹',linkForm:'',
  apUnit:'lb',epUnit:'lb',steps:['0.5','1'],value:'0.81',source:'USDA 附录 B · 西兰花',url:urls.b,identity:false,origin:'published'
});
let menu=plan;
for(const [id,name,base,q] of [['recipe-main','午餐热菜',20,'64'],['recipe-side','小份配菜',10,'13']]){
  menu=storeRecipe(menu,{id,name,base,lines:[{form:'form-BR-01',unit:'oz',q}]},['spec-BR-01']);
}
menu.dishes['recipe-side'].servings=20;
writeFileSync(new URL('./school-lunch.json',import.meta.url),JSON.stringify(menu,null,2)+'\n');
writeFileSync(new URL('./school-order.csv',import.meta.url),exportCsv(menu));
