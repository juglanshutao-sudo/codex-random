(() => {
  'use strict';
  const {W,H,N,dyes,samples,wrap,sample,decompose,simulate,brush,encode,decode,proof}=Wax;
  const $=id=>document.getElementById(id);
  const hex=s=>[1,3,5].map(i=>parseInt(s.slice(i,i+2),16));
  const pigments=dyes.map(d=>hex(d[2]));
  const maskInk=hex('#382635'), maskPaper=hex('#f5e5ca');
  let target=sample(0), specimen=0, turn=0, color=2, mode='edit', step=0, dirty=false;
  let hist=[], plan=null, rounds=null, baked=null, renderPending=false, toastTimer;
  let lastPoint=null, snapshot=null, changed=false, pendingSample=null, keyboard=false;
  let cursor={u:.5,v:.5}, pointer=null, eggGeometry=null;
  const egg=$('egg'), chart=$('map'), ec=egg.getContext('2d'), mc=chart.getContext('2d');
  chart.width=W;chart.height=H;
  function tell(msg) { $('status').textContent=msg;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('status').textContent='',3500); }
  function load(data) {
    const parsed=decode(data);
    target=parsed.target; specimen=parsed.specimen; turn=parsed.turn; color=2;
    dirty=false;hist=[];refreshPattern();
  }
  function remember() {
    try{localStorage.setItem('wax-ova-draft',JSON.stringify(encode(target,specimen,turn)));}catch(e){tell('浏览器未能保存草稿，可用「保存色稿」下载。');}
  }
  function download(content,type,name) {
    const url=URL.createObjectURL(new Blob([content],{type}));
    const a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(url),1500);
  }
  function histPush(old) {hist.push(old);if(hist.length>24)hist.shift();$('undo').disabled=!hist.length;}
  function scan() {plan=decompose(target);rounds=simulate(plan.masks);}
  function chooseMode(m) {
    if(pointer!==null)endStroke();
    mode=m;
    if(m==='layer')scan();
    $('editPane').hidden=m!=='edit';$('layerPane').hidden=m!=='layer';
    $('edit').setAttribute('aria-pressed',m==='edit');$('layers').setAttribute('aria-pressed',m==='layer');
    refreshLabels();queueRender();
  }
  function refreshLabels() {
    $('specNo').textContent='SPECIMEN  '+String(specimen+1).padStart(2,'0')+'  /  04';
    $('title').textContent=samples[specimen][0];$('latin').textContent=samples[specimen][1];
    $('sample').value=specimen;$('turn').value=turn;$('turnval').value=turn+'°';
    $('azimuth').textContent='λ  '+String(turn).padStart(3,'0')+'°';
    $('undo').disabled=!hist.length;
    if(mode==='edit'){
      $('surfaceTag').textContent='终稿预览';$('plateTitle').textContent='平展色稿';
      Array.from($('colors').children).forEach((b,i)=>b.setAttribute('aria-pressed',color===i));
      return;
    }
    const final=step===4, view=$('filter').value;
    const title=final?'揭蜡验色':('留'+dyes[step][0]+' · 浸'+dyes[step+1][0]);
    $('stepTitle').textContent=title;$('stageNum').textContent='PASS 0'+(step+1)+' / 05';
    $('stepHint').textContent=final?'从裸壳依次加蜡、浸染，再与原始色稿逐格核对。':'先用蜡封住此刻的壳色，再把未封区域浸入下一色。';
    $('filterLabel').hidden=final;$('prev').disabled=step===0;
    $('next').textContent=final?'返回绘制终稿 ↗':step===3?'揭蜡并核对 →':'下一道工序 →';
    Array.from($('steps').children).forEach((b,i)=>b.setAttribute('aria-pressed',i===step));
    const seen=final?'揭蜡终色':$('filter').selectedOptions[0].textContent;
    $('surfaceTag').textContent=seen;$('plateTitle').textContent='平展图 · '+seen;
    const metric=$('metric');metric.replaceChildren();
    const value=document.createElement('b'), more=document.createElement('small');
    if(final){
      const matches=rounds[3].shell.reduce((s,c,i)=>s+(c===target[i]),0);
      value.textContent=(100*matches/N).toFixed(2)+'%';metric.append(value,' 色格吻合');
      more.textContent=matches.toLocaleString()+' / '+N.toLocaleString()+' 格与终稿一致';
    }else{
      const n=plan.counts[step],covered=plan.counts.slice(0,step+1).reduce((a,b)=>a+b,0);
      const open=N-covered;
      const measures={new:[n,' 格新增蜡'],all:[covered,' 格累计保护'],bath:[open,' 格接受浸染']};
      value.textContent=measures[view][0].toLocaleString();metric.append(value,measures[view][1]);
      more.textContent=(n?'':'本轮无需添蜡。')+'本轮新增 '+n.toLocaleString()+' 格 · 累计已封 '+covered.toLocaleString()+' 格 · 未封 '+open.toLocaleString()+' 格';
    }
    metric.append(more);
  }
  function refreshPattern() {step=0;plan=null;rounds=null;chooseMode('edit');}
  function setSpecimen(n) {
    specimen=n;target=sample(n);turn=0;hist=[];dirty=false;refreshPattern();remember();tell('已载入「'+samples[n][0]+'」');
  }
  function surfacePoint(nx,ny) {
    if(Math.abs(ny)>=1)return null;
    const radial=Math.sqrt(1-ny*ny)*(1+.145*ny), ax=nx/radial;
    if(Math.abs(ax)>=1)return null;
    return {u:wrap(turn/360+Math.asin(ax)/(2*Math.PI)),v:Math.acos(-ny)/Math.PI};
  }
  function render() {
    renderPending=false;
    const rect=egg.getBoundingClientRect(),dpr=Math.min(devicePixelRatio||1,1.6);
    const cw=Math.max(1,Math.round(rect.width*dpr)),ch=Math.max(1,Math.round(rect.height*dpr));
    if(egg.width!==cw||egg.height!==ch){egg.width=cw;egg.height=ch;}
    const cy=ch*.493,h=Math.min(ch*.410,cw*.59),w=h*.715,cx=cw*.5;
    eggGeometry={cx,cy,h,w};
    // Cache the shell map, normals and antialiased coverage until the viewport changes.
    if(!baked || baked.cw!==cw||baked.ch!==ch){
      const sw=Math.ceil(2*w*1.04)+4,sh=Math.ceil(2*h)+4,left=Math.floor(cx-sw/2),top=Math.floor(cy-sh/2);
      const count=sw*sh, longitude=new Float32Array(count),row=new Int32Array(count),shade=new Float32Array(count),alpha=new Uint8ClampedArray(count);
      for(let j=0;j<sh;j++){
        const ny=(top+j+.5-cy)/h;
        if(Math.abs(ny)>=1)continue;
        const circle=Math.sqrt(1-ny*ny),rad=circle*(1+.145*ny),v=Math.acos(-ny)/Math.PI;
        for(let i=0;i<sw;i++){
          const x=(left+i+.5-cx)/w, ax=x/rad;if(Math.abs(ax)>=1)continue;
          const k=j*sw+i, az=Math.sqrt(1-ax*ax);
          longitude[k]=Math.asin(ax)/(Math.PI*2);row[k]=Math.min(H-1,Math.floor(v*H))*W;
          const nz=az*circle, light=Math.max(-.75,-.48*ax*circle-.42*ny+.68*nz);
          const grain=(((i*37+j*51)^(i*j*7))&31)/900;
          shade[k]=.60+.44*light+.055*nz*nz+grain;
          alpha[k]=255*Math.min(1,(rad-Math.abs(x))*w,(1-Math.abs(ny))*h);
        }
      }
      const sprite=document.createElement('canvas');sprite.width=sw;sprite.height=sh;
      baked={cw,ch,sw,sh,left,top,longitude,row,shade,alpha,sprite,buf:new ImageData(sw,sh)};
    }
    const {sw,sh,left,top,longitude,row,shade,alpha,sprite,buf}=baked;
    ec.clearRect(0,0,cw,ch);
    ec.save();ec.translate(cx,cy+h*1.045);ec.scale(w*.92,h*.072);
    const shadow=ec.createRadialGradient(0,0,0,0,0,1);shadow.addColorStop(0,'rgba(60,29,34,.33)');shadow.addColorStop(1,'rgba(70,28,35,0)');
    ec.fillStyle=shadow;ec.fillRect(-1,-1,2,2);ec.restore();
    const rotate=turn/360, data=buf.data;
    // Resolve the selected display to a lookup table once for both canvases.
    let indices=target,colors=pigments;
    if(mode!=='edit'){
      const filter=$('filter').value;
      if(step===4||filter==='bath')indices=rounds[Math.min(step,3)].shell;
      else {indices=filter==='new'?plan.masks[step]:rounds[step].sealed;colors=[maskPaper,maskInk];}
    }
    for(let k=0;k<sw*sh;k++){
      if(!alpha[k])continue;
      const c=colors[indices[row[k]+Math.floor(wrap(longitude[k]+rotate)*W)]],s=shade[k],i=k*4;
      data[i]=c[0]*s+4;data[i+1]=c[1]*s+2;data[i+2]=c[2]*s+2;data[i+3]=alpha[k];
    }
    sprite.getContext('2d').putImageData(buf,0,0);ec.drawImage(sprite,left,top);
    const flat=mc.createImageData(W,H), pixels=flat.data;
    for(let k=0;k<N;k++){const c=colors[indices[k]],i=4*k;pixels[i]=c[0];pixels[i+1]=c[1];pixels[i+2]=c[2];pixels[i+3]=255;}
    mc.putImageData(flat,0,0);
    if(keyboard && mode==='edit'){
      mc.save();mc.strokeStyle='white';mc.lineWidth=2;mc.setLineDash([2,2]);mc.strokeRect(cursor.u*W-4,cursor.v*H-4,8,8);mc.restore();
    }
  }
  function queueRender() {if(!renderPending){renderPending=true;requestAnimationFrame(render);}}
  function coords(el,e) {
    const b=el.getBoundingClientRect(),x=(e.clientX-b.left)/b.width,y=(e.clientY-b.top)/b.height;
    if(el===chart)return x>=0&&x<=1&&y>=0&&y<=1?{u:wrap(x),v:Math.max(0,Math.min(1,y))}:null;
    if(!eggGeometry)return null;
    const {cx,cy,h,w}=eggGeometry;
    return surfacePoint((x*egg.width-cx)/w,(y*egg.height-cy)/h);
  }
  function paint(pos) {
    if(!pos){lastPoint=null;return;}
    const r=+$('size').value;
    let dx=lastPoint?pos.u-lastPoint.u:0;
    if(dx>.5)dx--;if(dx<-.5)dx++;
    const dy=lastPoint?pos.v-lastPoint.v:0;
    const n=Math.max(1,Math.ceil(Math.hypot(dx*W,dy*H)/r)),origin=lastPoint||pos;
    for(let i=1;i<=n;i++)if(brush(target,origin.u+dx*i/n,origin.v+dy*i/n,r,color))changed=true;
    lastPoint=pos;queueRender();
  }
  function endStroke() {
    if(changed){histPush(snapshot);dirty=true;plan=null;rounds=null;remember();}
    snapshot=null;lastPoint=null;changed=false;pointer=null;
  }
  for(const el of [egg,chart]){
    el.addEventListener('pointerdown',e=>{
      if(mode!=='edit'||pointer!==null||e.button!==0)return;
      const pos=coords(el,e);if(!pos)return;
      e.preventDefault();keyboard=false;pointer=e.pointerId;snapshot=target.slice();changed=false;lastPoint=null;
      el.setPointerCapture(e.pointerId);paint(pos);
    });
    el.addEventListener('pointermove',e=>{if(pointer===e.pointerId)paint(coords(el,e));});
    for(const name of ['pointerup','lostpointercapture','pointercancel'])el.addEventListener(name,e=>{if(pointer===e.pointerId)endStroke();});
  }
  chart.addEventListener('keydown',e=>{
    if(mode!=='edit'||pointer!==null)return;
    const d=e.shiftKey?8:1;
    if(e.key==='ArrowLeft')cursor.u=wrap(cursor.u-d/W);
    else if(e.key==='ArrowRight')cursor.u=wrap(cursor.u+d/W);
    else if(e.key==='ArrowUp')cursor.v=Math.max(.5/H,cursor.v-d/H);
    else if(e.key==='ArrowDown')cursor.v=Math.min(1-.5/H,cursor.v+d/H);
    else if(e.key===' '){const old=target.slice();if(brush(target,cursor.u,cursor.v,+$('size').value,color)){histPush(old);dirty=true;remember();}}
    else return;
    e.preventDefault();keyboard=true;queueRender();
  });
  chart.onblur=()=>{keyboard=false;queueRender();};
  samples.forEach(([name,latin],i)=>$('sample').add(new Option(name,i)));
  dyes.forEach(([name,en,hex,symbol],i)=>{
    const b=document.createElement('button');b.className='dye';
    b.innerHTML='<span class="swatch" style="background:'+hex+';color:'+(i>1?'#fff0d8':'#3b2b32')+'">'+symbol+'</span><span>'+name+'</span><small>'+en+'</small><em>0'+(i+1)+'</em>';
    b.setAttribute('aria-label','以'+name+'绘制');b.onclick=()=>{color=i;refreshLabels();};$('colors').append(b);
    const s=document.createElement('button');s.textContent=i===4?'✓':'0'+(i+1);s.setAttribute('aria-label',i===4?'揭蜡验色':'第 '+(i+1)+' 道工序');s.style.setProperty('--dye',hex);s.onclick=()=>{step=i;refreshLabels();queueRender();};$('steps').append(s);
  });
  $('sample').onchange=e=>{
    const n=+e.target.value;
    if(dirty){pendingSample=n;e.target.value=specimen;$('confirmSample').showModal();}
    else setSpecimen(n);
  };
  $('keep').onclick=()=>$('confirmSample').close();
  $('replace').onclick=()=>{$('confirmSample').close();setSpecimen(pendingSample);};
  $('turn').oninput=e=>{turn=+e.target.value;refreshLabels();queueRender();};$('turn').onchange=remember;
  $('undo').onclick=()=>{if(!hist.length)return;target=hist.pop();dirty=true;remember();refreshLabels();queueRender();};
  $('edit').onclick=()=>chooseMode('edit');$('layers').onclick=()=>chooseMode('layer');
  $('derive').onclick=()=>{step=0;chooseMode('layer');};
  $('prev').onclick=()=>{step=Math.max(0,step-1);refreshLabels();queueRender();};
  $('next').onclick=()=>{if(step===4){chooseMode('edit');return;}step++;refreshLabels();queueRender();};
  $('filter').onchange=()=>{refreshLabels();queueRender();};
  $('save').onclick=()=>{download(JSON.stringify(encode(target,specimen,turn)),'application/json','wax-ova-'+(specimen+1)+'.json');dirty=false;remember();tell('已导出可重新打开的色稿');};
  $('open').onclick=()=>$('file').click();
  $('file').onchange=async e=>{
    const f=e.target.files[0];if(!f)return;
    try{if(f.size>300000)throw Error('文件过大');load(JSON.parse(await f.text()));remember();tell('已打开色稿');}
    catch(err){tell('无法打开文件，当前色稿已保留。');}
    e.target.value='';
  };
  for(let k=0;k<4;k++)$('printLayer').add(new Option('第 '+(k+1)+' 层 · '+dyes[k][0],k));
  function printSummary(){
    const layer=+$('printLayer').value, width=$('printWidth');
    const scope=layer<0?'四层总览':'第 '+(layer+1)+' 层';
    $('printSummary').textContent=scope+' · '+(width.validity.valid?width.value+' mm':'请检查版宽');
    $('printHelp').textContent=(layer<0?'四层同页，版宽 48–128 毫米。':'单层居中，版宽 48–240 毫米。同宽各层可叠合。')+'按 100% 打印后量取页底标尺。';
  }
  $('printLayer').onchange=()=>{
    const width=$('printWidth'),max=+$('printLayer').value<0?128:240;
    width.max=max;if(width.valueAsNumber>max)width.value=max;printSummary();
  };
  $('printWidth').oninput=printSummary;
  $('export').onclick=()=>{
    const width=$('printWidth'),layer=+$('printLayer').value;
    if(!width.validity.valid){
      width.closest('details').open=true;width.reportValidity();width.focus();return;
    }
    const {masks}=decompose(target);
    const suffix=layer<0?'registration':'pass-'+(layer+1);
    download(proof(masks,specimen,layer,width.valueAsNumber),'image/svg+xml','wax-ova-'+suffix+'.svg');
    tell('已导出 '+(layer<0?'四层总览':'第 '+(layer+1)+' 层印样')+' · 版宽 '+width.value+' 毫米');
  };
  try{const recent=localStorage.getItem('wax-ova-draft');if(recent){load(JSON.parse(recent));dirty=true;}else refreshPattern();}
  catch(e){refreshPattern();tell('草稿无法读取，已显示原创样板。');}
  new ResizeObserver(queueRender).observe(egg);
})();
