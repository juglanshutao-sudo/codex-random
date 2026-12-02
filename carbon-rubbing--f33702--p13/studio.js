'use strict';
(() => {
  const R=Rubbing, $=id=>document.getElementById(id), canvas=$('paper'),ctx=canvas.getContext('2d');
  const image=ctx.createImageData(R.W,R.H), storageKey='carbon-rubbing-atlas-v1';
  const cabinet=Object.create(null), recovery=Object.create(null);
  let recipe=R.demo(), sheet, pressure=650,width=27, current=null, activeId=null, playing=false;
  let replayFrame=0,paintFrame=0,visibleStrokes=0,keyPos=[500,500], example=true;
  let storageAvailable=true;
  try {
    const saved=JSON.parse(localStorage.getItem(storageKey));
    if(saved && Array.isArray(saved.sheets)){
      for(const raw of saved.sheets){const r=R.validate(raw); cabinet[r.plate]=r;}
      if(cabinet[saved.active]){recipe=cabinet[saved.active];example=false;}
    }
  } catch { /* A blocked store or stale draft still allows a local session. */ }
  function say(s){$('status').textContent=s;}
  function remember(){
    cabinet[recipe.plate]=recipe;
    try {localStorage.setItem(storageKey,JSON.stringify({active:recipe.plate,sheets:Object.values(cabinet)}));}
    catch {storageAvailable=false;}
  }
  function paint(){
    if(paintFrame){cancelAnimationFrame(paintFrame);paintFrame=0;}
    R.pixels(sheet,image.data);ctx.putImageData(image,0,0);
  }
  function requestPaint(){if(!paintFrame)paintFrame=requestAnimationFrame(()=>{paintFrame=0;paint();});}
  function sync(){
    const plate=R.plates.find(p=>p.id===recipe.plate);
    $('paperNo').textContent='PL. '+plate.number;
    $('paperName').textContent=plate.name;
    $('paperRef').textContent='No. '+String(recipe.seed).padStart(4,'0');
    const n=playing?visibleStrokes:recipe.strokes.length;
    $('count').textContent=n+' stroke'+(n===1?'':'s');
    $('sheetMode').textContent=playing?'Replaying impression':n===0?'Untouched paper':'Working impression';
    $('tableState').textContent=example&&!playing?'Worked example':'Rubbing table';
    $('startBlank').hidden=!example||playing;
    $('undo').disabled=playing||(!n&&!recovery[recipe.plate]);
    $('replay').disabled=!recipe.strokes.length;
    $('replay').innerHTML=playing?'<span aria-hidden="true">■</span> Stop':'<span aria-hidden="true">▷</span> Replay';
    for(const b of $('plates').children){
      const selected=b.dataset.plate===recipe.plate;
      b.setAttribute('aria-pressed',String(selected));
      b.querySelector('.selected').textContent=selected?'●':'';
    }
  }
  function stopReplay(){
    if(!playing)return;
    cancelAnimationFrame(replayFrame);playing=false;sheet=R.render(recipe);paint();sync();
  }
  function loadRecipe(r,message){
    stopReplay();current=null;activeId=null;keyPos=[500,500];hideCursor();
    recipe=r;sheet=R.render(recipe);paint();sync();say(message);
  }
  function thumbnail(p,c){
    const thumb=R.createSheet(p.id,p.seed,76,59), cctx=c.getContext('2d');
    const im=cctx.createImageData(76,59);
    for(let i=0;i<thumb.ink.length;i++){
      const h=thumb.height[i],value=246-255*Math.min(.85,h*(.65+thumb.tooth[i]/270));
      im.data.set([value,value,value,255],i*4);
    }
    cctx.putImageData(im,0,0);
  }
  for(const p of R.plates){
    const b=document.createElement('button'); b.type='button';b.className='plate';b.dataset.plate=p.id;
    b.innerHTML='<canvas width="76" height="59" aria-hidden="true"></canvas><span><strong>'+p.name+'</strong><small>'+p.number+' / '+p.kind+'</small></span><span class="selected" aria-hidden="true"></span>';
    thumbnail(p,b.firstElementChild);
    b.onclick=()=>{
      if(recipe.plate===p.id)return;
      finish();example=false;cabinet[recipe.plate]=recipe;
      loadRecipe(cabinet[p.id]||R.blank(p.id,p.seed),'Plate '+p.number+' is on the table. Drag across the sheet to rub.');
      remember();
    };
    $('plates').append(b);
  }
  function cursor(point){
    const c=$('cursor');c.hidden=false;c.style.left=point[0]/10+'%';c.style.top=point[1]/10+'%';
    c.style.width=width/5+'%';c.style.aspectRatio='1';
  }
  function hideCursor(){$('cursor').hidden=true;}
  function point(e){
    const b=canvas.getBoundingClientRect();
    const axis=n=>Math.round(Math.max(0,Math.min(1,n))*1000);
    const pen=e.pointerType==='pen'?e.pressure:1;
    return [axis((e.clientX-b.left)/b.width),axis((e.clientY-b.top)/b.height),Math.round(pressure*pen)];
  }
  function begin(p,id){
    if(playing||current)return false;
    if(recipe.strokes.length>=300){say('This sheet holds 300 strokes. Save a recipe or start a fresh sheet.');return false;}
    current={width,points:[p]};activeId=id;R.dab(sheet,p,width);requestPaint();return true;
  }
  function add(p){
    if(!current||current.points.length>=4096)return;
    const last=current.points.at(-1);
    if(p[0]===last[0]&&p[1]===last[1])return;
    current.points.push(p);R.segment(sheet,last,p,current.width);requestPaint();
  }
  function finish(){
    if(!current)return;
    const s=current; current=null;activeId=null;recipe.strokes.push(s);
    try{R.validate(recipe);}
    catch(e){recipe.strokes.pop();sheet=R.render(recipe);paint();sync();say(e.message+' Start a fresh sheet or undo.');return;}
    example=false;remember();sync();say(storageAvailable?'Stroke recorded.':'Stroke recorded. Save a recipe to keep this session.');
  }
  canvas.addEventListener('pointerdown',e=>{
    if(!e.isPrimary||e.button!==0||playing)return;
    const p=point(e);if(!begin(p,e.pointerId))return;
    canvas.focus({preventScroll:true});canvas.setPointerCapture(e.pointerId);cursor(p);e.preventDefault();
  });
  canvas.addEventListener('pointermove',e=>{
    if(!e.isPrimary||playing)return;
    const p=point(e);cursor(p);
    if(e.pointerId===activeId){const events=e.getCoalescedEvents?.()||[];for(const q of events)add(point(q));add(p);}
  });
  canvas.addEventListener('pointerup',e=>{
    if(e.pointerId===activeId){const p=point(e);if(e.pointerType==='pen'&&!p[2])p[2]=current.points.at(-1)[2];add(p);finish();}
    if(e.pointerType!=='mouse')hideCursor();
  });
  for(const event of ['pointercancel','lostpointercapture'])canvas.addEventListener(event,e=>{if(e.pointerId===activeId)finish();hideCursor();});
  canvas.addEventListener('pointerleave',()=>{if(!current)hideCursor();});
  canvas.addEventListener('blur',()=>{if(activeId==='keyboard')finish();hideCursor();});
  canvas.addEventListener('keydown',e=>{
    if(playing||current&&activeId!=='keyboard')return;
    const arrows={ArrowRight:[1,0],ArrowLeft:[-1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
    if(e.code==='Space'){
      e.preventDefault();if(e.repeat)return;
      if(current)finish();else if(begin([...keyPos,pressure],'keyboard'))say('Stick down. Move with arrow keys.');cursor(keyPos);
    }else if(e.key==='Escape'){finish();hideCursor();}
    else if(arrows[e.key]){
      e.preventDefault();const d=arrows[e.key],step=e.shiftKey?70:18;
      keyPos=keyPos.map((n,i)=>Math.max(0,Math.min(1000,n+d[i]*step)));
      if(current)add([...keyPos,pressure]);cursor(keyPos);
    }
  });
  $('pressure').oninput=e=>{pressure=Number(e.target.value)*10;$('pressureLabel').textContent=e.target.value+'%';};
  for(const b of $('widths').children)b.onclick=()=>{width=Number(b.dataset.width);for(const v of $('widths').children)v.setAttribute('aria-pressed',String(b===v));};
  $('undo').onclick=()=>{
    finish();example=false;if(recipe.strokes.length)recipe.strokes.pop();
    else if(recovery[recipe.plate]){recipe=recovery[recipe.plate];delete recovery[recipe.plate];}
    sheet=R.render(recipe);paint();remember();sync();say('Previous impression restored.');
  };
  $('fresh').onclick=()=>{
    finish();stopReplay();example=false;
    if(recipe.strokes.length)recovery[recipe.plate]=recipe;
    loadRecipe(R.blank(recipe.plate,recipe.seed),'Fresh paper. Drag from different directions to find its ridges.');remember();
  };
  $('startBlank').onclick=()=>$('fresh').click();
  $('replay').onclick=()=>{
    finish();
    if(playing){stopReplay();say('Replay stopped. The full impression is back.');return;}
    if(!recipe.strokes.length)return;
    sheet=R.createSheet(recipe.plate,recipe.seed);visibleStrokes=0;playing=true;paint();sync();
    say('Replaying the recorded strokes.');let next=0;
    const tick=t=>{
      if(!playing)return;
      if(t>=next){
        R.applyStroke(sheet,recipe.strokes[visibleStrokes++]);paint();sync();next=t+(matchMedia('(prefers-reduced-motion: reduce)').matches?0:65);
      }
      if(visibleStrokes===recipe.strokes.length){playing=false;sync();say('Replay complete. You can continue rubbing.');}
      else replayFrame=requestAnimationFrame(tick);
    };replayFrame=requestAnimationFrame(tick);
  };
  function download(blob,ext){
    if(!blob){say('Export failed. Please try again.');return;}
    const url=URL.createObjectURL(blob),anchor=document.createElement('a');
    anchor.href=url;anchor.download='carbon-'+recipe.plate+'-'+recipe.seed+'.'+ext;anchor.click();
    setTimeout(()=>URL.revokeObjectURL(url),15000);
  }
  $('save').onclick=()=>{finish();download(new Blob([JSON.stringify(recipe,null,2)],{type:'application/json'}),'json');say('Stroke recipe exported.');};
  $('load').onclick=()=>$('file').click();
  $('file').onchange=async e=>{
    const f=e.target.files[0];e.target.value='';if(!f)return;
    try{
      if(f.size>4000000)throw Error('Recipe file exceeds 4 MB.');
      const r=R.validate(JSON.parse(await f.text()));finish();example=false;
      cabinet[recipe.plate]=recipe;
      loadRecipe(r,'Recipe loaded. Replay it or continue rubbing.');remember();
    }catch(err){say('Could not load. '+err.message);}
  };
  $('export').onclick=()=>{
    finish();stopReplay();
    const out=document.createElement('canvas');out.width=R.W;out.height=R.H+96;
    const c=out.getContext('2d');c.fillStyle='#f4f0dc';c.fillRect(0,0,out.width,out.height);
    c.drawImage(canvas,0,34);c.fillStyle='#38392f';c.font='12px monospace';c.fillText($('paperNo').textContent,22,23);
    c.textAlign='right';c.fillText('GRAPHITE ON PAPER',out.width-22,23);
    c.fillRect(22,34+R.H+7,out.width-44,1);c.textAlign='left';c.font='italic 25px Georgia,serif';c.fillText($('paperName').textContent,22,out.height-20);
    c.textAlign='right';c.font='12px monospace';c.fillText($('paperRef').textContent,out.width-22,out.height-20);
    out.toBlob(blob=>download(blob,'png'),'image/png');say('Captioned print exported.');
  };
  $('help').onclick=()=>$('guide').showModal();$('closeGuide').onclick=()=>$('guide').close();
  $('paperRef').onclick=()=>{
    finish();stopReplay();
    $('seedValue').value=recipe.seed;$('seedDialog').showModal();$('seedValue').select();
  };
  $('closeSeed').onclick=()=>$('seedDialog').close();
  $('seedForm').onsubmit=e=>{
    e.preventDefault();
    const seed=$('seedValue').valueAsNumber;
    if(!Number.isInteger(seed)||seed<0||seed>999999)return;
    $('seedDialog').close();
    if(seed===recipe.seed){say('This specimen is already on the table.');return;}
    recovery[recipe.plate]=recipe;example=false;
    loadRecipe(R.blank(recipe.plate,seed),'New specimen on the table. Rub the fresh paper, or Undo to recover the previous sheet.');
    remember();
  };
  loadRecipe(recipe,example?'A worked example is open. Rub to add a stroke, or start a fresh sheet.':'Your last impression is open. Rub to continue.');
})();
