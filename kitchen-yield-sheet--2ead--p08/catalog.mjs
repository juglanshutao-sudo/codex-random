export const urls = {
  a: 'https://foodbuyingguide.fns.usda.gov/Appendix/ResourceAppendixA',
  b: 'https://foodbuyingguide.fns.usda.gov/Appendix/ResourceAppendixB',
  ca: 'https://cdss.ca.gov/cacfp/resources/fbg-yield-tables-and-in-house-yield'
};
export const products = {
  'WM-01': {name:'鲜西瓜', form:'整瓜带皮', unit:'lb', steps:['0.5','1','5']},
  'WM-02': {name:'鲜西瓜', form:'去皮半英寸丁', unit:'lb', steps:['1','2','5']},
  'AP-01': {name:'鲜苹果', form:'整果 · 125–138 规格', unit:'lb', steps:['0.5','1','5']},
  'EG-01': {name:'鲜茄子', form:'整条带皮', unit:'lb', steps:['0.5','1','5']},
  'CT-01': {name:'迷你胡萝卜', form:'生鲜', unit:'lb', steps:['1','2','5']},
  'BN-10': {name:'泥状豆罐头', form:'10 号罐 · 115 oz', unit:'can', steps:['1','6']}
};
export const forms = {
  melon:'西瓜 · 去皮半英寸丁', apple:'苹果 · 去皮去芯',
  egg:'茄子 · 去皮切丁', carrot:'迷你胡萝卜 · 生食杯量', bean:'豆泥 · 加热后杯量'
};
// Each mapping describes the yield FROM one purchase unit TO the specified edible form and unit.
export const factors = [
  {id:'melon-whole', sku:'WM-01', form:'melon', unit:'lb', value:'0.61', source:'USDA 附录 B · 西瓜', url:urls.b},
  {id:'melon-diced', sku:'WM-02', form:'melon', unit:'lb', value:'1', source:'供货规格 · 同形态直用', identity:true},
  {id:'apple-whole', sku:'AP-01', form:'apple', unit:'lb', value:'0.78', source:'USDA 附录 B · 苹果', url:urls.b},
  {id:'egg-whole', sku:'EG-01', form:'egg', unit:'lb', value:'0.81', source:'USDA 附录 A · 茄子', url:urls.a},
  {id:'carrot-cup', sku:'CT-01', form:'carrot', unit:'cup', value:'3.225', source:'加州 DSS · 12.90 份 × ¼ 杯', url:urls.ca},
  {id:'bean-can', sku:'BN-10', form:'bean', unit:'cup', value:'12.4', source:'加州 DSS · 49.60 份 × ¼ 杯', url:urls.ca}
];
export const recipes = [
  {id:'fruit', name:'鲜切双果', base:20, lines:[{form:'melon', q:'2',unit:'lb'},{form:'apple',q:'4.5',unit:'lb'}]},
  {id:'melon', name:'西瓜小杯', base:10, lines:[{form:'melon',q:'20',unit:'oz'}]},
  {id:'egg', name:'烤茄丁', base:40, lines:[{form:'egg',q:'10',unit:'lb'}]},
  {id:'carrot', name:'鲜蔬小杯', base:12, lines:[{form:'carrot',q:'3',unit:'cup'}]},
  {id:'bean', name:'温豆泥', base:32, lines:[{form:'bean',q:'8',unit:'cup'}]}
];
export const labels = {lb:'lb',oz:'oz',g:'g',kg:'kg',cup:'杯',can:'罐',each:'个'};
export function initialPlan(){
  return {
    version:3, name:'午餐备料', custom:[], supplies:[],
    dishes:Object.fromEntries(recipes.map((r,i)=>[r.id,{on:i<3, servings:r.base}])),
    choices:{}, increments:{}, local:[]
  };
}

export function menuRecipes(plan){ return [...recipes,...(plan.custom??[])]; }
