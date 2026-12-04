(() => {
  'use strict';
  const $=id=>document.getElementById(id);
  const palette=Tessera.PALETTE, caps=palette.map(()=>null);
  const icons={print:'M6 9V3h12v6M6 17H3v-7h18v7h-3M6 14h12v7H6zM17 12h1',
    upload:'M12 16V3m-5 5 5-5 5 5M3.5 15v5h17v-5',download:'M12 3v13m-5-5 5 5 5-5M4 17v4h16v-4',
    source:'M3 4h18v16H3zM3 16l6-6 4 4 3-3 5 5M16 8h.1',
    zoom:'M15.5 15.5l5 5M10 6v8m-4-4h8 M17.5 10a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0',
    ledger:'M4 3h15v18H4zM8 3v18M11 8h5m-5 4h5m-5 4h5'};
  document.querySelectorAll('[data-i]').forEach(e=>{e.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+icons[e.dataset.i]+'"/></svg>';});
  let mode='mosaic', selected=null, showOriginal=false, zoom=false;
  let inspected=null;
  let current=null, rgb=null, result=null, cols=0, rows=0, loadId=0, toastTimer;
  const sampleUrls={};
  const linear=Array.from({length:256},(_,v)=>{const s=v/255;return s<=.04045?s/12.92:((s+.055)/1.055)**2.4;});
  const srgb=v=>Math.round(255*(v<=.0031308?12.92*v:1.055*v**(1/2.4)-.055));
  function notify(msg) {
    $('feedback').textContent=msg;$('feedback').hidden=false;clearTimeout(toastTimer);
    toastTimer=setTimeout(()=>{$('feedback').hidden=true;},4500);
  }
  function decode(url) {
    return new Promise((resolve,reject)=>{const img=new Image();img.onload=()=>resolve(img);
      img.onerror=()=>reject(new Error('图片无法读取，当前图样已保留。'));img.src=url;});
  }
  // The small raster is only the on-screen original preview. Sampling uses the decoded source.
  function raster(img) {
    const factor=Math.min(1,720/Math.max(img.naturalWidth,img.naturalHeight));
    const canvas=document.createElement('canvas');
    canvas.width=Math.max(1,Math.round(img.naturalWidth*factor));
    canvas.height=Math.max(1,Math.round(img.naturalHeight*factor));
    const ctx=canvas.getContext('2d',{willReadFrequently:true});
    if(!ctx) throw new Error('无法读取图像像素，请更换浏览器。');
    ctx.fillStyle=palette[0].hex;ctx.fillRect(0,0,canvas.width,canvas.height);
    ctx.drawImage(img,0,0,canvas.width,canvas.height);
    return {img,sourceWidth:img.naturalWidth,sourceHeight:img.naturalHeight,w:canvas.width,h:canvas.height,preview:canvas.toDataURL('image/png'),samples:new Map()};
  }
  // Decode full-resolution strips so fine details are never averaged in gamma-
  // encoded sRGB by a canvas resize. Fractional border pixels contribute only
  // their overlap with the tile. Cache by grid size for inventory exploration.
  function averageTiles(src, c, r) {
    const {img,sourceWidth:w,sourceHeight:h}=src;
    const canvas=document.createElement('canvas');
    canvas.width=w;canvas.height=Math.min(96,h);
    const ctx=canvas.getContext('2d',{willReadFrequently:true});
    if(!ctx)throw new Error('浏览器无法读取原图像素。');
    const sums=new Float64Array(c*r*3);
    const bounds=Array.from({length:c},(_,x)=>[x*w/c,(x+1)*w/c]);
    for(let sy=0;sy<h;sy+=canvas.height){
      const length=Math.min(canvas.height,h-sy);
      ctx.fillStyle=palette[0].hex;ctx.fillRect(0,0,w,length);
      ctx.drawImage(img,0,sy,w,length,0,0,w,length);
      const data=ctx.getImageData(0,0,w,length).data;
      const lastRow=Math.min(r,Math.ceil((sy+length)*r/h));
      for(let y=Math.floor(sy*r/h);y<lastRow;y++){
        const top=Math.max(sy,y*h/r),bottom=Math.min(sy+length,(y+1)*h/r);
        for(let x=0;x<c;x++){
          const [left,right]=bounds[x],out=(y*c+x)*3;
          let red=0,green=0,blue=0;
          for(let py=Math.floor(top);py<Math.ceil(bottom);py++){
            const dy=Math.min(py+1,bottom)-Math.max(py,top);
            const offset=(py-sy)*w;
            for(let px=Math.floor(left);px<Math.ceil(right);px++){
              const area=dy*(Math.min(px+1,right)-Math.max(px,left)),i=(offset+px)*4;
              red+=area*linear[data[i]];green+=area*linear[data[i+1]];blue+=area*linear[data[i+2]];
            }
          }
          sums[out]+=red;sums[out+1]+=green;sums[out+2]+=blue;
        }
      }
    }
    const area=w*h/(c*r);
    return Uint8Array.from(sums,v=>srgb(Math.min(1,v/area)));
  }
  function sampleCells() {
    const edge=Number($('grid-size').value);
    ({cols,rows}=Tessera.gridSize(current.sourceWidth,current.sourceHeight,edge));
    if(!current.samples.has(edge))current.samples.set(edge,averageTiles(current,cols,rows));
    rgb=current.samples.get(edge);
    inspected=null;allocate();
  }
  function allocate() {
    result=Tessera.solve(rgb,caps);
    $('stats-total').textContent=String(cols*rows);
    $('mobile-counts').textContent='换色 '+result.reassigned+' 格 · 缺砖 '+result.missing+' 格';
    $('stats-missing').textContent=String(result.missing);
    $('stats-changed').textContent=String(result.reassigned);
    $('stats-missing').classList.toggle('attention',result.missing>0);
    $('stats-changed').classList.toggle('attention',result.reassigned>0);
    $('dimensions').textContent=cols+' × '+rows+' 格';
    palette.forEach((p,i)=>{
      const row=$('stock-body').rows[i];
      row.querySelector('[data-used]').textContent=String(result.used[i]);
      row.classList.toggle('limited',caps[i]!==null);
    });
    $('refill').disabled=caps.every(cap=>cap===null);
    paint();
  }
  function fitBoard() {
    if(!current)return;
    const mat=$('mat'),style=getComputedStyle(mat);
    const mw=mat.clientWidth-parseFloat(style.paddingLeft)-parseFloat(style.paddingRight);
    const mh=mat.clientHeight-parseFloat(style.paddingTop)-parseFloat(style.paddingBottom);
    const ratio=showOriginal?current.w/current.h:cols/rows;
    let w=Math.min(mw,mh*ratio),h=w/ratio;
    if(zoom){w*=2;h*=2;}
    const el=$(showOriginal?'original':'artboard');
    el.style.width=w+'px';el.style.height=h+'px';
  }
  function paint() {
    if(!result)return;
    for(const m of ['mosaic','chart','changes']) $('mode-'+m).setAttribute('aria-pressed',String(!showOriginal && m===mode));
    $('original-toggle').setAttribute('aria-pressed',String(showOriginal));
    $('zoom').setAttribute('aria-pressed',String(zoom));
    $('mat').classList.toggle('enlarged',zoom);
    $('original').hidden=!showOriginal;$('artboard').hidden=showOriginal;
    if(!showOriginal) $('artboard').innerHTML=TileDraw.svg(cols,rows,result,palette,{mode,highlight:selected,prefix:'desk'});
    $('artboard').setAttribute('aria-label',current.name+'，'+cols+' 列 '+rows+' 行，换色 '+result.reassigned+' 格，缺砖 '+result.missing+' 格');
    palette.forEach((p,i)=>{
      const row=$('stock-body').rows[i];
      row.classList.toggle('selected',selected===i);
      row.querySelector('button').setAttribute('aria-pressed',String(selected===i));
    });
    $('change-legend').hidden=showOriginal || mode!=='changes';
    const notes={mosaic:'每块色砖对应一格，砖缝与釉面纹理仅作效果预览。',
      chart:'字母对应库存表色号，每五格一条粗线，× 表示缺砖。',
      changes:'点选方格，可查原配色与替代色。原配色按相同尺寸、不限库存计算。'};
    $('view-note').textContent=showOriginal?'原图对照 · 再点一次回到配砖结果。':
      selected!==null && mode!=='changes'?'已定位 '+palette[selected].code+' · '+palette[selected].name+'，共 '+result.used[selected]+' 格。再次点色名取消。':notes[mode];
    if(inspected!==null && !showOriginal) displayCell();
    fitBoard();
  }
  function displayCell(){
    const box=$('artboard');
    box.querySelector('.cell-marker')?.remove();
    const x=inspected%cols,y=Math.floor(inspected/cols);
    const marker=document.createElement('i');marker.className='cell-marker';marker.setAttribute('aria-hidden','true');
    Object.assign(marker.style,{left:(100*x/cols)+'%',top:(100*y/rows)+'%',width:(100/cols)+'%',height:(100/rows)+'%'});
    box.append(marker);
    const describe=i=>i<0?'缺砖留空':palette[i].code+' '+palette[i].name;
    const a=result.base[inspected],b=result.cells[inspected];
    $('view-note').textContent='第 '+(y+1)+' 行 · 第 '+(x+1)+' 列　'+describe(a)+(a===b?'（保留原配色）':' → '+describe(b));
  }
  $('artboard').onclick=e=>{
    if(!result)return;
    const r=$('artboard').getBoundingClientRect();
    const x=Math.max(0,Math.min(cols-1,Math.floor((e.clientX-r.left)*cols/r.width)));
    const y=Math.max(0,Math.min(rows-1,Math.floor((e.clientY-r.top)*rows/r.height)));
    inspected=y*cols+x;displayCell();
  };
  $('artboard').onkeydown=e=>{
    if(!result)return;
    if(e.key==='Escape'){inspected=null;paint();return;}
    const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
    if(!d)return;e.preventDefault();
    let x=0,y=0;
    if(inspected!==null){x=Math.max(0,Math.min(cols-1,inspected%cols+d[0]));y=Math.max(0,Math.min(rows-1,Math.floor(inspected/cols)+d[1]));}
    inspected=y*cols+x;displayCell();
  };
  async function choose(url,name,id=null,uploaded=false) {
    const ticket=++loadId;$('artboard').setAttribute('aria-busy','true');
    try {
      const img=await decode(url);
      if(ticket!==loadId)return;
      if(!img.naturalWidth || !img.naturalHeight || Math.max(img.naturalWidth,img.naturalHeight)>16384 || img.naturalWidth*img.naturalHeight>24_000_000) throw new Error('请选择长边不超过 16384 像素、总计不超过 2400 万像素的图片。');
      const next=raster(img);
      const edge=Number($('grid-size').value);
      const geometry=Tessera.gridSize(next.sourceWidth,next.sourceHeight,edge);
      next.samples.set(edge,averageTiles(next,geometry.cols,geometry.rows));
      current={...next,name,id};
      $('pattern-name').textContent=name;$('pattern-name').title=name;
      $('original').src=next.preview;
      $('custom-name').hidden=!uploaded;$('custom-name').textContent=uploaded?'已导入 · '+name:'';
      document.querySelectorAll('[data-sample]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.sample===id)));
      selected=null;zoom=false;showOriginal=false;sampleCells();
    } catch(e){if(ticket===loadId)notify(e.message||'未能载入图片，当前图样已保留。');}
    finally {if(uploaded)URL.revokeObjectURL(url);if(ticket===loadId)$('artboard').setAttribute('aria-busy','false');}
  }
  Object.entries(Samples.names).forEach(([id,name])=>{
    const uri='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(Samples.source(id));
    sampleUrls[id]=uri;
    const btn=document.createElement('button');btn.className='sample';btn.dataset.sample=id;
    const img=document.createElement('img');img.alt='';img.src=uri;btn.append(img,document.createTextNode(name));
    btn.onclick=()=>choose(uri,name,id);$('sample-list').append(btn);
  });
  palette.forEach((color,i)=>{
    const row=$('stock-body').insertRow();
    const cell=row.insertCell(),used=row.insertCell(),stock=row.insertCell();
    const btn=document.createElement('button');btn.className='color-button';btn.dataset.pick=i;
    btn.title='定位或取消定位 '+color.name;btn.setAttribute('aria-label','定位 '+color.code+' '+color.name);
    const chip=document.createElement('span');chip.className='swatch';chip.textContent=color.code;chip.style.backgroundColor=color.hex;chip.style.setProperty('--swatch-ink',[4,5,7,8,9].includes(i)?'#fffef6':'#223122');
    btn.append(chip,document.createTextNode(color.name));cell.append(btn);
    btn.onclick=()=>{inspected=null;selected=selected===i?null:i;showOriginal=false;if(mode==='changes')mode='mosaic';paint();};
    used.dataset.used=i;used.textContent='0';
    const input=document.createElement('input');input.type='number';input.min='0';input.max='9999';input.step='1';input.inputMode='numeric';input.placeholder='不限';input.dataset.cap=i;input.setAttribute('aria-label',color.code+' '+color.name+'库存上限');
    input.addEventListener('input',()=>{
      const raw=input.value;
      if(input.validity.badInput || (raw!==''&&!/^\d{1,4}$/.test(raw))) {input.setCustomValidity('请输入 0 至 9999 的整数');return;}
      input.setCustomValidity('');caps[i]=raw===''?null:Number(raw);
      if(rgb)allocate();
    });
    input.addEventListener('blur',()=>{if(!input.validity.valid){input.value=caps[i]===null?'':caps[i];input.setCustomValidity('');notify('库存请输入 0 至 9999 的整数，留空表示不限。');}});
    stock.append(input);
  });
  function reflectCaps(){caps.forEach((n,i)=>{const input=$('stock-body').rows[i].querySelector('input');input.setCustomValidity('');input.value=n===null?'':n;});allocate();}
  $('limit-demo').onclick=()=>{
    if(!result)return;
    const best=result.used.indexOf(Math.max(...result.used));
    if(!result.used[best]){notify('当前没有可用色砖。可先恢复不限库存。');return;}
    caps[best]=Math.floor(result.used[best]/2);
    mode='changes';showOriginal=false;selected=null;inspected=null;reflectCaps();
    notify('已将 '+palette[best].name+' 的上限设为 '+caps[best]+' 块。');
  };
  $('see-changes').onclick=()=>{mode='changes';showOriginal=false;selected=null;inspected=null;paint();$('mat').scrollIntoView({block:'center'});};
  $('refill').onclick=()=>{caps.fill(null);selected=null;reflectCaps();};
  $('grid-size').onchange=()=>{if(current)sampleCells();};
  for(const m of ['mosaic','chart','changes']) $('mode-'+m).onclick=()=>{mode=m;showOriginal=false;selected=null;inspected=null;paint();};
  $('original-toggle').onclick=()=>{showOriginal=!showOriginal;paint();};
  $('zoom').onclick=()=>{zoom=!zoom;paint();if(!zoom)$('mat').scrollTo(0,0);};
  $('upload').onclick=()=>$('source-file').click();
  $('source-file').onchange=e=>{
    const file=e.target.files[0];e.target.value='';if(!file)return;
    if(!['image/png','image/jpeg','image/webp'].includes(file.type)){notify('请选择 PNG、JPEG 或 WebP 图片，当前图样已保留。');return;}
    if(file.size>16*1024*1024){notify('图片上限为 16 MB，当前图样已保留。');return;}
    const name=Array.from(file.name.replace(/\.[^.]+$/,'')).slice(0,32).join('')||'自选图样';
    choose(URL.createObjectURL(file),name,null,true);
  };
  function download(content,type,ending) {
    const url=URL.createObjectURL(new Blob([content],{type}));
    const a=document.createElement('a');a.href=url;a.download=current.name.replace(/[\\/:*?"<>|]/g,'_')+'-'+cols+'x'+rows+ending;
    document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1500);
  }
  function exportPlan(format) {
    if (!result) return;
    const id = TileDraw.planId(cols, rows, result, palette, caps);
    if (format === 'csv') {
      download(TileDraw.csv(result, palette, caps, id), 'text/csv;charset=utf-8', '-' + id + '-用料.csv');
    } else {
      const svg = TileDraw.svg(cols, rows, result, palette, {mode:'chart', prefix:'export', planId:id});
      download(svg, 'image/svg+xml;charset=utf-8', '-' + id + '-编号.svg');
    }
  }
  $('csv').onclick = () => exportPlan('csv');
  $('svg-download').onclick = () => exportPlan('svg');
  function preparePrint(){
    if(!result)return;
    const root=$('printout');
    root.innerHTML='<div class="print-heading"><h1></h1><span>嵌色账簿 · TESSERA LEDGER</span></div><div class="print-body">'+
      TileDraw.svg(cols,rows,result,palette,{mode:'chart',prefix:'print'})+
      '<div><table><thead><tr><th>色号与釉色</th><th>用量</th><th>上限</th></tr></thead><tbody></tbody></table></div></div><p class="print-note"></p>';
    root.querySelector('h1').textContent=current.name+' · 配砖施工图';
    const tbody=root.querySelector('tbody');
    palette.forEach((p,i)=>{const row=tbody.insertRow();const name=row.insertCell();const chip=document.createElement('b');chip.className='print-chip';chip.style.backgroundColor=p.hex;name.append(chip,document.createTextNode(p.code+' '+p.name));row.insertCell().textContent=result.used[i];row.insertCell().textContent=caps[i]===null?'不限':caps[i];});
    root.querySelector('.print-note').textContent=cols+' 列 × '+rows+' 行  ·  共 '+cols*rows+' 格  ·  换色 '+result.reassigned+' 格  ·  缺砖 '+result.missing+' 格。字母对应色号，每五格加粗，× 留空。';
  }
  $('print').onclick=()=>{if(result){preparePrint();window.print();}};
  window.addEventListener('beforeprint',preparePrint);
  $('help').onclick=()=>$('manual').showModal();
  $('close-help').onclick=()=>$('manual').close();
  window.addEventListener('resize', fitBoard);
  choose(sampleUrls.luna,Samples.names.luna,'luna');
})();
