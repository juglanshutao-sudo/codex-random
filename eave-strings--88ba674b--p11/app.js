(() => {
  const $=id=>document.getElementById(id), total=Eave.DURATION+Eave.TAIL;
  let score=Eave.example(),mode='power',cell=0,history=[],rendered=null;
  let anchor=null,keyAnchor=null,keyDegree=null;
  let version=0,ctx,source,volume,buf,started=0,offset=0,playing=false,frame=0;
  let ready=false,plateBase=null,previousCell=null,changeTimer=0;
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');let lastDraw=-Infinity;
  const status=text=>{$('status').textContent=text;};
  function historyPoint(){history.push(JSON.stringify(score));if(history.length>30)history.shift();$('undo').disabled=false;}
  function position(){return playing?Math.min(total,Math.max(0,ctx.currentTime-started)):offset;}
  function paintPlate(){
    if(!rendered)return;
    const [c,w,h]=Art.brush($('plate'));
    if(!plateBase||plateBase.width!==$('plate').width||plateBase.height!==$('plate').height){
      plateBase=document.createElement('canvas');plateBase.width=$('plate').width;plateBase.height=$('plate').height;
      const off=plateBase.getContext('2d');off.scale(plateBase.width/w,plateBase.height/h);
      Art.plate(off,w,h,score,rendered.trace,false);
    }
    c.drawImage(plateBase,0,0,w,h);
    const time=position();
    const event=rendered.trace[Math.min(rendered.trace.length-1,Math.floor(time*20))];
      const amplitude=Math.max(...event.levels), k=event.levels.indexOf(amplitude);
      const detail=amplitude>.006?Eave.NAMES[k]+'弦 · 第 '+(event.partials[k]+1)+' 泛音':'静风';
      $('reading').textContent=(time>16?'余音 · ':'')+detail;
    if(time>0&&time<total){
      const x=20+(w-40)*time/total;
      c.strokeStyle='#f5eed7';c.lineWidth=1;c.beginPath();c.moveTo(x,39);c.lineTo(x,h-32);c.stroke();
      c.fillStyle='#e6b891';c.beginPath();c.moveTo(x-3,34);c.lineTo(x+3,34);c.lineTo(x,40);c.fill();
    }
  }
  function uiClock(){
    const time=position();
    $('clock').textContent=time.toFixed(1).padStart(4,'0')+' / 19 s';$('seek').value=time;
    paintPlate();editPaint();
  }
  function ticks(){
    const now=performance.now();
    if(!reduced.matches||now-lastDraw>=250||position()>=total){uiClock();lastDraw=now;}
    if(playing&&position()>=total){playing=false;offset=total;source=null;volume=null;$('play').textContent='▶ 重播';status('余音已尽。');return;}
    if(playing)frame=requestAnimationFrame(ticks);
  }
  function release(){
    if(!source)return;
    const now=ctx.currentTime;
    volume.gain.cancelAndHoldAtTime(now);volume.gain.linearRampToValueAtTime(0,now+.065);
    const old=source,oldGain=volume;old.onended=()=>{old.disconnect();oldGain.disconnect();};
    old.stop(now+.07);source=null;volume=null;
  }
  function buildBuffer(){
    buf=ctx.createBuffer(2,rendered.left.length,Eave.RATE);
    buf.copyToChannel(rendered.left,0);buf.copyToChannel(rendered.right,1);
  }
  function playAt(seconds){
    release();
    offset=Eave.limit(seconds,0,total);
    if(offset>=total){playing=false;$('play').textContent='▶ 重播';uiClock();return;}
    source=ctx.createBufferSource();source.buffer=buf;volume=ctx.createGain();
    volume.gain.setValueAtTime(0,ctx.currentTime);volume.gain.linearRampToValueAtTime(1,ctx.currentTime+.065);
    source.connect(volume).connect(ctx.destination);
    started=ctx.currentTime-offset;source.start(0,offset);
    playing=true;$('play').textContent='Ⅱ 暂停';
    cancelAnimationFrame(frame);ticks();
  }
  function pause(){
    offset=position();playing=false;release();cancelAnimationFrame(frame);uiClock();$('play').textContent='▶ 续播';
    status('已暂停，可拖动播放位置。');
  }
  function editPaint(){
    const t=position();
    Art.editor($('draw'),score,mode,cell,t);
    const label=keyAnchor?'起点 '+(keyAnchor.i/6).toFixed(1)+' s → ': '';
    const deg=keyDegree??score.wind[cell][1];
    $('point-info').textContent=label+'选点 '+(cell/6).toFixed(2)+' s · '+Math.round(score.wind[cell][0]*100)+'% · '+Number(deg.toFixed(1))+'°';
  }
  function updateListen(){
    document.querySelectorAll('[data-listen]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.listen===(score.solo??-1))));
    $('locate').disabled=!ready||score.solo===undefined;
    $('wav').firstChild.textContent=(score.solo===undefined?'导出立体声':'导出'+Eave.NAMES[score.solo]+'弦独听')+' WAV ';
  }
  function listenChoices(){
    ['合奏',...Eave.NAMES].forEach((label,n)=>{
      const b=document.createElement('button');b.textContent=label;b.dataset.listen=n-1;
      b.setAttribute('aria-label',n?'独听'+label+'弦':'听全部弦');
      if(n)b.style.setProperty('--string-color',Eave.COLORS[n-1]);
      b.onclick=()=>{
        if((score.solo??-1)===n-1)return;
        historyPoint();if(n)score.solo=n-1;else delete score.solo;
        schedule();updateListen();
      };
      document.querySelector('.listen-picks').append(b);
    });
  }
  $('locate').onclick=()=>{
    if(!ready||score.solo===undefined)return;
    const k=score.solo;
    const peak=rendered.trace.reduce((best,v)=>v.levels[k]>best.levels[k]?v:best);
    if(peak.levels[k]<.00001){status('这一组弦在本谱中保持安静。');return;}
    if(playing)playAt(peak.t);else{offset=peak.t;uiClock();$('play').textContent='▶ 续播';}
    cell=Math.min(96,Math.round(peak.t*6));editPaint();status('已定位'+Eave.NAMES[k]+'弦 · '+peak.t.toFixed(2)+' s');
  };
  function controls(){
    $('work-title').textContent=score.title;$('title').value=score.title;$('seed').value=score.seed;
    for(let i=0;i<4;i++){$('angle'+i).value=score.strings[i].angle;$('note'+i).value=score.strings[i].note;}
    keyAnchor=null;keyDegree=null;updateListen();editPaint();
  }
  function schedule(){
    const id=++version;ready=false;$('locate').disabled=true;$('png').disabled=$('wav').disabled=true;
    if(!playing)$('play').disabled=true;
    status('合成更新中…');
    clearTimeout(changeTimer);
    changeTimer=setTimeout(()=>{
      const r=Eave.renderer(score);
      function pump(){
        if(id!==version)return;
        if(!r.step(150)){setTimeout(pump,0);return;}
        rendered=r;ready=true;plateBase=null;updateListen();
        if(ctx){buildBuffer();if(playing)playAt(position());}
        if(!playing)$('play').textContent=offset>=total?'▶ 重播':offset?'▶ 续播':'▶ 试听';
        $('play').disabled=$('png').disabled=$('wav').disabled=false;
        status('风谱就绪 · '+score.title+' · 种子 '+score.seed);uiClock();
      }
      pump();
    },20);
  }
  function buildRack(){
    score.strings.forEach((_,i)=>{
      const row=document.createElement('div');row.className='string-row';
      row.innerHTML='<span class="wood"></span><label class="setting"><input type="number" min="0" max="360" step="1"><span>°</span></label><label class="setting"><select></select></label>';
      const name=Eave.NAMES[i],num=row.querySelector('input'),note=row.querySelector('select');
      row.querySelector('.wood').textContent=name;
      num.id='angle'+i;num.setAttribute('aria-label',name+'弦迎风角度');num.title='迎风角度';
      note.id='note'+i;note.setAttribute('aria-label',name+'弦基音');note.title='基音';
      for(let n=36;n<=72;n++){const option=new Option(Eave.noteName(n),n);note.add(option);}
      num.onchange=()=>{if(num.value===''||!num.checkValidity()){num.value=score.strings[i].angle;status('迎风角度范围为 0–360°。');return;}
        historyPoint();score.strings[i].angle=Number(num.value);schedule();};
      note.onchange=()=>{historyPoint();score.strings[i].note=Number(note.value);schedule();};
      $('strings').append(row);
    });
  }
  function blobDownload(blob,ext){
    const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;
    a.download=(score.title.replace(/[<>:"/\\|?*\x00-\x1f]/g,'_')||'风谱')+'-'+score.seed+(score.solo===undefined?'':'-'+Eave.NAMES[score.solo])+'.'+ext;
    a.click();setTimeout(()=>URL.revokeObjectURL(url),12000);
  }
  function readEdit(i,v){
    if(mode==='erase')score.wind[i][0]=0;
    else score.wind[i][0]=Number(v.toFixed(4));
  }
  function gesture(e){
    const r=$('draw').getBoundingClientRect(),i=Math.round(Eave.limit((e.clientX-r.left)/r.width,0,1)*96);
    const v=Eave.limit(1-((e.clientY-r.top)-4)/(r.height-8),0,1);
    if(mode==='angle'){
      const deg=+(v*360).toFixed(2);
      if(!anchor)anchor={i,deg,pitches:score.wind.map(p=>p[1]),turns:score.turns?.slice()};
      // A moving endpoint replaces the stroke preview, including when the drag reverses.
      anchor.pitches.forEach((d,j)=>score.wind[j][1]=d);
      if(anchor.turns)score.turns=anchor.turns.slice();else delete score.turns;
      Eave.stroke(score,anchor,{i,deg},$('path').value==='long');
      previousCell={i,v};cell=i;editPaint();return;
    }
    if(previousCell&&i!==previousCell.i){
      const step=Math.sign(i-previousCell.i);
      for(let j=previousCell.i+step;j!==i;j+=step){
        const p=(j-previousCell.i)/(i-previousCell.i);readEdit(j,previousCell.v+(v-previousCell.v)*p);
      }
    }
    readEdit(i,v);previousCell={i,v};cell=i;editPaint();
  }
  const pad=$('draw');
  pad.onpointerdown=e=>{if(previousCell)return;keyAnchor=null;keyDegree=null;historyPoint();pad.setPointerCapture(e.pointerId);pad.focus({preventScroll:true});gesture(e);};
  pad.onpointermove=e=>{if(previousCell&&pad.hasPointerCapture(e.pointerId))gesture(e);};
  pad.onpointerup=e=>{if(previousCell&&pad.hasPointerCapture(e.pointerId))gesture(e);};
  pad.onlostpointercapture=()=>{if(previousCell){previousCell=null;anchor=null;schedule();}};
  pad.onkeydown=e=>{
    if(mode==='angle'&&e.key==='Enter'){
      e.preventDefault();
      if(!keyAnchor){keyAnchor={i:cell,deg:score.wind[cell][1]};keyDegree=keyAnchor.deg;}
      else{historyPoint();Eave.stroke(score,keyAnchor,{i:cell,deg:keyDegree},$('path').value==='long');keyAnchor=null;keyDegree=null;schedule();}
      editPaint();return;
    }
    if(e.key==='Escape'){keyAnchor=null;keyDegree=null;editPaint();return;}
    if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Delete','Backspace'].includes(e.key))return;
    e.preventDefault();
    if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
      cell=Eave.limit(cell+(e.key==='ArrowRight'?1:-1)*(e.shiftKey?6:1),0,96);
      if(keyAnchor)keyDegree=score.wind[cell][1];
    }else if(keyAnchor&&(e.key==='ArrowUp'||e.key==='ArrowDown'))keyDegree=Eave.wrap(keyDegree+(e.key==='ArrowUp'?5:-5));
    else{historyPoint();const p=score.wind[cell];if(e.key==='Delete'||e.key==='Backspace'||mode==='erase')p[0]=0;
      else if(mode==='angle'){const deg=Eave.wrap(p[1]+(e.key==='ArrowUp'?5:-5));Eave.stroke(score,{i:cell,deg},{i:cell,deg},false);}
      else p[0]=Eave.limit(+(p[0]+(e.key==='ArrowUp'?.05:-.05)).toFixed(4),0,1);
      schedule();}
    editPaint();status((cell/6).toFixed(2)+' 秒 · 风力 '+Math.round(score.wind[cell][0]*100)+'% · 风向 '+score.wind[cell][1]+'°');
  };
  document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>{
    mode=b.dataset.mode;keyAnchor=null;keyDegree=null;$('turn-tools').hidden=mode!=='angle';$('middle').textContent=mode==='angle'?'南 180°':'50%';
    document.querySelectorAll('[data-mode]').forEach(m=>m.setAttribute('aria-pressed',String(m===b)));
    $('upper').textContent=mode==='angle'?'北 360°':'强';$('lower').textContent=mode==='angle'?'北 0°':'弱';
    $('edit-help').textContent=mode==='erase'?'拖动擦除一段风力。可用撤销恢复。':mode==='angle'?'Enter 标起点，← → 选终点，↑ ↓ 调角度，Enter 落笔；Esc 取消。':'拖动画布改变风力。键盘 ← → 选点，↑ ↓ 改值。';editPaint();
  });
  $('undo').onclick=()=>{if(!history.length)return;score=JSON.parse(history.pop());$('undo').disabled=!history.length;controls();schedule();};
  $('seed').onchange=()=>{
    const n=$('seed').valueAsNumber;
    if(!Number.isInteger(n)||n<0||n>4294967295){$('seed').value=score.seed;status('种子范围为 0–4294967295 的整数。');return;}
    historyPoint();score.seed=n;schedule();
  };
  $('shuffle').onclick=()=>{historyPoint();score.seed=crypto.getRandomValues(new Uint32Array(1))[0];controls();schedule();};
  $('play').onclick=async()=>{
    if(playing){pause();return;}
    if(!ready)return;
    try{if(!ctx){ctx=new AudioContext();buildBuffer();}await ctx.resume();playAt(offset>=total?0:offset);status('播放中 · '+score.title);}
    catch{status('无法开启音频输出，可下载 WAV 播放。');}
  };
  $('rewind').onclick=()=>{if(playing)playAt(0);else{offset=0;uiClock();if(ready)$('play').textContent='▶ 试听';}};
  $('seek').oninput=()=>{const t=Number($('seek').value);if(playing)playAt(t);else{offset=t;uiClock();if(ready)$('play').textContent=t>=total?'▶ 重播':t?'▶ 续播':'▶ 试听';}};
  $('wav').onclick=()=>{if(!ready)return;blobDownload(new Blob([Eave.wav(rendered)],{type:'audio/wav'}),'wav');status('WAV 已导出 · 24 kHz / 16 bit / 立体声');};
  $('png').onclick=()=>{
    if(!ready)return;
    const plate=document.createElement('canvas');plate.width=1400;plate.height=850;
    const g=plate.getContext('2d');g.fillStyle='#f1eee6';g.fillRect(0,0,1400,850);
    g.fillStyle='#354337';g.font='20px sans-serif';g.fillText('檐下风弦    /    EAVE STRINGS',60,64);
    g.font='bold 58px "Noto Serif CJK SC", serif';g.fillText(score.title,55,154,1290);
    g.save();g.translate(55,192);Art.plate(g,1290,522,score,rendered.trace);g.restore();
    g.fillStyle='#354337';g.font='23px "Noto Sans CJK SC", sans-serif';g.fillText(score.strings.map((s,i)=>Eave.NAMES[i]+' '+Eave.noteName(s.note)+' / '+s.angle+'°').join('     '),60,769);
    g.font='19px monospace';g.fillText('SEED '+score.seed+'   ·   16 s + 3 s   ·   '+(score.solo===undefined?'合奏':Eave.NAMES[score.solo]+'弦独听'),60,809);
    plate.toBlob(b=>{if(b)blobDownload(b,'png');},'image/png');status('声卡已生成 · 1400 × 850');
  };
  $('files').onclick=()=>{$('file-status').textContent='';$('file-dialog').showModal();};
  $('title').onchange=()=>{const t=$('title').value.trim();if(!t){$('title').value=score.title;$('file-status').textContent='曲名不能为空。';return;}if(t!==score.title){historyPoint();score.title=t;controls();}};
  $('save').onclick=()=>{blobDownload(new Blob([JSON.stringify(Eave.portable(score),null,2)+'\n'],{type:'application/json'}),'json');$('file-status').textContent='已保存风谱。';};
  $('open').onclick=()=>$('import').click();
  $('import').onchange=async()=>{
    const file=$('import').files[0];if(!file)return;
    try{if(file.size>40000)throw Error('风谱文件超过 40 KB。');const incoming=Eave.validate(JSON.parse(await file.text()));
      historyPoint();if(playing)pause();offset=0;score=incoming;controls();schedule();$('file-dialog').close();}
    catch(err){$('file-status').textContent=err instanceof SyntaxError?'读取失败，JSON 格式有误。原谱已保留。':err.message+' 原谱已保留。';}
    finally{$('import').value='';}
  };
  $('reset').onclick=()=>{historyPoint();if(playing)pause();offset=0;score=Eave.example();controls();schedule();$('file-dialog').close();};
  new ResizeObserver(()=>{paintPlate();editPaint();}).observe(document.querySelector('.folio'));
  listenChoices();buildRack();controls();schedule();
})();
