'use strict';
const {width:W,height:H,seam,split,threadRows,validate,bounded,noise,samples} = PaperTear;
const $=id=>document.getElementById(id);
const canvas=$('stage'), ctx=canvas.getContext('2d');
const edgeX=76, edgeY=32;
const story={
  departure:{no:'01',time:'06:12',name:'缆绳还在手里',word:'出发',english:'Departure',letter:'爹在跳板上松了手。船行出半个身位，麻绳的影子还牵在木桩上。第一封信，我在开船以前就封了口。',mark:'渡船'},
  missed:{no:'02',time:'15:17',name:'长凳替你等过',word:'失约',english:'The missed ferry',letter:'雨歇以后，檐下的钟走得尤其响。我把回信挪到长凳干的一头。港口最后一点红漆，从两根柱子之间开走。',mark:'长凳上的信'},
  home:{no:'03',time:'20:46',name:'把灯留给水上',word:'返航',english:'Homeward',letter:'多年后我认得这段水路，靠的已经不是山。有人把西窗的灯点得很早。我站在船窗里，数到第四盏才敢挥手。',mark:'灯塔'}
};
const storeKey='ferry-print-studio/1';
const fresh=(scene='departure')=>({format:'two-shores/1',scene,seed:2417,gap:0,finish:'fiber/3',anchors:[]});
let state=fresh(),paper=null,cut=null,halves=null,stroke=null,progress=1,frame=0;
let westPixels=0, fibers=[];
let ticket=0,warning='',liveImages=new Map();
const note=msg=>{$('status').textContent=msg;};
try {
  const saved=localStorage.getItem(storeKey);
  if (saved) state=validate(JSON.parse(saved));
} catch {warning='上次版谱未能读取，已放上新原纸。';}
function keep() {
  try {localStorage.setItem(storeKey,JSON.stringify(state));}
  catch {note('浏览器无法暂存。请下载版谱留存。');}
}
function layer() {
  const c=document.createElement('canvas');c.width=W;c.height=H;return c;
}
function readRaster(path) {
  return new Promise((resolve,reject)=>{
    const image=new Image();
    image.onload=()=>{
      const c=layer(),d=c.getContext('2d',{willReadFrequently:true});
      try {d.drawImage(image,0,0);resolve({c,pixels:d.getImageData(0,0,W,H).data});}
      catch {reject(new Error('请用项目的本地 HTTP 启动命令打开版画。'));}
    };
    image.onerror=()=>reject(new Error('原纸图像未加载。请检查 plates 目录后重开。'));
    image.src=path;
  });
}
function imageFor(scene) {
  if (!liveImages.has(scene)) {
    const prefix='plates/'+scene;
    const p=Promise.all([readRaster(prefix+'.png'),readRaster(prefix+'-subject.png')])
      .then(([plate,mask])=>{
        const subject=[];
        for(let y=0;y<H;y++) for(let x=0;x<W;x++) {
          if(mask.pixels[4*(y*W+x)]===255) subject.push(y*W+x);
        }
        return {...plate,subject};
      });
    liveImages.set(scene,p);
    p.catch(()=>liveImages.delete(scene));
  }
  return liveImages.get(scene);
}
async function loadScene(newState,message) {
  const id=++ticket;stop();stroke=null;state=newState;paper=null;halves=null;cut=null;
  ui();paint();note('正在取出原纸…');
  try {const img=await imageFor(state.scene);if(id!==ticket)return;paper=img;makeHalves();
    ui();paint();note((message || warning || (cut?'':'原纸就绪。'))+(cut?reading():''));warning='';keep();}
  catch (e) {if(id===ticket)note(e.message);}
}
function makeHalves() {
  cut=seam(state.anchors,state.seed);halves=null;
  fibers=cut?threadRows(cut,state.anchors,state.seed):[];
  westPixels=0;
  if(cut) for(const p of paper.subject) {if(p%W<cut[Math.floor(p/W)]) westPixels++;}
  if (cut) halves=split(paper.pixels,cut).map(pixels=>{
    const c=layer();c.getContext('2d').putImageData(new ImageData(pixels,W,H),0,0);return c;
  });
}
function ui() {
  const s=story[state.scene];
  document.querySelectorAll('[data-scene]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.scene===state.scene));
  $('finish').value=state.finish;
  $('chapter').textContent='PL. '+s.no+'　/　'+s.time;
  $('name').textContent=s.name;$('letter').textContent=s.letter;
  $('plate-label').textContent='图版 '+s.no+'　·　'+s.word+' / '+s.english;
  $('gap').value=state.gap;$('gap-value').value=state.gap+' px';$('seed').value=state.seed;
  for (const id of ['gap','replay','reset','poster','west','east']) $(id).disabled=!cut;
  for (const id of ['straight','bend','recipe','apply']) $(id).disabled=!paper;
}
function reading() {
  const s=story[state.scene];
  if (state.gap===0)return '两片合回原位，'+s.mark+'又完整了。';
  return westPixels===0?s.mark+'随右岸离开。':westPixels===paper.subject.length?s.mark+'留在左岸。':'这道裂口把'+s.mark+'分给了两岸。';
}
function stop() {cancelAnimationFrame(frame);frame=0;progress=1;}
function slit(c,rows,dx,count) {
  if (!count || !dx) return;
  c.save();c.beginPath();c.moveTo(edgeX+rows[0]-dx,edgeY);
  for(let y=0;y<count;y++)c.lineTo(edgeX+rows[y]-dx,edgeY+y);
  for(let y=count-1;y>=0;y--)c.lineTo(edgeX+rows[y]+dx,edgeY+y+1);
  c.closePath();c.clip();c.fillStyle='#345e62';c.fillRect(edgeX-dx,edgeY,W+2*dx,H);
  for(let i=0;i<390;i++) {
    const x=edgeX+noise(i,5,16)*W,y=edgeY+noise(i,6,2)*H;
    c.fillStyle=i%3?'#4d7372':'#a3ad91';c.fillRect(x,y,2+noise(i,8,15)*18,1);
  }
  c.restore();
}
function legacyRim(c,dx,other,count) {
    // Hairline pulp only on the exposed rim; archive portions preserve their exact original pixels.
    for(let y=0;y<count;y+=2) {
      const left=edgeX+cut[y]-dx, right=edgeX+cut[y]+other;
      const tuft=Math.min(state.gap/2,1+noise(y,8,state.seed)*4.2);
      c.strokeStyle=y%6?'#efe1bc':'#c3bf9e';c.lineWidth=.85;c.beginPath();
      c.moveTo(left-.5,edgeY+y);c.lineTo(left+tuft,edgeY+y-1.5);
      c.moveTo(right+.5,edgeY+y);c.lineTo(right-tuft*.64,edgeY+y+1.2);c.stroke();
    }
}
function exposedRim(c,leftShift,rightShift,count) {
  if(!count)return;
  c.save();
  c.beginPath();c.rect(0,edgeY,1152,count);c.clip();
  // Each face is rooted in its own paper edge. Fine strands split away from a denser pulp lip.
  for(const side of [1,-1]) {
    const start=edgeX+(side===1?-leftShift:rightShift);
    const room=state.gap*.44;
    c.fillStyle=side===1?'#d4bd93':'#dfcfaa';
    c.beginPath();
    for(let y=0;y<count;y++) c.lineTo(start+cut[y]-side*.55,edgeY+y);
    for(let y=count-1;y>=0;y--){
      const row=fibers[Math.max(0,y-1)];
      const lip=Math.min(room,row.depth*(side===1?1:.76));
      c.lineTo(start+cut[y]+side*lip,edgeY+y+1);
    }
    c.closePath();c.fill();
    for(const f of fibers) {
      if(f.y>=count)break;
      if(f.wisp<.28)continue;
      const x=start+cut[f.y],y=edgeY+f.y;
      const dx=Math.min(room,f.dx*(side===1?1:.78));
      const dy=f.dy*side*(side===1?1:.82);
      c.strokeStyle=f.wisp>.61?'#f3e4bc':'#cfb78f';
      c.lineWidth=.55+f.bundle*.45;
      c.beginPath();c.moveTo(x,y);
      c.quadraticCurveTo(x+side*dx*.58,y+dy*.35+f.curl,x+side*dx,y+dy);
      c.stroke();
    }
  }
  c.restore();
}
function render(c,amount,includeGuide=false) {
  const CW=1152,CH=664;
  c.fillStyle='#d5d9c9';c.fillRect(0,0,CW,CH);
  if(!paper)return;
  const dx=Math.floor(state.gap/2),other=state.gap-dx,count=Math.round(H*amount);
  const open=cut && state.gap && !stroke;
  if (!open) c.drawImage(paper.c,edgeX,edgeY);
  else {
    slit(c,cut,Math.max(dx,other),count);
    for(let side=0;side<2;side++) {
      if(count)c.drawImage(halves[side],0,0,W,count,edgeX+(side?other:-dx),edgeY,W,count);
    }
    if(count<H)c.drawImage(paper.c,0,count,W,H-count,edgeX,edgeY+count,W,H-count);
    if(state.finish==='pulp/1') legacyRim(c,dx,other,count);
    else exposedRim(c,dx,other,count);
  }
  if(includeGuide && !cut && !stroke){
    c.fillStyle='#864631';
    for(const pos of [.28,.5,.72]) {
      let x=edgeX+W*pos;c.beginPath();c.moveTo(x-6,edgeY-12);c.lineTo(x+6,edgeY-12);c.lineTo(x,edgeY-3);c.fill();
    }
  }
  if(stroke) {
    c.save();c.strokeStyle='#793f30';c.lineWidth=4;c.setLineDash([6,4]);c.beginPath();
    stroke.points.forEach(([x,y],i)=>{c[i?'lineTo':'moveTo'](edgeX+x*W,edgeY+y*(H-1));});
    c.stroke();c.restore();
  }
}
function paint(){render(ctx,progress,true);}
function replay() {
  stop();
  if(!cut)return;
  if(!state.gap){state.gap=65;ui();keep();}
  if(matchMedia('(prefers-reduced-motion: reduce)').matches){paint();note(reading());return;}
  const start=performance.now();
  const tick=now=>{progress=bounded((now-start)/830,0,1);paint();
    if(progress<1)frame=requestAnimationFrame(tick);else{frame=0;note(reading());}};
  note('裂口正循着手势往下走。');tick(start);
}
function tear(points) {
  stop();stroke=null;
  state=validate({...state,anchors:points,gap:state.gap||65});makeHalves();ui();keep();replay();
}
function paperPoint(e) {
  const r=canvas.getBoundingClientRect();
  return [((e.clientX-r.left)*canvas.width/r.width-edgeX)/W,
          ((e.clientY-r.top)*canvas.height/r.height-edgeY)/(H-1)];
}
canvas.addEventListener('pointerdown',e=>{
  if (!paper || stroke || e.button!==0)return;
  const [x,y]=paperPoint(e);
  if(y<-.055 || y>.095 || x<.025 || x>.975){note('从画面上边缘起撕，拖过画面下边缘后松手。');return;}
  stop();stroke={id:e.pointerId,points:[[x,0]],last:[x,0]};
  canvas.setPointerCapture(e.pointerId);paint();note('向下拖动，松手前抵达纸的下边缘。');
});
canvas.addEventListener('pointermove',e=>{
  if(!stroke || stroke.id!==e.pointerId)return;
  const [x,y]=paperPoint(e),p=[bounded(x,.025,.975),bounded(y,0,1)];
  stroke.last=p;
  if(p[1]-stroke.points.at(-1)[1]>=.045 && p[1]<.95)stroke.points.push(p);
  paint();
});
canvas.addEventListener('pointerup',e=>{
  if(!stroke || stroke.id!==e.pointerId)return;
  const [x,y]=paperPoint(e),points=stroke.points;stroke=null;
  if(y<.92){paint();note('还差一点到页底，原先的纸已放回。');return;}
  points.push([bounded(x,.025,.975),1]);tear(points);
});
canvas.addEventListener('pointercancel',()=>{stroke=null;paint();note('手势已取消。');});
document.querySelectorAll('[data-scene]').forEach(b=>b.onclick=()=>{
  if(b.dataset.scene!==state.scene)loadScene(fresh(b.dataset.scene),'新原纸已铺开。');
});
$('straight').onclick=()=>tear(samples.line);$('bend').onclick=()=>tear(samples.bend);
$('replay').onclick=replay;
$('finish').onchange=()=>{
  stop();state.finish=$('finish').value;ui();paint();keep();
  note((state.finish==='fiber/3'?'顺纹纸边。':'初版短纤。')+(cut?reading():''));
};
$('reset').onclick=()=>loadScene({...state,anchors:[],gap:0},'原纸已合回，可以换一条撕法。');
$('gap').oninput=()=>{stop();state.gap=Number($('gap').value);ui();paint();keep();note(reading());};
$('apply').onclick=()=>{
  const raw=$('seed').value,num=Number(raw);
  if(!raw || !Number.isInteger(num) || num<0 || num>999999){note('纸纹种子请填 0 至 999999 的整数。');$('seed').focus();return;}
  stop();state.seed=num;makeHalves();ui();paint();keep();note('纸纹已更新。'+(cut?reading():'现在可以起撕。'));
};
function download(blob,name) {
  const a=document.createElement('a'),url=URL.createObjectURL(blob);
  a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),2500);
}
function filename(key){return 'two-shores-'+state.scene+'-'+state.seed+'-'+key;}
function savePNG(c,key){const name=filename(key)+'.png';c.toBlob(b=>{if(b){download(b,name);note('已生成 '+name);}else note('PNG 生成失败，可再次尝试。');},'image/png');}
$('poster').onclick=()=>{
  const poster=document.createElement('canvas');poster.width=1152;poster.height=736;
  const p=poster.getContext('2d');render(p,1);p.fillStyle='#f3efe4';p.fillRect(0,664,1152,72);
  p.fillStyle='#253e3c';p.font='25px serif';p.fillText('一张纸的两岸　·　'+story[state.scene].name,35,709);
  p.textAlign='right';p.font='17px monospace';p.fillText('PL. '+story[state.scene].no+'  /  '+state.seed+'  /  '+state.gap+' px',1117,707);
  savePNG(poster,'diptych');
};
$('west').onclick=()=>savePNG(halves[0],'west');$('east').onclick=()=>savePNG(halves[1],'east');
$('recipe').onclick=()=>{download(new Blob([JSON.stringify(state,null,2)+'\n'],{type:'application/json'}),filename('score')+'.json');note('版谱已生成，内含场景、纸纹、手势和间距。');};
$('restore').onclick=()=>$('file').click();
$('file').onchange=async()=>{
  const f=$('file').files[0];if(!f)return;
  try{if(f.size>32000)throw new Error();const next=validate(JSON.parse(await f.text()));await loadScene(next,'版谱已读入。');}
  catch{note('版谱格式有误，原作仍在。请选择工作台导出的 JSON。');}
  $('file').value='';
};
loadScene(state,warning || (state.anchors.length?'已接回上次的两岸。':''));
