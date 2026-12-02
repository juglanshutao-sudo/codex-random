(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const key = 'ripple-plate.shelf.v1';
  const letters = 'ABCDE';
  const field = $('field'), ctx = field.getContext('2d', {alpha:false});
  let recipe = Ripple.validate(Ripple.studies[0]);
  let selected = 0, showPins = true, moving = false, dirty = true;
  let coefficients, imageData, scheduled = false, previousTime;
  const tables = Object.fromEntries(Object.entries(Ripple.palettes).map(([key,p]) => [key, Ripple.inkTable(p)]));
  const masks = {crest:Ripple.inkTable(null,'crest'),trough:Ripple.inkTable(null,'trough')};
  const lookup = (plate,mode) => mode==='composite' ? tables[plate.ink] : masks[mode];
  const say = msg => { $('status').textContent = msg; };
  const round = x => Math.round(x*10)/10;
  const nameAt = i => 'Source ' + letters[i];

  function schedule(rebuild = false) {
    dirty ||= rebuild;
    if (!scheduled) { scheduled = true; requestAnimationFrame(draw); }
  }
  function draw(now) {
    scheduled = false;
    if (moving && previousTime !== undefined) recipe.angle = (recipe.angle + Math.min(100,now - previousTime)*.055) % 360;
    previousTime = moving ? now : undefined;
    if (dirty) {
      coefficients = Ripple.field(recipe,field.width,field.height);
      imageData = ctx.createImageData(field.width,field.height);
      dirty = false;
    }
    Ripple.paint(coefficients,recipe.angle,lookup(recipe,$('film').value),imageData.data);
    ctx.putImageData(imageData,0,0);
    if (matchMedia('(max-width:680px)').matches) {
      const mini=$('mini'); mini.getContext('2d').drawImage(field,0,0,mini.width,mini.height);
    }
    $('frame').textContent = String(Math.floor(recipe.angle)%360).padStart(3,'0') + '°';
    if (moving) schedule();
  }
  function setMotion(on) {
    moving = on; previousTime = undefined;
    $('play').textContent = on ? 'Freeze' : 'Animate';
    $('play').setAttribute('aria-pressed',String(on));
    $('plate-state').textContent = on ? 'Live frame' : 'Frozen frame';
    $('plate-state').classList.toggle('live',on);
    schedule();
  }
  function drawPrint(canvas,r,mode='composite',cached=null) {
    const g = canvas.getContext('2d',{alpha:false});
    const pixels = g.createImageData(canvas.width,canvas.height);
    Ripple.paint(cached || Ripple.field(r,canvas.width,canvas.height),r.angle,lookup(r,mode),pixels.data);
    g.putImageData(pixels,0,0);
  }
  function renderParameters() {
    const s = recipe.sources[selected];
    $('x').value=s.x; $('y').value=s.y; $('phase').value=s.phase;
    $('phase-value').textContent = s.phase+'°'; $('wavelength').value=recipe.wavelength;
    $('wave-value').textContent = recipe.wavelength+' u';
    $('count').textContent=recipe.sources.length+' / 5';
    $('remove').disabled=recipe.sources.length===1;
    $('title').textContent=recipe.name;
    $('field').setAttribute('aria-label',recipe.name+', '+$('film').selectedOptions[0].textContent+', '+recipe.sources.length+' wave sources in '+Ripple.palettes[recipe.ink].name);
    $('ink-name').textContent=Ripple.palettes[recipe.ink].name;
    for (const b of $('inks').children) b.setAttribute('aria-pressed',String(b.dataset.ink===recipe.ink));
    for (const b of $('gallery').children) b.setAttribute('aria-pressed',String(JSON.stringify(Ripple.studies[Number(b.dataset.index)])===JSON.stringify(recipe)));
  }
  function updatePins() {
    [...$('markers').children].forEach((pin,i) => {
      const s=recipe.sources[i];
      pin.style.left=(s.x/Ripple.WIDTH*100)+'%';
      pin.style.top=(s.y/Ripple.HEIGHT*100)+'%';
      pin.setAttribute('aria-pressed',String(i===selected));
      pin.setAttribute('aria-label',nameAt(i)+', X '+s.x+', Y '+s.y+'. Move with arrow keys.');
      const b=$('source-row').children[i];
      b.classList.toggle('selected',i===selected); b.setAttribute('aria-pressed',String(i===selected));
    });
  }
  function pick(i) { selected=i; renderParameters(); updatePins(); }
  function moveSource(x,y) {
    const s=recipe.sources[selected];
    s.x=Math.max(0,Math.min(Ripple.WIDTH,x));
    s.y=Math.max(0,Math.min(Ripple.HEIGHT,y));
    renderParameters(); updatePins(); schedule(true);
  }
  function buildSources() {
    $('source-row').replaceChildren(); $('markers').replaceChildren();
    recipe.sources.forEach((_,i) => {
      const b=document.createElement('button'); b.textContent=letters[i];
      b.setAttribute('aria-label','Edit '+nameAt(i)); b.onclick=()=>pick(i);
      $('source-row').append(b);
      const pin=document.createElement('button'), label=document.createElement('span');
      label.textContent=letters[i]; pin.append(label); pin.className='pin';
      pin.addEventListener('click',()=>pick(i));
      let activePointer=null;
      pin.onpointerdown=e=>{
        if(e.button!==0) return;
        pick(i); activePointer=e.pointerId;pin.setPointerCapture(activePointer);
      };
      pin.onpointermove=e=>{
        if(e.pointerId!==activePointer) return;
        const rect=field.getBoundingClientRect();
        moveSource(round((e.clientX-rect.left)*Ripple.WIDTH/rect.width),round((e.clientY-rect.top)*Ripple.HEIGHT/rect.height));
      };
      pin.onlostpointercapture=()=>{activePointer=null;};
      pin.onkeydown=e=>{
        const delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
        if(!delta)return;
        e.preventDefault();pick(i);const s=recipe.sources[i],step=e.shiftKey?5:1;
        moveSource(s.x+step*delta[0],s.y+step*delta[1]);
      };
      $('markers').append(pin);
    });
    const add=document.createElement('button');
    add.textContent='+'; add.setAttribute('aria-label','Add source'); add.disabled=recipe.sources.length>=5;
    add.onclick=()=>{
      const spots=[[75,50],[100,32],[42,29],[88,71],[117,58]];
      const [x,y]=spots[recipe.sources.length];
      recipe.sources.push({x,y,phase:0}); selected=recipe.sources.length-1;
      buildSources();schedule(true);$('source-row').children[selected].focus();say(nameAt(selected)+' added.');
    };
    $('source-row').append(add); renderParameters();updatePins();
  }
  function load(data) {
    const next=Ripple.validate(data);
    setMotion(false); recipe=next;selected=0;$('film').value='composite';buildSources();schedule(true);
  }
  function download(blob,suffix,baseName) {
    const url=URL.createObjectURL(blob), a=document.createElement('a');
    a.href=url;a.download=(baseName.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'')||'ripple-plate')+suffix;
    document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
  }
  for(const [i,r] of Ripple.studies.entries()){
    const b=document.createElement('button'), c=document.createElement('canvas'), s=document.createElement('span');
    b.className='study';b.dataset.index=i;c.width=120;c.height=80;c.setAttribute('aria-hidden','true');
    drawPrint(c,r);s.textContent=r.name;b.append(c,s);b.onclick=()=>{load(r);say('Loaded '+r.name+'.');};
    $('gallery').append(b);
  }
  for(const [id,p] of Object.entries(Ripple.palettes)){
    const b=document.createElement('button');b.dataset.ink=id;b.setAttribute('aria-label',p.name);b.title=p.name;
    for(const rgb of [p.crest,p.trough]){const s=document.createElement('span');s.style.background='rgb('+rgb.join(',')+')';b.append(s);}
    b.onclick=()=>{recipe.ink=id;renderParameters();schedule();};$('inks').append(b);
  }
  $('remove').onclick=()=>{
    if(recipe.sources.length<=1)return;
    recipe.sources.splice(selected,1);selected=Math.min(selected,recipe.sources.length-1);
    buildSources();schedule(true);$('source-row').children[selected].focus();say('Source removed.');
  };
  for(const axis of ['x','y']) {
    $(axis).onchange=()=>{
      const v=$(axis).valueAsNumber,max=axis==='x'?Ripple.WIDTH:Ripple.HEIGHT;
      if(!Number.isFinite(v)||v<0||v>max){say('Enter a position between 0 and '+max+'.');renderParameters();return;}
      const s=recipe.sources[selected];moveSource(axis==='x'?v:s.x,axis==='y'?v:s.y);
    };
  }
  // Accept imported fractional values exactly. Keep human keyboard steps
  // predictable even though native step="any" varies across browsers.
  for (const id of ['phase','wavelength']) {
    const control=$(id);
    control.onkeydown=e=>{
      const step={ArrowRight:1,ArrowUp:1,ArrowLeft:-1,ArrowDown:-1}[e.key];
      if (!step) return;
      e.preventDefault();
      control.value=Math.max(+control.min,Math.min(+control.max,control.valueAsNumber+step));
      control.dispatchEvent(new Event('input'));
    };
  }
  $('phase').oninput=e=>{recipe.sources[selected].phase=e.isTrusted?round($('phase').valueAsNumber):$('phase').valueAsNumber;renderParameters();schedule(true);};
  $('wavelength').oninput=e=>{recipe.wavelength=e.isTrusted?round($('wavelength').valueAsNumber):$('wavelength').valueAsNumber;renderParameters();schedule(true);};
  $('play').onclick=()=>setMotion(!moving);
  $('handles').onclick=()=>{showPins=!showPins;$('markers').hidden=!showPins;$('handles').setAttribute('aria-pressed',String(showPins));$('handles').textContent=showPins?'Hide pins':'Show pins';};
  $('open').onclick=()=>$('file').click();
  $('file').onchange=async()=>{
    const f=$('file').files[0];if(!f)return;
    try {
      if(f.size>32768)throw Error('File exceeds the 32 KiB recipe limit.');
      load(JSON.parse(await f.text())); say('Opened '+recipe.name+'.');
    } catch(e){say('Could not open recipe. '+e.message);}
    $('file').value='';
  };
  $('save').onclick=()=>{
    try{localStorage.setItem(key,JSON.stringify(recipe));$('recall').disabled=false;say('Saved this frame to the local shelf.');}
    catch{say('Shelf unavailable. Use Download JSON to save this frame.');}
  };
  $('recall').onclick=()=>{
    try{load(JSON.parse(localStorage.getItem(key)));say('Reopened the saved frame.');}
    catch{say('Shelf recipe is unavailable. Open a recipe file or save a new frame.');}
  };
  $('download').onclick=()=>{download(new Blob([JSON.stringify(recipe,null,2)+'\n'],{type:'application/json'}),'.ripple.json',recipe.name);say('Recipe downloaded with the current frame.');};
  $('film').onchange=()=>{
    const mode=$('film').value;
    $('field').setAttribute('aria-label',recipe.name+' · '+$('film').selectedOptions[0].textContent);
    say(mode==='composite'?'Viewing both inks.':'Viewing the '+mode+' film. Black marks where ink lands.');
    schedule();
  };
  async function renderExport(asFilms) {
    setMotion(false);
    const snapshot=Ripple.validate(recipe);
    $('export').disabled=true;$('films').disabled=true;
    say(asFilms?'Separating the two inks…':'Rendering the print…');
    try {
      await new Promise(resolve=>setTimeout(resolve,0));
      const canvas=document.createElement('canvas');
      canvas.width=1800;canvas.height=1200;
      const cached=Ripple.field(snapshot,canvas.width,canvas.height);
      const png=async mode=>{
        drawPrint(canvas,snapshot,mode,cached);
        const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/png'));
        if(!blob)throw Error('The browser could not encode the print.');
        return blob;
      };
      if(asFilms) {
        const entries=[];
        for(const mode of ['crest','trough']) entries.push([mode+'.png',await png(mode)]);
        entries.push(['plate.ripple.json',new Blob([JSON.stringify(snapshot,null,2)+'\n'],{type:'application/json'})]);
        download(await FilmArchive.zip(entries),'-films.zip',snapshot.name);
        say('Exported two registered films and their frozen recipe.');
      } else {
        download(await png('composite'),'.png',snapshot.name);
        say('Exported '+snapshot.name+' · 1800 × 1200 PNG.');
      }
    } catch(e) { say('Export failed. '+e.message); }
    finally { $('export').disabled=false;$('films').disabled=false; }
  }
  $('export').onclick=()=>renderExport(false);
  $('films').onclick=()=>renderExport(true);
  try{$('recall').disabled=!localStorage.getItem(key);}catch{$('recall').disabled=true;}
  matchMedia('(max-width:680px)').addEventListener('change',()=>schedule());
  buildSources();schedule(true);
})();
