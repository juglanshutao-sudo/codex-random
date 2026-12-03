'use strict';
(() => {
  const S=PasScore, sound=PasSound, byId=id=>document.getElementById(id);
  const clockValue=time=>Math.floor(time/60)+':'+String(Math.floor(time%60)).padStart(2,'0');
  const num=['一','二','三','四','五','六'];
  let version='stage', beat=0, anchorBeat=0, anchorTime=0, playing=false, frame=0, repeatIndex=0;
  let ctx=null, tickCursor=0, voices=[];
  const ticks=sound.ticks(S);
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)');
  const write=(id,t)=>{if(byId(id).textContent!==t) byId(id).textContent=t};
  byId('marks').innerHTML=S.marks();
  for(const [i,sec] of S.sections.entries()) {
    const button=document.createElement('button');
    button.type='button';button.innerHTML='<small>'+String(i+1).padStart(2,'0')+'</small> '+sec.name;
    button.addEventListener('click',()=>jump(sec.start));byId('scenes').append(button);
  }
  function draw() {
    const {e,s}=S.at(beat), sec=S.sections[e.section];
    const shown=reduced.matches ? S.at(beat===S.total ? beat : Math.floor(beat*2)/2) : S.at(beat);
    byId('pen').setAttribute('transform','translate('+shown.s.x*10+' '+shown.s.y*10+') rotate('+shown.s.a+')');
    for(const h of ['L','R']){
      byId('hand'+h).setAttribute('transform','translate('+shown.hands[h][0]*10+' '+shown.hands[h][1]*10+')');
      byId('hand'+h).classList.toggle('touched',s[h]);
    }
    write('contact',S.contact(s));
    write('sectionno',String(e.section+1).padStart(2,'0')+' ／ 06');
    write('sectionname',sec.name);write('direction',sec.direction);
    write('count',S.count(e));write('move',beat===S.total?'终止':S.move(e));
    write('leftcue',S.cue(e,'L'));write('rightcue',S.cue(e,'R'));
    const next=S.events[e.id+1];
    write('next',beat>=S.total?'全曲结束':next?(next.section!==e.section?S.sections[next.section].name+' · ':'')+S.count(next)+'拍 '+S.move(next):'四拍静止后收束');
    write('play',playing?'Ⅱ 暂停':beat>=S.total?'↺ 重演':beat===0?'▶ 开演':'▶ 继续');byId('play').setAttribute('aria-pressed',String(playing));
    write('clock',clockValue(S.seconds(beat,version))+' / '+clockValue(S.seconds(S.total,version)));
    byId('seek').value=beat;
    byId('seek').setAttribute('aria-valuetext',sec.name+'，段内第 '+Math.min(16,Math.floor(beat-sec.start)+1)+' 拍');
    byId('prev').disabled=beat===0;
    byId('step').disabled=beat>=S.total;
    [...byId('scenes').children].forEach((b,i)=>b.setAttribute('aria-current',String(i===e.section)));
  }
  function silence(){
    voices.forEach(v=>{try{v.source.stop()}catch{}});voices=[];
  }
  function resetClock(now=performance.now()){
    anchorTime=now;anchorBeat=beat;
    tickCursor=ticks.findIndex(t=>t.beat>=beat-1e-8);
    if(tickCursor<0) tickCursor=ticks.length;
    silence();
  }
  function pause(){
    playing=false;cancelAnimationFrame(frame);silence();draw();
  }
  function jump(to){
    pause();beat=Math.max(0,Math.min(S.total,to));repeatIndex=S.at(beat).e.section;resetClock();draw();
  }
  function loop(now){
    if(!playing)return;
    const sec=S.sections[repeatIndex], repeating=byId('repeat').checked;
    let nextBeat=anchorBeat+S.beatAt((now-anchorTime)/1000,version);
    if(repeating && nextBeat>=sec.end){
      beat=sec.start+(nextBeat-sec.start)%(sec.end-sec.start);resetClock(now);nextBeat=beat;
    }
    if(nextBeat>=S.total){beat=S.total;pause();return;}
    beat=nextBeat;
    if(ctx && ctx.state==='running' && byId('audible').checked){
      const until=Math.min(repeating?sec.end:S.total,beat+S.beatAt(.12,version));
      voices=voices.filter(v=>v.end>ctx.currentTime);
      while(tickCursor<ticks.length && ticks[tickCursor].beat<until){
        const tick=ticks[tickCursor++];
        const lag=S.seconds(tick.beat-beat,version);
        if(lag<-.07) continue;
        const when=ctx.currentTime+Math.max(.002,lag);
        voices.push({source:sound.schedule(ctx,tick,when),end:when+tick.duration+.005});
      }
    }
    draw();frame=requestAnimationFrame(loop);
  }
  function play(){
    if(playing){pause();return;}
    if(beat>=S.total)beat=0;
    repeatIndex=S.at(beat).e.section;
    if(ctx && byId('audible').checked) ctx.resume().catch(()=>write('notice','浏览器未能开启拍点音。'));
    resetClock();playing=true;draw();frame=requestAnimationFrame(loop);
  }
  byId('play').onclick=play;
  byId('prev').onclick=()=>{const e=S.at(beat).e;jump(beat>e.begin+.001?e.begin:S.events[Math.max(0,e.id-1)].begin)};
  byId('step').onclick=()=>jump(S.at(beat).e.end);
  byId('seek').oninput=()=>jump(Number(byId('seek').value));
  byId('tempo').onchange=()=>{version=byId('tempo').value;resetClock();draw()};
  byId('repeat').onchange=()=>{repeatIndex=S.at(beat).e.section;resetClock()};
  byId('audible').onchange=async()=>{
    if(!byId('audible').checked){silence();return;}
    try {
      const Audio=window.AudioContext||window.webkitAudioContext;
      ctx=ctx||new Audio();await ctx.resume();resetClock();write('notice','');
    } catch {byId('audible').checked=false;write('notice','浏览器未能开启拍点音，可以下载音轨。');}
  };
  byId('wav').onclick=()=>{
    const bytes=sound.wav(S,version), url=URL.createObjectURL(new Blob([bytes],{type:'audio/wav'}));
    const a=document.createElement('a');a.href=url;a.download='交班-'+S.tempos[version]+'bpm.wav';a.click();
    setTimeout(()=>URL.revokeObjectURL(url),10000);write('notice','已生成 '+S.tempos[version]+' BPM 的全曲 WAV 音轨。');
  };
  document.addEventListener('visibilitychange',()=>{if(document.hidden && playing)pause()});
  document.addEventListener('keydown',e=>{
    if(e.code==='Space' && (e.target===document.body||e.target===document.documentElement)){e.preventDefault();play();}
  });
  draw();
})();
