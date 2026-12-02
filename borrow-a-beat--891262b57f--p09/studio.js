(() => {
  'use strict';
  const $=id=>document.getElementById(id), key='borrow-a-beat:v1';
  let score=Beat.initial(), bar=0, composing=false, undo=[], redo=[], noticeTimer;
  let context, source, raf, generation=0, playing=null;
  function message(text) {
    clearTimeout(noticeTimer);
    $('notice').textContent=text;
    noticeTimer=setTimeout(()=>{$('notice').textContent='';},6500);
  }
  try {
    const saved=localStorage.getItem(key);
    if(saved) score=Beat.clean(JSON.parse(saved));
  } catch { message('本地谱面无法读取，已打开原作。可载入排练包中的谱面。'); }
  function persist() {
    try { localStorage.setItem(key,JSON.stringify(score)); }
    catch { message('当前浏览器无法自动保存。请使用「存谱 JSON」。'); }
  }
  function stop() {
    generation++;
    if(source) { source.onended=null; try {source.stop();} catch {} source.disconnect(); source=null; }
    cancelAnimationFrame(raf); playing=null;
    $('relay-play').textContent='▶ 开始接替';
    document.querySelectorAll('.passes li').forEach(el=>el.removeAttribute('aria-current'));
    $('relay-status').textContent='';
    document.querySelectorAll('.playing').forEach(el=>el.classList.remove('playing'));
    $('play').textContent='▶ 试听'; $('clock').textContent='就绪 · 四拍预备';
  }
  function commit(next,focusId) {
    next=Beat.clean(next);
    if(JSON.stringify(next)===JSON.stringify(score)) return;
    stop(); undo.push(score); if(undo.length>64)undo.shift(); redo=[]; score=next; persist(); draw();
    if(focusId) $(focusId)?.focus({preventScroll:true});
  }
  function history(from,to) {
    if(!from.length)return;
    stop(); to.push(score); score=from.pop(); persist(); draw();
  }
  $('undo').onclick=()=>{history(undo,redo);message('已撤销上一次改动。');};
  $('redo').onclick=()=>{history(redo,undo);message('已重做上一次改动。');};
  function art() {
    const canvas=$('cover-art'), width=canvas.clientWidth, height=canvas.clientHeight;
    if(!width || !height)return;
    const dpr=Math.min(window.devicePixelRatio||1,2);
    canvas.width=Math.round(width*dpr); canvas.height=Math.round(height*dpr);
    const g=canvas.getContext('2d');g.scale(dpr,dpr);
    g.fillStyle='#282a29';g.fillRect(0,0,width,height);
    const stripe=height*.068, dx=width/18, left=dx*1.25;
    const pathY = (voice, owner) => height * (voice==='A' ? (owner==='A' ? .26 : .80) : (owner==='B' ? .52 : .76));
    g.lineWidth=1;
    for(let i=0;i<16;i++) {
      const x=left+dx*i;
      g.strokeStyle=i%4?'#46463f':'#66645b';
      g.beginPath();g.moveTo(x,height*.13);g.lineTo(x,height*.88);g.stroke();
    }
    const owners=[...score.bars[bar]], hits=owners.map((c,i)=>({c,i})).filter(n=>n.c!=='-');
    for(const [v,color] of [['A','#f47b51'],['B','#e2dfa5']]) {
      for(let layer=0;layer<3;layer++) {
        const off=(layer-1)*stripe*.48;
        g.strokeStyle=color;g.lineWidth=Math.max(1.4,stripe*.24);g.beginPath();
        let py=pathY(v,hits[0].c)+off, px=-10;
        g.moveTo(px,py);
        for(const n of hits) {
          const x=left+n.i*dx, y=pathY(v,n.c)+off;
          g.bezierCurveTo(px+(x-px)*.5,py,px+(x-px)*.5,y,x,y);px=x;py=y;
        }
        g.lineTo(width+10,py);g.stroke();
      }
    }
    for(const n of hits) {
      const x=left+n.i*dx,y=pathY(n.c,n.c);
      g.fillStyle=n.c==='A'?'#f47b51':'#282a29';g.strokeStyle='#e2dfa5';g.lineWidth=2;
      g.beginPath();
      if(n.c==='A') {g.arc(x,y,stripe*.69,0,Math.PI*2);g.fill();}
      else { const r=stripe*.78;g.moveTo(x,y-r);g.lineTo(x+r,y);g.lineTo(x,y+r);g.lineTo(x-r,y);g.closePath();g.fill();g.stroke(); }
    }
    canvas.setAttribute('aria-label','本段交接线路。甲 '+owners.filter(x=>x==='A').length+' 击，乙 '+owners.filter(x=>x==='B').length+' 击。');
  }
  function move(next) {stop(); bar=next; draw();}
  function draw() {
    $('movements').replaceChildren();
    Beat.titles.forEach((title,b)=>{
      const button=document.createElement('button');
      button.innerHTML='<span class="num">0'+(b+1)+'</span><span>'+title+'</span>';
      button.setAttribute('aria-pressed',b===bar);button.setAttribute('aria-label','第'+(b+1)+'段 '+title);
      button.onclick=()=>{move(b);$('movements').children[b].focus({preventScroll:true});};
      $('movements').append(button);
    });
    $('bar-index').textContent='MOVEMENT　0'+(bar+1)+' / 04';
    $('bar-title').textContent=Beat.titles[bar];
    $('assign').setAttribute('aria-pressed',!composing);$('compose').setAttribute('aria-pressed',composing);
    $('instruction').textContent=composing?'点格子添加或移去起音，四段动机会一起更新。':'点实心圆或空心菱形，把这一击交给另一人。';
    $('grid').replaceChildren();
    for(let beat=0;beat<4;beat++) {
      const group=document.createElement('section');group.className='beat';
      group.innerHTML='<h3>'+ (beat+1) +'<small>拍</small></h3><div class="steps"></div>';
      for(let j=0;j<4;j++) {
        const i=beat*4+j,c=score.bars[bar][i],cell=document.createElement('button');
        cell.id='s'+i;cell.className='cell';cell.disabled=c==='-'&&!composing;
        const sub=[beat+1,'e','&','a'][j], owner=({A:'甲',B:'乙','-':'休止'})[c];
        cell.setAttribute('aria-label','第'+(i+1)+'格，第'+(beat+1)+'拍 '+sub+'，'+owner);
        cell.innerHTML='<i aria-hidden="true" class="'+({A:'dot',B:'diamond','-':'dash'})[c]+'"></i><span aria-hidden="true"></span>';
        cell.lastChild.textContent=sub;
        cell.onclick=()=>{
          try {
            commit(composing?Beat.changeMotif(score,i):Beat.transfer(score,bar,i),cell.id);
            message(composing?'四段动机已同步。':'第 '+(i+1)+' 格已交给'+(score.bars[bar][i]==='A'?'甲':'乙')+'。');
          } catch(error) {message(error.message);}
        };
        group.lastChild.append(cell);
      }
      $('grid').append(group);
    }
    $('tempo').value=score.bpm;$('voice-A').value=score.voices[0];$('voice-B').value=score.voices[1];
    $('undo').disabled=!undo.length;$('redo').disabled=!redo.length;
    const st=Beat.stats(score);
    $('verify').textContent='全曲 '+st.count+' 击 = 甲 '+st.a+' + 乙 '+st.b+'。重叠 '+st.overlap+'，遗漏 '+st.missing+'。';
    updateEntry();art();
  }
  $('assign').onclick=()=>{stop();composing=false;draw();};
  $('compose').onclick=()=>{stop();composing=true;draw();};
  $('tempo').onchange=()=>{
    const next=Number($('tempo').value);
    if(!Number.isInteger(next)||next<45||next>200) {
      $('tempo').value=score.bpm;message('速度范围是 45–200 的整数，已恢复原速度。');return;
    }
    commit({...score,bpm:next});
  };
  for(const [i,name] of ['A','B'].entries()) $('voice-'+name).onchange=()=>{
    const voices=[...score.voices];voices[i]=$('voice-'+name).value;commit({...score,voices});
  };
  function updateEntry() {
    const voice=$('relay-voice').value, part=voice==='A'?'甲':'乙', slot=score.bars[bar].indexOf(voice);
    const where=['正拍','e','&','a'][slot%4];
    $('relay-entry').textContent='《'+Beat.titles[bar]+'》 · '+score.bpm+' BPM · '+part+
      (slot<0?'在这段整小节休止，跟随搭档默数四拍。':'每轮第一击在第 '+(Math.floor(slot/4)+1)+' 拍 '+where+'（第 '+(slot+1)+' 格）。');
  }
  $('scope').onchange=stop;$('track').onchange=stop;
  $('relay-voice').onchange=()=>{stop();updateEntry();};
  $('play').onclick=()=>play('audition');
  $('relay-play').onclick=()=>play('relay');
  async function play(mode) {
    if(playing===mode){stop();return;}
    stop();
    const token=++generation, isRelay=mode==='relay';
    try {
      context??=new (window.AudioContext||window.webkitAudioContext)();
      playing=mode;
      $(isRelay?'relay-play':'play').textContent='■ 停止';
      if(isRelay)$('relay-status').textContent='预备四拍。';
      await context.resume();
      if(token!==generation)return;
      const bars=isRelay?Array(4).fill(bar):$('scope').value==='one'?[bar]:[0,1,2,3];
      const track=isRelay?'duet':$('track').value;
      const result=isRelay?Beat.practice(score,bar,$('relay-voice').value):Beat.render(score,bars);
      const channels=track==='duet'?[result.a,result.b]:track==='A'?[result.a]:[result.b];
      const buffer=context.createBuffer(channels.length,result.a.length,Beat.rate);
      channels.forEach((data,ch)=>{
        const plane=buffer.getChannelData(ch);
        for(let i=0;i<data.length;i++)plane[i]=data[i]/32768;
      });
      source=context.createBufferSource();source.buffer=buffer;source.connect(context.destination);
      const start=context.currentTime+.035, step=60/(4*score.bpm);
      source.onended=()=>{
        if(token!==generation)return;
        stop();
        if(isRelay)$('relay-status').textContent='四轮练习结束。';
      };
      source.start(start);
      let lastTick=-1,lastPass=-1;
      function advance() {
        if(token!==generation)return;
        const tick=Math.max(0,Math.floor((context.currentTime-start)/step));
        if(tick!==lastTick) {
          document.querySelectorAll('.playing').forEach(el=>el.classList.remove('playing'));
          if(tick<16) $('clock').textContent='预备　'+(1+Math.floor(tick/4))+' / 4';
          else if(tick<16*(1+bars.length)) {
            const n=tick-16, pass=Math.floor(n/16),activeBar=bars[pass];
            if(activeBar!==bar){bar=activeBar;draw();}
            $('s'+n%16).classList.add('playing');
            $('clock').textContent=Beat.titles[bar]+' · 第 '+(1+Math.floor(n%16/4))+' 拍';
            if(isRelay && pass!==lastPass) {
              document.querySelectorAll('.passes li').forEach((el,i)=>{
                if(i===pass)el.setAttribute('aria-current','step');else el.removeAttribute('aria-current');
              });
              $('relay-status').textContent='第 '+(pass+1)+' 轮 · '+result.plan.passes[pass].name;
              lastPass=pass;
            }
          }
          lastTick=tick;
        }
        raf=requestAnimationFrame(advance);
      }
      advance();
    } catch {if(token===generation){stop();message('音频未能启动。可下载排练包试听或重新播放。');}}
  }
  function save(data,name,type) {
    const link=document.createElement('a'),url=URL.createObjectURL(new Blob([data],{type}));
    link.href=url;link.download=name;document.body.append(link);link.click();link.remove();
    setTimeout(()=>URL.revokeObjectURL(url),5000);
  }
  $('download').onclick=()=>{
    try {save(Beat.pack(score),'borrow-a-beat-'+score.bpm+'.zip','application/zip');message('排练包已生成，四段音轨采用同一起拍。');}
    catch {message('生成排练包失败，可先存谱再重试。');}
  };
  $('relay-save').onclick=()=>{
    try {
      const voice=$('relay-voice').value;
      save(Beat.practicePack(score,bar,voice),'relay-'+(bar+1)+'-'+voice+'-'+score.bpm+'.zip','application/zip');
      message('已导出四轮练习 WAV、逐击时间表和进入指引。');
    } catch {message('练习导出失败，可先存谱再重试。');}
  };
  $('save').onclick=()=>save(JSON.stringify(score,null,2),'composition.json','application/json');
  $('import').onclick=()=>$('infile').click();
  $('infile').onchange=async()=>{
    const file=$('infile').files[0];if(!file)return;
    try {
      if(file.size>65536)throw new Error();
      const next=Beat.clean(JSON.parse(await file.text()));
      commit(next);message('谱面已载入。');
    } catch {message('载入失败。请选用排练包里的 composition.json；当前谱面已保留。');}
    $('infile').value='';
  };
  draw();new ResizeObserver(art).observe($('cover-art'));
})();
