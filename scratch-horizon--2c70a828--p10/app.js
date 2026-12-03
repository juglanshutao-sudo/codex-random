"use strict";
const $=id=>document.getElementById(id),canvas=$('canvas'),renderer=new PlateRenderer(canvas);
const layerNames=['远景','中景','近景'],swatches=['#abd6bc','#f8d089','#d5a56e'];
const hints={sweep:'在刻片上左右拖动，或用方向键扫光。',draw:'点击或拖动，在当前图层留下亮点。方向键定位，回车落笔。',erase:'在当前图层的亮点上点击或拖动擦除。方向键定位，回车擦除。'};
const viewNames={combined:'复合观察',light:'高光观察',grooves:'刻痕观察'};
const key='scratch-horizon:document:1';
const narrow=matchMedia('(max-width:760px)');
function placeWorkbench(){
  $(narrow.matches?'mobileWorkbench':'desktopWorkbench').append($('workbench'));
}
placeWorkbench();narrow.addEventListener('change',placeWorkbench);
let scene=Scenes.lighthouse(),selected=1,tool='sweep',undoStack=[],redoStack=[],playing=false;
let raf=0,drag=null,cursor=null,depthBefore=null;
try{const saved=localStorage.getItem(key);if(saved)scene=Optics.validate(JSON.parse(saved))}catch{$('status').textContent='本地副本读取失败，已打开灯塔底稿。'}
const copy=s=>JSON.parse(JSON.stringify(s)), count=()=>scene.layers.reduce((n,l)=>n+l.points.length,0);
const deg=v=>(v<0?'−':v>0?'+':'')+Math.abs(v).toFixed(Math.abs(v*10)%10?1:0)+'°';
function say(msg){$('status').textContent=msg;}
function persist(){
  try{localStorage.setItem(key,JSON.stringify(scene));}
  catch{say('浏览器未能写入本地副本，请用“保存作品”下载文件。');}
}
function remember(before){
  undoStack.push(before);if(undoStack.length>16)undoStack.shift();redoStack=[];
}
function draw(){renderer.draw(scene,cursor);}
function refresh(invalidate=true){
  if(invalidate)renderer.cacheValid=false;
  $('title').textContent=scene.title;
  $('guide').textContent=scene.title==='一苇渡月'?'在 0° 对齐月心、桅杆与倒影，再扫光看它们分离。':'左右拖动刻片，观察三层光景的视差。';$('total').textContent=count().toLocaleString('en-US');
  $('layers').replaceChildren(...scene.layers.map((l,i)=>{
    const b=document.createElement('button');b.className='layer';b.dataset.layer=i;
    b.setAttribute('aria-pressed',String(i===selected));
    b.innerHTML='<span class="swatch"><i></i></span><strong>'+layerNames[i]+'</strong><span class="layer-radius">'+l.radius+' u</span>';
    b.style.setProperty('--sw',swatches[i]);return b;
  }));
  const layer=scene.layers[selected],range=Optics.DEPTHS[selected];
  $('depth').min=range[0];$('depth').max=range[1];$('depth').value=layer.radius;$('depthLabel').textContent=layer.radius+' u';
  for(const b of $('views').children)b.setAttribute('aria-pressed',String(scene.view===b.dataset.view));
  for(const b of $('tools').children)b.setAttribute('aria-pressed',String(tool===b.dataset.tool));
  $('quickLayer').value=String(selected);
  $('plateMode').textContent=viewNames[scene.view]+(tool==='sweep'?'':' · '+layerNames[selected]);
  const grooveHints={draw:'在触点居中添加圆弧。方向键定位，回车落笔。',erase:'沿可见刻痕擦除，单击移除当前层中最近的一道弧。'};
  $('hint').textContent=scene.view==='grooves'&&tool!=='sweep'?grooveHints[tool]:hints[tool];
  canvas.style.cursor=tool==='sweep'?'ew-resize':'crosshair';
  $('sequence').replaceChildren(...scene.sequence.map((v,i)=>{
    const cell=document.createElement('span');cell.className='keyframe';
    const go=document.createElement('button');go.dataset.go=i;go.textContent=deg(v);go.setAttribute('aria-label','定位第 '+(i+1)+' 个相位 '+deg(v));
    const remove=document.createElement('button');remove.dataset.remove=i;remove.textContent='×';remove.disabled=scene.sequence.length<=2;
    remove.setAttribute('aria-label','移除第 '+(i+1)+' 个相位');cell.append(go,remove);return cell;
  }));
  $('undo').disabled=!undoStack.length;$('redo').disabled=!redoStack.length;$('append').disabled=scene.sequence.length>=24;
  angleSync();draw();
}
function angleSync(){
  $('angle').value=scene.angle;$('angleText').textContent=deg(scene.angle);$('plateAngle').textContent=deg(scene.angle);
}
function setAngle(v){scene.angle=Math.round(10*Optics.clamp(v,-Optics.LIMIT,Optics.LIMIT))/10;angleSync();draw();}
function stop(){
  if(!playing)return;playing=false;cancelAnimationFrame(raf);
  $('play').innerHTML='<span aria-hidden="true">▶</span>';$('play').setAttribute('aria-label','播放角度序列');persist();
}
function play(){
  if(playing){stop();return;}
  playing=true;cursor=null;$('play').innerHTML='<span aria-hidden="true">Ⅱ</span>';$('play').setAttribute('aria-label','暂停角度序列');
  const seq=scene.sequence.concat(scene.sequence.slice(1,-1).reverse()),start=performance.now(),duration=1500;
  function frame(now){
    if(!playing)return;
    const step=(now-start)/duration,i=Math.floor(step)%seq.length,t=step-Math.floor(step);
    const eased=(1-Math.cos(t*Math.PI))/2;
    setAngle(seq[i]*(1-eased)+seq[(i+1)%seq.length]*eased);raf=requestAnimationFrame(frame);
  }
  raf=requestAnimationFrame(frame);
}
function history(from,to){
  if(!from.length)return;stop();to.push(copy(scene));scene=from.pop();cursor=null;refresh();persist();
}
function update(fn){stop();const before=copy(scene);fn();remember(before);refresh();persist();}
function setTool(t){stop();tool=t;cursor=null;refresh(false);}
$('play').onclick=play;$('angle').oninput=e=>{stop();setAngle(+e.target.value);persist();};
$('quickLayer').onchange=e=>{selected=Number(e.target.value);refresh(false);};
$('layers').onclick=e=>{const b=e.target.closest('[data-layer]');if(b){selected=+b.dataset.layer;refresh(false);$('layers').children[selected].focus();}};
$('views').onclick=e=>{const v=e.target.dataset.view;if(v&&v!==scene.view)update(()=>scene.view=v);};
$('tools').onclick=e=>{const t=e.target.closest('[data-tool]');if(t)setTool(t.dataset.tool);};
$('depth').oninput=e=>{stop();if(!depthBefore)depthBefore=copy(scene);scene.layers[selected].radius=+e.target.value;renderer.cacheValid=false;$('depthLabel').textContent=e.target.value+' u';draw();};
$('depth').onchange=()=>{if(depthBefore){remember(depthBefore);depthBefore=null;refresh();persist();}};
$('undo').onclick=()=>history(undoStack,redoStack);$('redo').onclick=()=>history(redoStack,undoStack);
$('sequence').onclick=e=>{
  const b=e.target;if(b.dataset.go!==undefined){stop();setAngle(scene.sequence[+b.dataset.go]);persist();}
  if(b.dataset.remove!==undefined&&scene.sequence.length>2)update(()=>scene.sequence.splice(+b.dataset.remove,1));
};
$('append').onclick=()=>{if(scene.sequence.length<24)update(()=>scene.sequence.push(scene.angle));};
$('preset').onchange=e=>{
  if(e.target.value)update(()=>{scene=Scenes[e.target.value]();cursor=null;});e.target.value='';say('已打开底稿，可撤销返回原作品。');
};
function coords(e){const r=canvas.getBoundingClientRect();return [(e.clientX-r.left)/r.width*Optics.WIDTH,(e.clientY-r.top)/r.height*Optics.HEIGHT];}
function edit(x,y){
  const layer=scene.layers[selected],grooves=scene.view==='grooves';
  const shift=grooves?[0,0]:Optics.glint([0,0],layer.radius,scene.angle);
  const u=x-shift[0],v=y-shift[1];
  if(tool==='erase'){
    if(grooves){
      let nearest=-1,limit=Math.max(7,Math.min(18,5*Optics.WIDTH/canvas.clientWidth));
      layer.points.forEach((p,i)=>{
        const distance=Optics.arcDistance(x,y,p,layer.radius);
        if(distance<=limit){nearest=i;limit=distance;}
      });
      if(nearest<0)return false;
      layer.points.splice(nearest,1);return true;
    }
    const prev=layer.points.length;
    layer.points=layer.points.filter(p=>{
      const X=p[0]+shift[0],Y=p[1]+shift[1];
      return X<0||Y<0||X>Optics.WIDTH||Y>Optics.HEIGHT||Math.hypot(p[0]-u,p[1]-v)>12;
    });
    return prev!==layer.points.length;
  }
  if(u<0||u>Optics.WIDTH||v<0||v>Optics.HEIGHT){say('此相位的刻点落在板外，请向内移动或返回 0°。');return false;}
  if(count()>=9000){say('已达 9,000 刻点上限。');return false;}
  layer.points.push([+u.toFixed(2),+v.toFixed(2),1.15]);return true;
}
canvas.onpointerdown=e=>{
  if(drag||e.button!==0)return;stop();canvas.focus({preventScroll:true});canvas.setPointerCapture(e.pointerId);
  const [x,y]=coords(e);cursor=null;
  drag={id:e.pointerId,mode:tool,origin:x,angle:scene.angle,last:[x,y],before:tool==='sweep'?null:copy(scene),changed:false};
  if(tool!=='sweep'){drag.changed=edit(x,y);renderer.cacheValid=false;draw();}
};
canvas.onpointermove=e=>{
  if(!drag||drag.id!==e.pointerId)return;const [x,y]=coords(e);
  if(drag.mode==='sweep'){setAngle(drag.angle+(x-drag.origin)*.12);return;}
  const [px,py]=drag.last,dist=Math.hypot(x-px,y-py),steps=Math.floor(dist/5);
  if(!steps)return;
  for(let i=1;i<=steps;i++)drag.changed=edit(px+(x-px)*5*i/dist,py+(y-py)*5*i/dist)||drag.changed;
  drag.last=[px+(x-px)*5*steps/dist,py+(y-py)*5*steps/dist];renderer.cacheValid=false;draw();
};
function endDrag(e){
  if(!drag||drag.id!==e.pointerId)return;if(drag.changed)remember(drag.before);
  drag=null;refresh();persist();
}
canvas.onpointerup=endDrag;canvas.onpointercancel=endDrag;canvas.onlostpointercapture=endDrag;
canvas.onkeydown=e=>{
  if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Enter',' '].includes(e.key))return;
  e.preventDefault();
  if(tool==='sweep'&&(e.key===' '||e.key==='Enter')){if(!e.repeat)play();return;}
  stop();
  if(tool==='sweep'){
    setAngle(scene.angle+(['ArrowLeft','ArrowDown'].includes(e.key)?-1:1)*(e.shiftKey?5:1));persist();return;
  }
  if(!cursor)cursor=[500,295];
  if(e.key==='Enter'||e.key===' '){
    const before=copy(scene);if(edit(...cursor)){remember(before);refresh();persist();}return;
  }
  const axis=['ArrowLeft','ArrowRight'].includes(e.key)?0:1,dir=['ArrowLeft','ArrowUp'].includes(e.key)?-1:1;
  cursor[axis]=Optics.clamp(cursor[axis]+dir*(e.shiftKey?1:7),0,axis?590:1000);draw();
};
canvas.onblur=()=>{cursor=null;draw();};
function download(data,name){
  const url=URL.createObjectURL(data),a=document.createElement('a');a.href=url;a.download=name;
  a.click();setTimeout(()=>URL.revokeObjectURL(url),8000);
}
$('saveBtn').onclick=()=>{stop();download(new Blob([JSON.stringify(scene)],{type:'application/json'}),'scratch-horizon.json');say('已导出作品与重演序列。');};
$('svg').onclick=()=>{download(new Blob([Optics.engrave(scene)],{type:'image/svg+xml'}),'scratch-horizon.svg');say('已导出三层圆弧刻稿。');};
$('png').onclick=()=>{stop();renderer.draw(scene);canvas.toBlob(blob=>{if(blob)download(blob,'scratch-horizon.png');say(blob?'已导出当前光景。':'快照导出失败。');},'image/png');};
$('importBtn').onclick=()=>$('file').click();
$('file').onchange=async e=>{
  const f=e.target.files[0];if(!f)return;
  try{if(f.size>2000000)throw Error('文件超过 2 MB');const loaded=Optics.validate(JSON.parse(await f.text()));update(()=>{scene=loaded;cursor=null;});say('已载入作品与重演序列。');}
  catch(err){say('打开失败：'+(err instanceof SyntaxError?'文件不是有效 JSON':err.message)+'。原作品已保留。');}
  e.target.value='';
};
let currentProof=null;
$('proofOpen').onclick=()=>{
  stop();
  currentProof=makeProof(scene);
  $('proofTitle').textContent=scene.title;
  $('proofFrames').replaceChildren(...currentProof.frames.map((frame,i)=>{
    const figure=document.createElement('figure'),caption=document.createElement('figcaption');
    caption.textContent=['起点','中间','终点'][i]+'   '+phaseText(currentProof.angles[i]);
    frame.setAttribute('aria-label',scene.title+'，'+caption.textContent);
    figure.append(frame,caption);return figure;
  }));
  $('proofRows').replaceChildren(...currentProof.distances.map((dx,i)=>{
    const row=document.createElement('tr');
    [layerNames[i],scene.layers[i].radius+' u',travelText(dx)+' u',travelText(dx/4)+' mm'].forEach((v,j)=>{
      const cell=document.createElement(j?'td':'th');
      if(!j)cell.scope='row';cell.textContent=v;row.append(cell);
    });
    return row;
  }));
  $('proofDialog').showModal();$('proofDialog').scrollTop=0;
};
$('proofClose').onclick=()=>$('proofDialog').close();
$('proofDialog').onclose=()=>{currentProof=null;};
$('proofPNG').onclick=()=>{
  if(!currentProof)return;
  proofSheet(scene,currentProof).toBlob(blob=>{
    if(blob)download(blob,'scratch-horizon-phases.png');
    say(blob?'已导出三相光位样张。':'三相样张导出失败。');
  },'image/png');
};
$('proofCoupon').onclick=()=>{
  download(new Blob([couponSVG(scene.layers)],{type:'image/svg+xml'}),'scratch-horizon-coupon.svg');
  say('已导出试刻标定片。');
};
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
refresh();
