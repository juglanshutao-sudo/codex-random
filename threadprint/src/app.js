(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const builtins = new Map(ThreadSpecimens.map(item => [item.id, {
    ...item, src: 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(item.svg)
  }]));
  const storageKey = 'threadprint.workbench.v1';
  const defaults = {id:'luna', pins:144, limit:1400, step:null, mode:'thread', custom:null};
  const state = {...defaults};
  let storageOK = true;
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey) || 'null');
    if (saved && saved.version === 1) {
      if (saved.custom && typeof saved.custom.name === 'string' && typeof saved.custom.src === 'string' &&
          saved.custom.src.length <= 1200000 && saved.custom.src.startsWith('data:image/png;base64,')) {
        state.custom = {name:saved.custom.name.slice(0,64), src:saved.custom.src};
      }
      if (builtins.has(saved.id) || (saved.id === 'custom' && state.custom)) state.id = saved.id;
      if ([96,144,192].includes(saved.pins)) state.pins = saved.pins;
      if (Number.isInteger(saved.limit) && saved.limit >= 400 && saved.limit <= 2400 && saved.limit % 100 === 0) state.limit = saved.limit;
      if (Number.isSafeInteger(saved.step) && saved.step >= 0) state.step = saved.step;
      if (saved.mode === 'source') state.mode = 'source';
    }
  } catch { /* A damaged or unavailable browser store opens a fresh bench. */ }
  let result = null, artwork = null, busy = false, revision = 0;
  let worker = null, workerURL = null, timer = 0, fileRevision = 0;
  let playback = null, frame = 0, saveTimer = 0;
  const fmt = number => number.toLocaleString('en-US');
  const pictureCache = new Map();
  const motion = matchMedia('(prefers-reduced-motion: reduce)');

  function status(message, error = false) {
    $('status').textContent = message;
    $('status').dataset.error = String(error);
  }
  function save() {
    clearTimeout(saveTimer);
    if (busy) return;
    try { localStorage.setItem(storageKey, JSON.stringify({version:1, ...state})); }
    catch {
      storageOK = false;
      status('本机存储不可用。可以导出绕线谱留存。');
    }
  }
  function queueSave() {
    clearTimeout(saveTimer);
    saveTimer = setTimeout(save,100);
  }
  function activeSpecimen() {
    return state.id === 'custom' ? state.custom : builtins.get(state.id);
  }
  function makeCanvas(size) {
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = size;
    return canvas;
  }
  function loadImage(src) {
    return new Promise((resolve,reject) => {
      const image = new Image();
      image.onload = () => resolve(image);
      image.onerror = () => reject(new Error('图片未能解码'));
      image.src = src;
    });
  }
  function square(image,size) {
    const output = makeCanvas(size), ctx = output.getContext('2d',{willReadFrequently:true});
    const w = image.naturalWidth || image.width, h = image.naturalHeight || image.height;
    const side = Math.min(w,h);
    if (!side) throw new Error('图片没有有效尺寸');
    ctx.fillStyle = '#fff'; ctx.fillRect(0,0,size,size);
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(image,(w-side)/2,(h-side)/2,side,side,0,0,size,size);
    return output;
  }
  function toGray(canvas, write) {
    const ctx = canvas.getContext('2d',{willReadFrequently:true});
    const pixels = ctx.getImageData(0,0,canvas.width,canvas.height), data = pixels.data;
    const gray = new Uint8Array(data.length/4);
    for (let i=0;i<gray.length;i++) {
      const j=i*4;
      gray[i]=Math.round(.2126*data[j]+.7152*data[j+1]+.0722*data[j+2]);
      if (write) data[j]=data[j+1]=data[j+2]=gray[i];
    }
    if (write) ctx.putImageData(pixels,0,0);
    return gray;
  }
  async function prepare(item) {
    if (pictureCache.has(item.src)) return pictureCache.get(item.src);
    const image = await loadImage(item.src);
    const display = square(image,512);
    toGray(display,true);
    const gray = toGray(square(display,128),false);
    const prepared = {display,gray};
    if (state.id !== 'custom') pictureCache.set(item.src,prepared);
    return prepared;
  }
  function fillSlider(slider) {
    const range = Number(slider.max)-Number(slider.min);
    const percent = range > 0 ? (Number(slider.value)-Number(slider.min))/range*100 : 0;
    slider.style.setProperty('--fill',percent+'%');
  }
  function paint() {
    ThreadBoard.paint($('board'),{pins:state.pins,path:result?.path || [0],step:state.step || 0,
      mode:state.mode,image:artwork,highlight:!!result && state.step>0 && state.step<result.path.length-1});
  }
  function timeline() {
    const total = result ? result.path.length-1 : 0;
    $('scrub').max = total; $('scrub').value = state.step || 0;
    const complete = total > 0 && state.step === total;
    const early = complete && result.reason === 'converged' && total < state.limit;
    $('segment-count').textContent = fmt(state.step || 0)+' / '+fmt(total)+' 段'+(early ? ' · 提前收线' : '');
    const pinName = i => String(result.path[i]+1).padStart(3,'0');
    $('current-chord').textContent = state.step > 0 && !complete ? '钉 '+pinName(state.step-1)+' → '+pinName(state.step) : '';
    $('scrub').setAttribute('aria-valuetext','第 '+(state.step || 0)+' 段，共 '+total+' 段');
    fillSlider($('scrub'));
    const label = playback ? '暂停绕线' : (state.step === total ? '重播绕线' : '继续绕线');
    $('play').setAttribute('aria-label',label); $('play').title = label;
    $('play').querySelector('use').setAttribute('href',playback ? '#i-pause' : '#i-play');
  }
  function controls() {
    const item = activeSpecimen();
    $('plate-name').textContent = item.name;
    $('latin').textContent = item.latin || 'Personal study';
    $('plate-no').textContent = state.id === 'custom' ? '个人底稿' : 'PLATE 0'+(ThreadSpecimens.findIndex(x=>x.id===state.id)+1);
    $('board').setAttribute('aria-label',item.name+'，'+(state.mode==='source'?'原稿':'绕线图')+'，'+state.pins+' 枚钉');
    for (const button of $('specimens').children) button.setAttribute('aria-pressed',String(button.dataset.id===state.id));
    for (const button of $('pins').children) button.setAttribute('aria-pressed',String(+button.dataset.pins === state.pins));
    $('mode-source').setAttribute('aria-pressed',String(state.mode==='source'));
    $('mode-thread').setAttribute('aria-pressed',String(state.mode==='thread'));
    $('limit').value = state.limit; $('limit-value').textContent = fmt(state.limit); fillSlider($('limit'));
    const hasLines = !busy && result?.path.length > 1;
    $('play').disabled = $('scrub').disabled = $('export').disabled = !hasLines;
    $('length').textContent = result ? (result.diameterLengths*.18).toFixed(1) : '—';
    timeline(); paint();
  }
  function stop() {
    cancelAnimationFrame(frame); playback = null;
  }
  function succeeded(value,wanted,version) {
    if (version!==revision) return;
    result=value; busy=false;
    const total = value.path.length-1;
    state.step = wanted===null ? total : Math.min(wanted,total);
    controls(); save();
    if (!storageOK) return;
    if (!total) status('底稿在圆内太浅，未生成线段。换一幅深色主体的图试试。');
    else if (value.reason==='converged') status('已在 '+fmt(total)+' 段收线。从当前钉再连一段已无法改善明暗。');
    else status('已绕满 '+fmt(total)+' 段。'+(state.limit<2400 ? '可以提高线段上限继续试算。' : '已达到工坊的线段上限。'));
  }
  function failed(version) {
    if (version!==revision) return;
    busy=false; result=null; state.step=0; controls();
    status('这幅底稿未能计算。请重新导入图片或选择内置底稿。',true);
  }
  function compute(gray,options,onResult,onFailure) {
    const fallback = () => {
      try { onResult(ThreadSolver.solve(gray,options)); } catch { onFailure(); }
    };
    try {
      if (!workerURL) {
        const source=$('code-solver').textContent+'\nself.onmessage = event => {const {gray,options}=event.data; self.postMessage(ThreadSolver.solve(gray,options));};';
        workerURL=URL.createObjectURL(new Blob([source],{type:'text/javascript'}));
      }
      const task=new Worker(workerURL);
      worker=task;
      task.onmessage=event=>{task.terminate(); if (worker===task) {worker=null;onResult(event.data);}};
      task.onerror=event=>{event.preventDefault();task.terminate();if (worker===task) {worker=null;fallback();}};
      task.postMessage({gray,options});
    } catch { fallback(); }
  }
  function solve(wanted=null,delay=0) {
    const version=++revision, item=activeSpecimen();
    stop(); clearTimeout(timer); if (worker) worker.terminate(); worker=null;
    busy=true; result=null; artwork=null; state.step=0; controls();
    status('正在从 001 号钉计算路线…');
    timer=setTimeout(async()=>{
      try {
        const prepared=await prepare(item);
        if(version!==revision) return;
        artwork=prepared.display; paint();
        compute(prepared.gray,{size:128,pins:state.pins,limit:state.limit},
          value=>succeeded(value,wanted,version),()=>failed(version));
      } catch {failed(version);}
    },delay);
  }
  function view(mode) {
    stop(); state.mode=mode; controls(); queueSave();
  }
  function playFrame(now) {
    if (!playback || !result) return;
    const total=result.path.length-1;
    const next=Math.min(total,playback.start+Math.floor((now-playback.time)*playback.rate));
    if (next!==state.step) { state.step=next; timeline(); paint(); }
    if (next>=total) {stop();timeline();save();}
    else frame=requestAnimationFrame(playFrame);
  }
  for (const item of builtins.values()) {
    const button=document.createElement('button');button.className='specimen';button.dataset.id=item.id;
    const img=document.createElement('img');img.alt='';img.src=item.src;
    const name=document.createElement('span');name.textContent=item.name;
    button.innerHTML='<svg class="icon" aria-hidden="true"><use href="#i-check"/></svg>';
    button.append(img,name);$('specimens').append(button);
    button.onclick=()=>{
      ++fileRevision;
      if (state.id===item.id && result) return;
      state.id=item.id;state.mode='thread';solve();
    };
  }
  $('pins').onclick=event=>{
    const button=event.target.closest('[data-pins]');
    if (button && +button.dataset.pins!==state.pins) {state.pins=+button.dataset.pins;solve();}
  };
  $('limit').oninput=()=>{
    const next=Number($('limit').value);
    if(next!==state.limit){state.limit=next;solve(null,90);}
  };
  $('mode-source').onclick=()=>view('source'); $('mode-thread').onclick=()=>view('thread');
  $('play').onclick=()=>{
    if (!result || busy) return;
    if(playback){stop();timeline();save();return;}
    const total=result.path.length-1;
    if(state.step===total) state.step=0;
    state.mode='thread';
    playback={start:state.step,time:performance.now(),rate:Math.max(.015,total/(motion.matches ? 18000 : 12000))};
    controls();frame=requestAnimationFrame(playFrame);
  };
  $('scrub').oninput=()=>{
    if (!result) return;
    stop();state.mode='thread';state.step=Number($('scrub').value);controls();queueSave();
  };
  $('upload').onchange=async()=>{
    const file=$('upload').files[0], ticket=++fileRevision;
    $('upload').value=''; if(!file) return;
    if(!['image/png','image/jpeg','image/webp'].includes(file.type) || file.size>12*1024*1024) {
      status('请选择 12 MB 以内的 JPG、PNG 或 WebP。',true);return;
    }
    const url=URL.createObjectURL(file);
    try {
      const loaded=await loadImage(url);
      if(ticket!==fileRevision) return;
      const local=square(loaded,384);
      toGray(local,true);
      state.custom={name:file.name.replace(/\.[^.]+$/,'').slice(0,64) || '个人底稿',src:local.toDataURL('image/png')};
      state.id='custom';state.mode='thread';solve();
    } catch {if(ticket===fileRevision) status('图片无法读取。请换一张有效的 JPG、PNG 或 WebP。',true);}
    finally {URL.revokeObjectURL(url);}
  };
  $('export').onclick=()=>{
    if(!result || result.path.length<2 || busy) return;
    try {
      const name=activeSpecimen().name;
      const html=ThreadExport.booklet({name,path:result.path,pins:state.pins,diameterMM:180});
      const url=URL.createObjectURL(new Blob([html],{type:'text/html;charset=utf-8'}));
      const link=document.createElement('a');link.href=url;link.download='引线-'+name.replace(/[\\/:*?"<>|]/g,'-')+'-绕线谱.html';
      document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);
      status('绕线谱已生成。打开下载的 HTML 即可查看或打印整幅钉序。');
    } catch {status('绕线谱生成失败，请再试一次。',true);}
  };
  $('guide').onclick=()=>{stop();timeline();queueSave();$('manual').showModal();};
  $('close-guide').onclick=()=>$('manual').close();
  $('manual').onclick=event=>{if(event.target===$('manual')){
    const box=$('manual').getBoundingClientRect();
    if(event.clientX<box.left||event.clientX>box.right||event.clientY<box.top||event.clientY>box.bottom) $('manual').close();
  }};
  new ResizeObserver(paint).observe($('board'));
  window.addEventListener('pagehide',save);
  document.addEventListener('visibilitychange',()=>{if(document.hidden && playback){stop();timeline();save();}});
  solve(state.step);
})();
