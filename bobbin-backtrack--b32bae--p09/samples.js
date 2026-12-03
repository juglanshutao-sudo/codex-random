(function (root) {
  const tail=(values,step,mode='id')=>[...values].map((value,i)=>({step,mode,slot:i+1,value}));
  const checks=[
    {step:1,mode:'id',slot:2},{step:1,mode:'color',slot:2},
    {step:3,mode:'topColor',slot:1},{step:4,mode:'direction',slot:2}
  ];
  const base={schema:'bobbin-backtrack/1',title:'双针折返',colors:['松绿','赭红','金棕','靛蓝'],
    pins:[{name:'第一针',start:1,ops:'CTC'},{name:'第二针',start:1,ops:'TC'}],
    checks,confirmed:0,observations:tail('DCBA',5)};
  const mono={...base,title:'亚麻色的线尾',colors:Array(4).fill('亚麻'),
    checks:[],observations:tail(Array(4).fill('亚麻'),5,'color')};
  const cloth={...base,title:'布针入门',pins:[{name:'布针',start:1,ops:'CTC'}],
    checks:checks.slice(0,3),observations:tail('ABCD',3)};
  const six={...base,title:'三对线的交接',colors:[...base.colors,'紫灰','墨灰'],
    pins:[{name:'左针',start:1,ops:'CT'},{name:'右针',start:3,ops:'CTC'}],
    confirmed:2,checks:[{step:3,mode:'topColor',slot:1},{step:4,mode:'direction',slot:2}],
    observations:[{step:5,mode:'id',slot:4,value:'F'}]};
  const lastCross={step:5,mode:'direction',slot:1};
  const conflicting={...base,title:'两人记下的交叉',checks:[...checks,lastCross],
    observations:[...base.observations,{...checks[0],value:'B'},{...lastCross,value:'无交叉'}]};
  const samples={double:base,mono,cloth,six,conflicting};
  if(typeof module!=='undefined' && module.exports) module.exports=samples; else root.Samples=samples;
})(globalThis);
