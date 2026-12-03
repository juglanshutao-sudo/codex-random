(function(root){
  'use strict';
  const {catalog,drawing}=root.Moths||require('./art.js');
  const {geometry,random}=root.Pounce||require('./engine.js');
  const defaults={format:'night-pounce/1',moth:'luna',spacing:1.25,spread:.42,dx:0,dy:0,seed:713};
  const limits={spacing:[.75,2.5],spread:[.1,1.35],dx:[-4,4],dy:[-4,4],seed:[0,999999]};
  const parameterNames={spacing:'目标孔距',spread:'粉末扩散',dx:'B 版横移',dy:'B 版纵移'};
  const millimeterStep=.001;
  function validate(v){
    if(!v || v.format!==defaults.format || !catalog.some(x=>x.id===v.moth))throw Error('配方格式或图版名称无效');
    const recipe={format:v.format,moth:v.moth};
    for(const [key,[lo,hi]] of Object.entries(limits)){
      if(typeof v[key]!=='number'||!Number.isFinite(v[key])||v[key]<lo||v[key]>hi||(key==='seed'&&!Number.isInteger(v[key]))) throw Error('参数超出范围：'+key);
      if(key!=='seed' && Number(v[key].toFixed(3))!==v[key])
        throw Error(parameterNames[key]+'支持至 0.001 毫米，请调整配方数值。');
      recipe[key]=v[key];
    }
    return recipe;
  }
  const n=x=>Number(x.toFixed(2));
  function registration(color){
    return [[23,24],[617,24],[23,387],[617,387]].map(([x,y])=>'<path d="M'+(x-5)+' '+y+'h10 M'+x+' '+(y-5)+'v10"/>').join('').replace(/^/,'<g fill="none" stroke="'+color+'" stroke-width=".7">')+'</g>';
  }
  function paths(recipe){
    const r=validate(recipe), lines=drawing(r.moth);
    return lines.map(line=>({...line,...geometry(line,r.spacing*3.2)}));
  }
  function pathString(line){
    return 'M'+line.start.join(' ')+line.segs.map(s=>(s.length===2?'L':'C')+s.join(' ')).join('')+(line.closed?'Z':'');
  }
  function grainDefinitions(prefix,spread,seed){
    const rng=random(seed), defs=[];
    for(let i=0;i<32;i++){
      let marks='<circle r=".69" opacity=".84"/>';
      for(let j=0;j<15;j++){
        const angle=rng()*2*Math.PI;
        const rad=Math.min(3.1,Math.sqrt(-2*Math.log(Math.max(.00001,rng()))))*spread*3.2;
        const radius=.23+rng()*.52;
        marks+='<circle cx="'+n(Math.cos(angle)*rad)+'" cy="'+n(Math.sin(angle)*rad)+'" r="'+n(radius)+'" opacity="'+n(.25+.69*rng())+'"/>';
      }
      defs.push('<g id="'+prefix+'g'+i+'">'+marks+'</g>');
    }
    return '<defs>'+defs.join('')+'</defs>';
  }
  function plate(recipe,stage='proof',opt={}){
    const r=validate(recipe),art=catalog.find(a=>a.id===r.moth);
    const lines=opt.lines||paths(r);
    const master=stage==='pinA'||stage==='pinB';
    const pin=stage==='pins'||master, proof=stage==='proof';
    const color=proof?art.colors:pin?['#252925','#ad4c34']:['#313c38','#ad6542'];
    const paper=master?'#ffffff':proof?art.ground:pin?'#e4d6b4':'#f2e8cb';
    const label=proof?'POWDER PROOF':pin?(master?'PRICKING MASTER / '+stage.slice(-1):'PRICKED CARTOON'):'WORKING DRAWING';
    const ink=proof?'#d7d4b6':'#484d43';
    const prefix='p'+(opt.prefix||'single')+'-';
    const rng=random((r.seed^0xa536ad7e)>>>0);
    let contents=proof?grainDefinitions(prefix,r.spread,r.seed):'';
    contents+='<rect width="640" height="460" fill="'+paper+'"/>'+registration(ink);
    const groups={A:[],B:[]};
    for(const l of lines){
      if(master && l.p!==stage.slice(-1)) continue;
      const group=groups[l.p];
      if(stage==='drawing') group.push('<path d="'+pathString(l)+'"/>');
      else for(const [x,y] of l.holes){
        if(pin) group.push('<circle cx="'+n(x)+'" cy="'+n(y)+'" r="'+(master?'.43':'.94')+'"/>');
        else group.push('<use href="#'+prefix+'g'+Math.floor(rng()*32)+'" x="'+n(x)+'" y="'+n(y)+'"/>');
      }
    }
    for(const [index,key] of ['A','B'].entries()){
      const shift=proof&&key==='B'?' transform="translate('+Number((r.dx*3.2).toFixed(4))+' '+Number((r.dy*3.2).toFixed(4))+')"':'';
      const style=stage==='drawing'?'fill="none" stroke="'+color[index]+'" stroke-width="1.2" stroke-linecap="round"':'fill="'+(master?'#181b18':color[index])+'"';
      contents+='<g data-separation="'+key+'" '+style+shift+'>'+groups[key].join('')+'</g>';
    }
    contents+='<g fill="'+ink+'" font-family="Georgia,serif"><text x="32" y="422" font-size="25" font-style="italic">'+art.latin+'</text></g>';
    contents+='<g fill="'+ink+'" font-family="monospace" font-size="9" letter-spacing="1.15"><text x="33" y="439">NOCTURNES  /  PL. '+art.no+'</text><text x="606" y="424" text-anchor="end">'+label+'</text></g>';
    contents+='<path stroke="'+ink+'" fill="none" stroke-width=".8" d="M574 438h32m-32-2v4m32-4v4"/><text x="568" y="441" text-anchor="end" fill="'+ink+'" font-family="monospace" font-size="8">10 mm</text>';
    const desc=art.name+' · '+label;
    return '<svg xmlns="http://www.w3.org/2000/svg" width="200mm" height="143.75mm" viewBox="0 0 640 460" role="img" aria-label="'+desc+'"><title>'+desc+'</title>'+contents+'</svg>';
  }
  function triptych(recipe){
    const r=validate(recipe),lines=paths(r);
    return '<svg xmlns="http://www.w3.org/2000/svg" width="600mm" height="143.75mm" viewBox="0 0 1920 460"><title>夜蛾工序三联</title>'+['drawing','pins','proof'].map((s,i)=>plate(r,s,{lines,prefix:'tri'+i}).replace('<svg ','<svg x="'+i*640+'" y="0" ').replace('width="200mm" height="143.75mm"','width="640" height="460"')).join('')+'</svg>';
  }
  const api={defaults,limits,parameterNames,millimeterStep,validate,paths,plate,triptych};
  root.Print=api;
  if(typeof module!=='undefined') module.exports=api;
})(globalThis);
