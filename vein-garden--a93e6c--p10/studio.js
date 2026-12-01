(() => {
  'use strict';
  const G=VeinGarden, el=id=>document.getElementById(id);
  const opening={...G.initial,frame:75,view:'difference',events:[{at:37,tool:'add',x:680,y:292}]};
  let recipe=G.validate(opening), state=G.at(recipe), timer=null, tool='add';
  let baseline=null, lensEvent=null;
  let position={x:450,y:275}, cursorOn=false, bedKey='';
  const status=message=>{el('status').textContent=message;};
  function setRecipeValues(){
    for(const id of ['form','seed','density','reach']) el(id).value=recipe[id];
    el('sources').checked=recipe.field;
    el('dval').textContent=recipe.density;el('rval').textContent=recipe.reach+' u';
  }
  function draw(){
    const form=G.forms[recipe.form], key=recipe.form+'/'+recipe.seed;
    if(bedKey!==key){
      el('bed').innerHTML=Plate.bed(recipe); bedKey=key;
      el('fig').textContent=form.plate;el('latin').textContent=form.name;el('specimen').textContent=form.zh;
    }
    el('living').innerHTML=Plate.living(state,el('sources').checked);
    const comparing=recipe.view==='difference';
    el('plain').setAttribute('aria-pressed',!comparing);
    el('diff').setAttribute('aria-pressed',comparing);
    el('legend').hidden=!comparing;
    lensEvent=null;
    if(comparing){
      if(!baseline || baseline.frame>state.frame) baseline=G.start({...recipe,events:[]});
      while(baseline.frame<state.frame) G.step(baseline);
      const delta=G.compare(state,baseline);
      for(const event of recipe.events){
        if(event.at<=state.frame && (!lensEvent || event.at>=lensEvent.at)) lensEvent=event;
      }
      el('comparison').innerHTML=Plate.comparison(delta,lensEvent);
      el('addedCount').textContent=delta.added.length;
      el('absentCount').textContent=delta.absent.length;
    }else el('comparison').replaceChildren();
    el('nodes').textContent=state.nodes.length.toLocaleString('en-US');
    el('events').textContent=recipe.events.length;
    el('frame').max=G.endFrame(recipe);el('frame').value=state.frame;
    el('clock').textContent=String(state.frame).padStart(3,'0')+' / '+String(G.endFrame(recipe)).padStart(3,'0');
    el('undo').disabled=!recipe.events.length;
    el('play').textContent=timer!==null?'Ⅱ 暂停生长':state.frame>=G.endFrame(recipe)?'▶ 从头生长':'▶ 继续生长';
    drawCursor();
  }
  function drawCursor(){
    el('cursor').setAttribute('transform','translate('+position.x+' '+position.y+')');
    el('cursor').setAttribute('visibility',cursorOn?'visible':'hidden');
    el('cursor').querySelector('circle').setAttribute('r',tool==='erase'?44:34);
  }
  function stop(){
    if(timer!==null){clearInterval(timer);timer=null;}
  }
  function seek(frame) {
    if(frame<state.frame) state=G.start(recipe);
    while(state.frame<frame) G.step(state);
    recipe.frame=state.frame;draw();
  }
  function play(fromStart=false) {
    if (timer!==null && !fromStart){stop();draw();return;}
    stop();
    if(fromStart || state.frame>=G.endFrame(recipe)) seek(0);
    timer=setInterval(()=>{
      if(state.frame<G.endFrame(recipe)) seek(state.frame+1);
      if(state.frame>=G.endFrame(recipe)){stop();draw();status('生长已抵达末帧，可继续投放或保存。');}
    },100);
    draw();
  }
  function rebuild(){stop();baseline=null;recipe.frame=Math.min(recipe.frame,G.endFrame(recipe));state=G.at(recipe);setRecipeValues();draw();}
  function setTool(which){
    tool=which;el('add').setAttribute('aria-pressed',which==='add');
    el('erase').setAttribute('aria-pressed',which==='erase');
    el('brushInfo').textContent=which==='add'?'轻点图版投放一簇养分，再播放生长。':'轻点清理附近剩余养分；已形成的叶脉会保留。';
    draw();
  }
  function apply(){
    if(recipe.events.length>=48){status('已记录 48 笔；撤销一笔后可以继续。');return;}
    if(recipe.frame>=240){status('已抵达最长帧；请回到较早位置再施作。');return;}
    stop();
    const event={at:state.frame,tool,x:position.x,y:position.y};
    recipe.events.push(event);
    const original=state.sources.length;
    G.intervene(state,event,recipe.events.length-1);
    const count=Math.abs(state.sources.length-original);
    status('第 '+state.frame+' 帧 · '+(tool==='add'?'投放':'吸去')+' '+count+' 个养分点');
    el('brushInfo').textContent=tool==='add'?'已投放 '+count+' 个养分点。继续生长可查看新分枝。':'本次吸去 '+count+' 个养分点。可打开剩余养分查看分布。';
    draw();
  }
  el('plate').addEventListener('click',e=>{
    const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(el('plate').getScreenCTM().inverse());
    if(p.x<0 || p.x>800 || p.y<0 || p.y>560) return;
    if(lensEvent){
      const cx=lensEvent.x<240 && lensEvent.y<260?675:122;
      if(Math.hypot(p.x-cx,p.y-157)<=68){
        p.x=lensEvent.x+(p.x-cx)/2.4;
        p.y=lensEvent.y+(p.y-157)/2.4;
      }
    }
    position={x:G.clamp(Math.round(p.x),0,800),y:G.clamp(Math.round(p.y),0,560)};
    cursorOn=true;apply();
  });
  el('plate').addEventListener('focus',()=>{cursorOn=true;drawCursor();});
  el('plate').addEventListener('blur',()=>{cursorOn=false;drawCursor();});
  el('plate').addEventListener('keydown',e=>{
    const arrows={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
    if(arrows[e.key]){
      e.preventDefault();const [dx,dy]=arrows[e.key], size=e.shiftKey?40:10;
      position={x:G.clamp(position.x+dx*size,0,800),y:G.clamp(position.y+dy*size,0,560)};
      cursorOn=true;drawCursor();
    }else if(e.key==='Enter'){e.preventDefault();apply();}
    else if(e.code==='Space'){e.preventDefault();play();}
  });
  for(const [button,view] of [['plain','specimen'],['diff','difference']]){
    el(button).onclick=()=>{recipe.view=view;draw();};
  }
  el('add').onclick=()=>setTool('add');el('erase').onclick=()=>setTool('erase');
  el('play').onclick=()=>play();el('replay').onclick=()=>play(true);
  el('undo').onclick=()=>{recipe.events.pop();rebuild();status('已撤销最后一笔干预。');};
  el('frame').oninput=()=>{stop();seek(+el('frame').value);};
  el('sources').onchange=()=>{recipe.field=el('sources').checked;draw();};
  for(const id of ['form','seed','density','reach']){
    el(id).onchange=()=>{
      const input=el(id);
      if(id==='seed' && (input.value==='' || !input.validity.valid)){
        input.value=recipe.seed;status('种子须为 0 至 999999 的整数。');return;
      }
      recipe[id]=id==='form'?input.value:+input.value;rebuild();status('已按新参数重算至第 '+state.frame+' 帧。');
    };
  }
  el('shuffle').onclick=()=>{const data=new Uint32Array(1);crypto.getRandomValues(data);
    recipe.seed=data[0]%1000000;rebuild();status('新种子 '+recipe.seed+' 已生长至当前帧。');};
  el('open').onclick=()=>el('file').click();
  el('file').onchange=async()=>{
    const file=el('file').files[0];if(!file) return;
    try{
      if(file.size>65536) throw Error('档案超出 64 KiB');
      const loaded=G.validate(JSON.parse(await file.text()));
      const restored=G.at(loaded);
      stop();recipe=loaded;state=restored;baseline=null;
      setRecipeValues();draw();status('已打开档案，恢复到第 '+recipe.frame+' 帧。');
    }catch(err){status('无法打开档案。'+(err instanceof SyntaxError?'JSON 文本无效。':err.message));}
    el('file').value='';
  };
  function download(type,body,ext){
    const url=URL.createObjectURL(new Blob([body],{type}));
    const link=document.createElement('a');link.href=url;link.download='vein-'+recipe.form+'-'+recipe.seed+'-f'+recipe.frame+'.'+ext;
    document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),3000);
  }
  el('save').onclick=()=>{stop();draw();download('application/json',JSON.stringify(recipe,null,2)+'\n','json');status('已下载生长档案，可从「打开档案」恢复。');};
  el('export').onclick=()=>{stop();draw();
    const svg=el('plate').cloneNode(true);svg.querySelector('#cursor').remove();
    for(const a of ['id','tabindex','role','aria-label']) svg.removeAttribute(a);
    svg.setAttribute('width','1600');svg.setAttribute('height','1120');
    const meta=document.createElementNS('http://www.w3.org/2000/svg','metadata');meta.textContent=JSON.stringify(recipe);svg.prepend(meta);
    download('image/svg+xml',new XMLSerializer().serializeToString(svg),'svg');status('已下载独立 SVG 图版。');
  };
  el('guide').onclick=()=>{stop();draw();el('help').showModal();};
  document.addEventListener('visibilitychange',()=>{if(document.hidden){stop();draw();}});
  setRecipeValues();draw();
  status('示范标本 · 第 37 帧投放一笔。拖动进度可以查看分岔的起点。');
})();
