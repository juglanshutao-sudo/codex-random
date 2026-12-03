(() => {
  'use strict';
  const $=id=>document.getElementById(id);
  const {defaults,limits,parameterNames,millimeterStep,paths,plate,triptych,validate}=Print;
  let recipe={...defaults}, stage='proof',compare=false,queued=false;
  let cachedKey='',lines,view='detail';
  // The 80-unit region corresponds to 25 mm at the physical plate scale.
  const details={
    luna:{x:207,y:158,label:'左前翅眼纹'},
    tiger:{x:155,y:150,label:'左前翅交叉纹带'},
    sphinx:{x:223,y:157,label:'左前翅短眼纹'}
  };
  function compareFields(field,art) {
    const detail=details[art.id], isDetail=view==='detail';
    const crop=[detail.x-40,detail.y-28,80,56];
    const zero={...recipe,dx:0,dy:0};
    field.innerHTML=[['零偏移基准',zero,'left'],['当前套印',recipe,'right']].map(([label,r,prefix])=>
      '<figure><figcaption>'+label+'</figcaption>'+plate(r,'proof',{lines,prefix})+
      (isDetail?'<div class="local-scale"><span></span> 5 mm</div>':'')+'</figure>').join('');
    field.querySelectorAll('svg').forEach(svg=>{
      if(isDetail){
        svg.setAttribute('viewBox',crop.join(' '));
        svg.setAttribute('width','80');svg.setAttribute('height','56');
        svg.setAttribute('aria-label',art.name+' · '+detail.label+'放大');
      } else {
        const box=document.createElementNS('http://www.w3.org/2000/svg','rect');
        for(const [i,attr] of ['x','y','width','height'].entries())box.setAttribute(attr,crop[i]);
        box.setAttribute('fill','none');box.setAttribute('stroke','#fff');box.setAttribute('stroke-dasharray','4 3');
        svg.appendChild(box);
      }
    });
    const signed=v=>(v>0?'+':'')+v;
    $('lens-note').textContent=detail.label+(isDetail?' · 窗宽 25 mm':' · 白框标出取样处')+
      '　B 横 '+signed(recipe.dx)+' / 纵 '+signed(recipe.dy)+' mm';
    document.querySelectorAll('[data-view]').forEach(el=>el.setAttribute('aria-pressed',el.dataset.view===view));
  }
  const knobs=Object.entries(parameterNames);
  const icons=[
    'M20 16 Q14 6 2 5 Q5 12 12 16 Q8 22 13 23 Q18 24 12 29 Q20 26 20 18 Q21 24 28 29 Q23 23 27 23 Q32 20 28 16 Q37 12 38 5 Q27 6 20 16Z',
    'M20 14 Q14 4 7 3 Q4 10 8 19 Q10 23 14 21 Q12 28 17 29 Q20 28 20 20 Q20 28 23 29 Q28 28 26 21 Q31 23 32 19 Q36 10 33 3 Q26 3 20 14Z',
    'M20 13 Q9 8 1 11 Q6 12 13 17 L17 18 Q16 24 19 25 L20 29 L21 25 Q24 24 23 18 L27 17 Q34 12 39 11 Q31 8 20 13Z'
  ];
  $('catalog').innerHTML=Moths.catalog.map((a,i)=>'<button data-moth="'+a.id+'"><svg aria-hidden="true" viewBox="0 0 40 32"><rect width="40" height="32" fill="'+a.ground+'"/><path fill="'+a.colors[0]+'" d="'+icons[i]+'"/></svg><span>'+a.name+'</span><small>'+a.latin+'</small></button>').join('');
  $('controls').innerHTML=knobs.map(([k,label])=>'<div class="param"><div><label for="'+k+'">'+label+'</label><output id="v-'+k+'" for="'+k+'"></output></div><input id="'+k+'" type="range" min="'+limits[k][0]+'" max="'+limits[k][1]+'" step="'+millimeterStep+'"></div>').join('');
  function draw(){
    queued=false;
    const art=Moths.catalog.find(a=>a.id===recipe.moth);
    const key=recipe.moth+':'+recipe.spacing;
    if(key!==cachedKey){lines=paths(recipe);cachedKey=key;}
    const field=$('field');
    field.classList.toggle('dual',compare);
    field.classList.toggle('detail',compare&&view==='detail');
    $('inspection').hidden=!compare;
    if(compare) compareFields(field,art);
    else field.innerHTML=plate(recipe,stage,{lines});
    $('art-caption').textContent=art.no+' · '+art.name+'　'+art.caption;
    const total=lines.reduce((sum,l)=>sum+l.holes.length,0);
    $('stats').textContent='A '+art.inks[0]+' / B '+art.inks[1]+' · '+total.toLocaleString('en-US')+' 孔';
    document.querySelectorAll('[data-stage]').forEach(el=>el.setAttribute('aria-pressed',!compare&&el.dataset.stage===stage));
    document.querySelectorAll('[data-moth]').forEach(el=>el.setAttribute('aria-pressed',el.dataset.moth===recipe.moth));
    $('compare').setAttribute('aria-pressed',compare);
    for(const [k] of knobs){
      $(k).value=recipe[k];
      $('v-'+k).textContent=String(recipe[k])+' mm';
    }
    $('seed').value=recipe.seed;
  }
  function schedule(){if(!queued){queued=true;requestAnimationFrame(draw);}}
  for(const [k] of knobs) $(k).addEventListener('input',e=>{
    recipe[k]=Number(e.target.value);
    if(!compare&&k!=='spacing')stage='proof';
    if(!compare&&k==='spacing'&&stage==='drawing')stage='pins';
    schedule();
  });
  $('seed').addEventListener('change',e=>{
    const val=e.target.valueAsNumber;
    if(Number.isInteger(val)&&val>=0&&val<=999999){recipe.seed=val;stage='proof';$('status').textContent='';}
    else $('status').textContent='种子需要 0 至 999999 的整数，之前的种子已保留。';
    draw();
  });
  document.querySelectorAll('[data-moth]').forEach(el=>el.onclick=()=>{recipe.moth=el.dataset.moth;draw();});
  document.querySelectorAll('[data-stage]').forEach(el=>el.onclick=()=>{stage=el.dataset.stage;compare=false;draw();});
  document.querySelectorAll('[data-view]').forEach(el=>el.onclick=()=>{view=el.dataset.view;draw();});
  $('compare').onclick=()=>{compare=!compare;stage='proof';draw();};
  $('reset').onclick=()=>{recipe={...defaults,moth:recipe.moth};draw();$('status').textContent='已恢复本版原配方。';};
  document.querySelectorAll('[data-export]').forEach(el=>el.onclick=()=>{
    const mode=el.dataset.export, json=mode==='recipe';
    const payload=json?JSON.stringify(recipe,null,2):mode==='triptych'?triptych(recipe):plate(recipe,mode,{lines});
    const blob=new Blob([payload],{type:json?'application/json':'image/svg+xml'});
    const url=URL.createObjectURL(blob),a=document.createElement('a');
    a.href=url;a.download=recipe.moth+'-'+mode+(json?'.json':'.svg');a.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);$('status').textContent='已生成 '+a.download;
  });
  $('import').onchange=async e=>{
    const file=e.target.files[0]; if(!file)return;
    try{if(file.size>32768)throw Error('配方超过 32 KiB');recipe=validate(JSON.parse(await file.text()));stage='proof';compare=false;draw();$('status').textContent='配方已读入。';}
    catch(err){$('status').textContent='配方读取失败。'+err.message;}
    e.target.value='';
  };
  draw();
})();
