'use strict';
(() => {
  const $=id=>document.getElementById(id), O=Optics, P=Plate, key='mirror-post.v1';
  let doc=P.sample('bird'), mesh, ink=1, prior=[], future=[], drawing=null, cursor=[30,20], frame=0;
  let sourceSvg='', paperIndex=null;
  const fields=['diameter','height','distance','eye'];
  const names=['橡皮','松墨','朱砂','藤黄','青碧'];
  const reason={height:'越过镜筒上下沿',paper:'落在印区外',miss:'未碰到筒壁',grazing:'擦过镜筒',horizon:'未到达桌面'};
  try{const raw=localStorage.getItem(key); if(raw) doc=P.validate(JSON.parse(raw));}catch{}
  function persist() {
    try{localStorage.setItem(key,JSON.stringify(doc)); $('saved').textContent='已存于此浏览器';}
    catch{$('saved').textContent='浏览器存储不可用，请保存原稿文件。';}
  }
  function snapshot(){prior.push(JSON.stringify(doc)); if(prior.length>40) prior.shift(); future=[];}
  function undoRestore(from,to) {
    if(!from.length) return;
    to.push(JSON.stringify(doc)); doc=P.validate(JSON.parse(from.pop())); sync(); persist();
  }
  function validInputs(){return fields.every(k=>$(k).validity.valid);}
  function sync(){
    $('diameter').value=doc.geometry.radius*2;
    for(const k of fields.slice(1)) $(k).value=doc.geometry[k];
    $('title').value=doc.title; $('signature').value=doc.signature;
    $('message').textContent=''; mesh=O.mesh(doc.geometry); render();
  }
  function drawCanvas(id,pixels,edit) {
    const c=$(id), context=c.getContext('2d');
    context.fillStyle=P.colors[0]; context.fillRect(0,0,600,400);
    pixels.forEach((color,k)=>{
      const x=k%60*10, y=Math.floor(k/60)*10;
      if(color){context.fillStyle=P.colors[color];context.fillRect(x,y,10,10);}
      if(edit&&mesh[k].status!=='ok'){
        context.strokeStyle='#998d7e'; context.lineWidth=1.4; context.beginPath();
        context.moveTo(x,y+10);context.lineTo(x+10,y);context.stroke();
      }
    });
    if(edit&&document.activeElement===c) {
      context.strokeStyle='#c44429';context.lineWidth=2;context.strokeRect(cursor[0]*10+1,cursor[1]*10+1,8,8);
    }
  }
  function render(){
    frame=0;
    drawCanvas('draw',doc.pixels,true);
    const s=P.svg(doc,mesh), st=P.stats(doc,mesh);
    $('artname').textContent=doc.title;
    $('paper').innerHTML=s;
    $('printplate').innerHTML=s;
    const preview=$('paper').firstElementChild, detail=$('detail').value;
    $('board').classList.toggle('enlarged',detail!=='page'&&!$('paper').hidden);
    if(detail==='ink'){
      const valid=mesh.filter((q,k)=>doc.pixels[k]&&q.status==='ok').flatMap(q=>q.corners);
      const x=[O.cx-doc.geometry.radius,O.cx+doc.geometry.radius,...valid.map(p=>O.cx+p[0])];
      const y=[O.cy-doc.geometry.radius,O.cy+doc.geometry.radius,...valid.map(p=>O.cy-p[1])];
      const minX=Math.min(...x)-4,minY=Math.min(...y)-4;
      preview.setAttribute('viewBox',[minX,minY,Math.max(...x)-minX+4,Math.max(...y)-minY+4].join(' '));
    }
    const showLegend=detail==='legend'&&!$('paper').hidden;
    $('legendText').hidden=!showLegend;
    $('board').classList.toggle('show-legend',showLegend);
    if(showLegend){
      preview.setAttribute('viewBox','9 247 192 47');
      const g=doc.geometry;
      $('legendText').textContent='A4 · 100% 原大 · 校准尺 50 mm\n镜筒外径 '+(2*g.radius)+' mm，高 '+g.height+' mm\n眼到轴线 '+g.distance+' mm，距桌面 '+g.eye+' mm';
    }
    if(s!==sourceSvg){sourceSvg=s;paperIndex=null;}
    if(!$('recovered').hidden) renderEye();
    const issue=Object.entries(st.causes).map(([r,n])=>reason[r]+' '+n+' 格').join('；');
    $('stats').textContent='可印墨格 '+st.printed+' / '+st.ink+'　·　'+(issue||'全部格点可映射')+(st.ink>st.printed?'　·　损失 '+(st.ink-st.printed)+' 墨格':'');
    $('undo').disabled=!prior.length; $('redo').disabled=!future.length;
    const valid=validInputs();
    for(const k of ['save','export','print']) $(k).disabled=!valid;
  }
  function schedule(){if(!frame) frame=requestAnimationFrame(render);}
  for(const [index,name] of names.entries()){
    const b=document.createElement('button');b.className='swatch';b.dataset.ink=index;b.title=name;b.setAttribute('aria-label',name);
    b.style.background=P.colors[index];b.setAttribute('aria-pressed',index===ink);
    b.addEventListener('click',()=>{ink=index;document.querySelectorAll('.swatch').forEach((v,i)=>v.setAttribute('aria-pressed',i===ink));});
    document.querySelector('.inks').append(b);
  }
  function cell(e){
    const box=$('draw').getBoundingClientRect();
    return [O.clamp(Math.floor((e.clientX-box.left)/box.width*60),0,59),O.clamp(Math.floor((e.clientY-box.top)/box.height*40),0,39)];
  }
  function brush(x,y){
    const radius=(Number($('brush').value)-1)/2;
    for(let j=Math.max(0,y-radius);j<=Math.min(39,y+radius);j++)
      for(let i=Math.max(0,x-radius);i<=Math.min(59,x+radius);i++)
        if((x-i)**2+(y-j)**2<=(radius+.3)**2) doc.pixels[j*60+i]=ink;
  }
  function connect(a,b) {
    const n=Math.max(1,Math.abs(b[0]-a[0]),Math.abs(b[1]-a[1]));
    for(let t=0;t<=n;t++) brush(Math.round(a[0]+(b[0]-a[0])*t/n),Math.round(a[1]+(b[1]-a[1])*t/n));
    cursor=b;schedule();
  }
  $('draw').addEventListener('pointerdown',e=>{
    if(drawing||e.button!==0) return;
    e.preventDefault();$('draw').focus({preventScroll:true});$('draw').setPointerCapture(e.pointerId);
    snapshot(); drawing={id:e.pointerId,point:cell(e)}; connect(drawing.point,drawing.point);
  });
  $('draw').addEventListener('pointermove',e=>{
    if(drawing&&drawing.id===e.pointerId){const next=cell(e);connect(drawing.point,next);drawing.point=next;}
  });
  function end(e){if(drawing?.id===e.pointerId){drawing=null;persist();schedule();}}
  for(const ev of ['pointerup','pointercancel','lostpointercapture']) $('draw').addEventListener(ev,end);
  $('draw').addEventListener('keydown',e=>{
    const moves={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
    if(moves[e.key]){e.preventDefault();const v=moves[e.key];cursor=[O.clamp(cursor[0]+v[0],0,59),O.clamp(cursor[1]+v[1],0,39)];schedule();}
    if(e.key===' '){e.preventDefault();snapshot();brush(...cursor);persist();schedule();}
  });
  for(const ev of ['focus','blur']) $('draw').addEventListener(ev,schedule);
  $('undo').onclick=()=>undoRestore(prior,future);$('redo').onclick=()=>undoRestore(future,prior);
  document.addEventListener('keydown',e=>{
    if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'&&!['INPUT','SELECT','TEXTAREA'].includes(e.target.tagName)){
      e.preventDefault();if(e.shiftKey) $('redo').click();else $('undo').click();
    }
  });
  $('sample').onchange=e=>{
    const mode=e.target.value;if(!mode) return;
    snapshot();const source=P.sample(mode);
    doc.title=source.title;doc.pixels=source.pixels;e.target.value='';sync();persist();
  };
  fields.forEach(k=>$(k).addEventListener('input',()=>{
    if(!validInputs()){
      $('message').dataset.kind='error';$('message').textContent='请在允许范围内填写数值。画纸暂保留上次有效设置。';
      render();return;
    }
    snapshot();doc.geometry={radius:+$('diameter').value/2,height:+$('height').value,distance:+$('distance').value,eye:+$('eye').value};
    $('message').textContent='';mesh=O.mesh(doc.geometry);persist();render();
  }));
  ['title','signature'].forEach(k=>$(k).addEventListener('change',()=>{
    snapshot();doc[k]=$(k).value;persist();render();
  }));
  function renderEye(){
    if(!paperIndex) paperIndex=PrintView.fromSvg($('printplate').firstElementChild);
    const x=Number($('sideEye').value), st=PrintView.render($('proof'),paperIndex,doc,x);
    $('offsetValue').textContent=(x>0?'+':'')+x+' mm';
    $('eyeReadout').textContent=(x===0?'指定眼位':'偏位预测')+'　·　与原稿异色 '+st.changed+' / 2400 格　·　可见墨格 '+st.ink+'　·　采到印区 '+st.visible+' 格';
  }
  $('sideEye').oninput=renderEye;
  $('centerEye').onclick=()=>{$('sideEye').value=0;renderEye();};
  $('saveProof').onclick=()=>{
    const link=document.createElement('a');
    link.download='mirror-view-'+$('sideEye').value+'mm.png';
    link.href=$('proof').toDataURL('image/png');link.click();
  };
  function tab(paper){$('eyeTools').hidden=paper;$('paperTools').hidden=!paper;$('paper').hidden=!paper;$('recovered').hidden=paper;$('paperTab').setAttribute('aria-pressed',paper);$('proofTab').setAttribute('aria-pressed',!paper);render();}
  $('detail').onchange=render;
  $('paperTab').onclick=()=>tab(true);$('proofTab').onclick=()=>tab(false);
  function download(data,type,name){
    const url=URL.createObjectURL(new Blob([data],{type})), a=document.createElement('a');
    a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  $('export').onclick=()=>download(P.svg(doc,mesh),'image/svg+xml','mirror-post-a4.svg');
  $('print').onclick=()=>window.print();
  $('save').onclick=()=>download(JSON.stringify(doc,null,0)+'\n','application/json','mirror-post.json');
  $('open').onchange=async e=>{
    const f=e.target.files[0];if(!f) return;
    try{if(f.size>250000) throw Error('原稿超过 250 KB。');
      const loaded=P.validate(JSON.parse(await f.text()));snapshot();doc=loaded;sync();persist();
      $('message').dataset.kind='ok';$('message').textContent='已打开原稿。';
    }catch(err){$('message').dataset.kind='error';$('message').textContent='打开失败。'+err.message;}
    e.target.value='';
  };
  sync();
})();
