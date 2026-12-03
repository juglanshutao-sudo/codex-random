'use strict';
const Studio=(()=>{
  const $=id=>document.getElementById(id), plate=$('plate'), w=Optics.W,h=Optics.H;
  let t=0,playing=false,start=0,raf=0,track=[],redo=[],mode='lamp',tool='raise';
  let bed,light,stroke=null,pos={x:64,y:40},cachedTime=-1,original;
  const stamp=t=>Math.round(t*10)/10;
  const shortTime=t=>'00:'+String(Math.floor(t)).padStart(2,'0');
  const timeLabel=t=>shortTime(t)+'.'+(Math.round(t*10)%10);
  let edition=Score.current,cachedEdition='',timelineDirty=true;
  function timeline(){
    const panel=$('editSelect').parentElement;
    if(timelineDirty){
      timelineDirty=false;
      const points=new Map();
      for(const e of track){
        if(!points.has(e.t))points.set(e.t,new Set());
        points.get(e.t).add(e.kind==='light'?'灯位':'压印');
      }
      const sorted=[...points.keys()].sort((a,b)=>a-b);
      $('markers').replaceChildren();
      $('editSelect').replaceChildren(new Option('跳到编辑点（'+sorted.length+'）',''));
      for(const at of sorted){
        const tick=document.createElement('i');tick.style.left=at/Score.D*100+'%';$('markers').append(tick);
        $('editSelect').add(new Option(timeLabel(at)+' · '+[...points.get(at)].join('、'),String(at)));
      }
      panel.hidden=!track.length;
      if(track.length)$('editFeedback').textContent='已编入 '+timeLabel(track.at(-1).t);
    }
    $('editSelect').value=String(t);
    if($('editSelect').selectedIndex<0)$('editSelect').selectedIndex=0;
  }
  function message(s){$('status').textContent=s;}
  function sourceAt(time,film){
    if(time!==cachedTime||film!==cachedEdition){
      original=Score.image(time,film);cachedTime=time;cachedEdition=film;
    }
    return original;
  }
  function modelAt(time,events=track,film=edition){
    const b=sourceAt(time,film).slice();
    // Time order is independent of edit order. New edits at the same time take precedence.
    for(const e of events.filter(e=>e.kind==='print'&&e.t<=time).sort((a,b)=>a.t-b.t))
      for(const [i,d] of e.pins)b[i]=Math.max(0,Math.min(12,b[i]+d));
    // Keep each write in track for undo, but interpolate between the final value of each instant.
    const byTime=new Map();
    for(const e of events)if(e.kind==='light')byTime.set(e.t,e);
    const lamps=[...byTime.values()].sort((a,b)=>a.t-b.t);
    let lamp=Score.lamp(time,film);
    const prior=lamps.filter(e=>e.t<=time).at(-1),next=lamps.find(e=>e.t>time);
    if(prior){
      lamp={az:prior.az,el:prior.el};
      if(next){const u=(time-prior.t)/(next.t-prior.t),turn=(next.az-prior.az+540)%360-180;
        lamp={az:(Math.round(prior.az+u*turn)+360)%360,el:Math.round(prior.el+u*(next.el-prior.el))};}
    }
    return {bed:b,light:lamp};
  }
  function render(){
    ({bed,light}=modelAt(t));
    if(stroke)for(const [i,d] of stroke.pins)bed[i]=Math.max(0,Math.min(12,bed[i]+d));
    Optics.paint(plate,bed,light);
    timeline();$('seek').value=t;$('clock').textContent=timeLabel(t);
    $('az').value=light.az;$('el').value=light.el;$('azValue').textContent=light.az+'°';$('elValue').value=light.el+'°';
    $('needle').style.transform='rotate('+(-light.az)+'deg)';
    const act=Math.min(2,Math.floor(t/12));
    $('sceneName').textContent=Score.acts[act].title+' ／ '+Score.acts[act].english;
    $('sceneLine').textContent=Score.acts[act].line;
    document.querySelectorAll('.chapter').forEach((el,i)=>el.setAttribute('aria-current',String(i===act)));
    $('edits').textContent=track.length?track.length+' 个编辑事件':'原作';
    $('undo').disabled=!track.length;$('redo').disabled=!redo.length;
  }
  function stop(){
    cancelAnimationFrame(raf);playing=false;$('playText').textContent=t>=Score.D?'重映':'放映';
    $('playIcon').textContent='▶';$('play').setAttribute('aria-label',t>=Score.D?'重映':'放映');
  }
  function play(){
    if(playing){stop();return;}
    if(t>=Score.D)t=0;
    playing=true;start=performance.now()-t*1000;$('playIcon').textContent='Ⅱ';$('playText').textContent='暂停';$('play').setAttribute('aria-label','暂停');
    function tick(now){if(!playing)return;const next=Math.min(Score.D,stamp((now-start)/1000));
      if(next!==t){t=next;render();}
      if(t>=Score.D){stop();return;}raf=requestAnimationFrame(tick);
    }raf=requestAnimationFrame(tick);
  }
  function seek(value){stop();t=stamp(value);render();stop();}
  $('play').onclick=play;$('seek').oninput=e=>seek(+e.target.value);
  $('restart').onclick=()=>{seek(0);play();};
  $('editSelect').onchange=e=>{if(e.target.value!=='')seek(+e.target.value);};
  function commit(e){track.push(e);redo=[];timelineDirty=true;render();}
  function setLight(az,el){stop();commit({kind:'light',t,az,el});message('灯位已记在 '+timeLabel(t)+'。后续灯位之间会平滑转动。');}
  // Input previews continuously; committing one change creates one undo step.
  for(const key of ['az','el']){
    $(key).oninput=()=>{
      stop();const preview={az:+$('az').value,el:+$('el').value};Optics.paint(plate,bed,preview);
      $('azValue').textContent=preview.az+'°';$('elValue').value=preview.el+'°';$('needle').style.transform='rotate('+(-preview.az)+'deg)';
    };
    $(key).onchange=()=>setLight(+$('az').value,+$('el').value);
  }
  $('reverse').onclick=()=>setLight((light.az+180)%360,light.el);
  $('undo').onclick=()=>{if(track.length){stop();redo.push(track.pop());timelineDirty=true;render();message('已撤销上一次编辑。');}};
  $('redo').onclick=()=>{if(redo.length){stop();track.push(redo.pop());timelineDirty=true;render();message('已恢复上一次编辑。');}};
  function showMode(m){
    mode=m;$('lampPanel').hidden=m!=='lamp';$('toolPanel').hidden=m!=='tool';
    $('lampTab').setAttribute('aria-pressed',m==='lamp');$('toolTab').setAttribute('aria-pressed',m==='tool');
    plate.parentElement.classList.toggle('edit',m==='tool');$('cursor').hidden=true;
    if(m==='tool')stop();
  }
  $('lampTab').onclick=()=>showMode('lamp');$('toolTab').onclick=()=>showMode('tool');
  for(const btn of $('tools').children)btn.onclick=()=>{
    tool=btn.dataset.tool;
    for(const b of $('tools').children)b.setAttribute('aria-pressed',String(b===btn));
  };
  function cursor(){
    if(mode!=='tool')return;
    const r=+$('radius').value,c=$('cursor');c.hidden=false;c.style.left=(pos.x+.5)/w*100+'%';
    c.style.top=(pos.y+.5)/h*100+'%';c.style.width=(2*r+1)/w*100+'%';c.style.height=(tool==='roller'?3:2*r+1)/h*100+'%';
  }
  $('radius').oninput=()=>{$('radiusValue').value=$('radius').value+' 格';};
  function locate(e){
    const r=plate.getBoundingClientRect();
    return {x:Math.max(0,Math.min(w-1,Math.floor((e.clientX-r.left)/r.width*w))),y:Math.max(0,Math.min(h-1,Math.floor((e.clientY-r.top)/r.height*h)))};
  }
  function imprint(px,py){
    const r=+$('radius').value;
    for(let y=Math.max(0,py-r);y<=Math.min(h-1,py+r);y++)for(let x=Math.max(0,px-r);x<=Math.min(w-1,px+r);x++){
      const dist=Math.hypot(x-px,y-py);
      if(tool==='roller'?Math.abs(y-py)>1:dist>r)continue;
      const i=y*w+x,src=stroke.base;
      let delta=tool==='roller'?6:Math.max(1,Math.round(5*(1-dist/(r+1))))*(tool==='lower'?-1:1);
      if(tool==='smooth'){
        let sum=0,count=0;
        for(let yy=Math.max(0,y-1);yy<=Math.min(h-1,y+1);yy++)for(let xx=Math.max(0,x-1);xx<=Math.min(w-1,x+1);xx++){sum+=src[yy*w+xx];count++;}
        delta=Math.round(sum/count)-src[i];
      }
      delta=Math.max(-src[i],Math.min(12-src[i],delta));
      if(delta&&Math.abs(delta)>Math.abs(stroke.pins.get(i)||0))stroke.pins.set(i,delta);
    }
  }
  function beginStroke(){stop();stroke={pins:new Map(),base:bed.slice()};}
  function finishStroke(){
    if(!stroke)return;
    const pins=[...stroke.pins];stroke=null;
    if(pins.length){commit({kind:'print',t,pins});message('已记下 '+pins.length+' 根针的变化。');}else render();
  }
  plate.onpointerdown=e=>{
    if(mode!=='tool'||stroke||e.button!==0)return;
    e.preventDefault();plate.focus({preventScroll:true});plate.setPointerCapture(e.pointerId);
    pos=locate(e);beginStroke();stroke.id=e.pointerId;imprint(pos.x,pos.y);render();cursor();
  };
  plate.onpointermove=e=>{
    if(mode!=='tool'||(stroke&&stroke.id!==e.pointerId))return;
    const next=locate(e);
    if(stroke){
      const dx=next.x-pos.x,dy=next.y-pos.y,n=Math.max(1,Math.abs(dx),Math.abs(dy));
      for(let i=1;i<=n;i++)imprint(Math.round(pos.x+dx*i/n),Math.round(pos.y+dy*i/n));
      render();
    }
    pos=next;cursor();
  };
  plate.onpointerup=e=>{if(stroke?.id===e.pointerId)finishStroke();};
  plate.onpointercancel=()=>{stroke=null;render();};
  plate.onpointerleave=()=>{if(!stroke)$('cursor').hidden=true;};
  plate.onblur=()=>{$('cursor').hidden=true;};
  plate.onkeydown=e=>{
    if(mode==='tool'){
      const dirs={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
      if(dirs[e.key]){e.preventDefault();pos.x=Math.max(0,Math.min(w-1,pos.x+dirs[e.key][0]));pos.y=Math.max(0,Math.min(h-1,pos.y+dirs[e.key][1]));cursor();}
      if(e.key==='Enter'){e.preventDefault();beginStroke();imprint(pos.x,pos.y);finishStroke();cursor();}
    }else if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();setLight((light.az+(e.key==='ArrowLeft'?-5:5)+360)%360,light.el);}
    if(e.key===' '){e.preventDefault();play();}
  };
  for(const [i,a] of Score.acts.entries()){
    const b=document.createElement('button');b.className='chapter';b.title=a.line;
    b.innerHTML='<canvas width="512" height="320" aria-hidden="true"></canvas><div><span class="chapMeta">0'+(i+1)+' ／ '+shortTime(i*12)+'</span><strong>'+a.title+'</strong><small>'+a.english+'</small></div>';

    b.onclick=()=>{seek(i*12);message(a.line);};$('chapters').append(b);
  }
  function drawThumbnails(){
    document.querySelectorAll('.chapter canvas').forEach((c,i)=>{
      const at=[2,14,30][i];Optics.paint(c,Score.image(at,edition),Score.lamp(at,edition));
    });
  }
  drawThumbnails();
  function transfer(blob,name){
    const a=document.createElement('a'),url=URL.createObjectURL(blob);a.href=url;a.download=name;a.click();
    setTimeout(()=>URL.revokeObjectURL(url),20000);
  }
  function encode(b){return btoa(String.fromCharCode(...b));}
  function project(){return {format:'pinlight-ferry',version:1,score:edition,width:w,height:h,time:t,events:track,heights:encode(bed)};}
  $('save').onclick=()=>{stop();transfer(new Blob([JSON.stringify(project())],{type:'application/json'}),'last-ferry.pin.json');message('工程已导出，包含当前针高与两类编辑事件。');};
  function validate(p){
    const validTime=n=>Number.isFinite(n)&&n>=0&&n<=Score.D&&n===stamp(n);
    const int=(n,min,max)=>Number.isInteger(n)&&n>=min&&n<=max;
    if(p?.format!=='pinlight-ferry'||p.version!==1||![Score.current,Score.legacy].includes(p.score)||p.width!==w||p.height!==h||!validTime(p.time)||!Array.isArray(p.events)||p.events.length>5000)throw Error('工程格式或尺寸不符');
    for(const e of p.events){
      if(!e||!validTime(e.t))throw Error('编辑时间无效');
      if(e.kind==='light'&&int(e.az,0,359)&&int(e.el,18,60))continue;
      if(e.kind!=='print'||!Array.isArray(e.pins)||e.pins.length>w*h)throw Error('编辑事件无效');
      const seen=new Set();
      for(const pair of e.pins){if(!Array.isArray(pair)||pair.length!==2||!int(pair[0],0,w*h-1)||!int(pair[1],-12,12)||seen.has(pair[0]))throw Error('针位数据无效');seen.add(pair[0]);}
    }
    if(typeof p.heights!=='string'||p.heights.length!==Math.ceil(w*h/3)*4||encode(modelAt(p.time,p.events,p.score).bed)!==p.heights)throw Error('针高快照与重放结果不符');
  }
  $('load').onclick=()=>$('file').click();
  $('file').onchange=async e=>{
    const f=e.target.files[0];if(!f)return;
    try{if(f.size>12*1024*1024)throw Error('文件超过 12 MiB');
      const p=JSON.parse(await f.text());validate(p);edition=p.score;drawThumbnails();track=p.events;redo=[];timelineDirty=true;seek(p.time);message('已打开工程，当前针高已与重放结果核对。');
    }catch(err){message('打开失败，当前工作保留。'+err.message);}
    e.target.value='';
  };
  function makePair(){
    const c=document.createElement('canvas'),img=document.createElement('canvas');
    c.width=1072;c.height=412;const g=c.getContext('2d');g.fillStyle='#14201f';g.fillRect(0,0,c.width,c.height);
    g.fillStyle='#f4e9cf';g.font='22px serif';g.fillText('最后一班渡船   /   Last Ferry',16,33);
    for(let i=0;i<2;i++){
      const az=(light.az+i*180)%360,x=16+i*528;
      Optics.paint(img,bed,{az,el:light.el});g.drawImage(img,x,50);
      g.font='14px monospace';g.fillText(timeLabel(t)+'    AZ '+az+'°   /   EL '+light.el+'°',x,394);
    }
    return c;
  }
  $('pair').onclick=()=>{stop();makePair().toBlob(b=>{if(b){transfer(b,'last-ferry-diptych.png');message('已导出同一针床的正反灯位。');}},'image/png');};
  render();
  return {project,modelAt,makePair};
})();
