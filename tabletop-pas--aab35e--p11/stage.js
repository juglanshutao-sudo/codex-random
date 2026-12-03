'use strict';
(() => {
  const S=PasScore, sound=PasSound, byId=id=>document.getElementById(id);
  const clockValue=time=>Math.floor(time/60)+':'+String(Math.floor(time%60)).padStart(2,'0');
  let lesson=null;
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
    const current=S.at(beat), s=current.s;
    const finished=lesson && beat>=lesson.end;
    const e=finished?S.at(lesson.end-.000001).e:current.e;
    const sec=S.sections[e.section], reading=S.reading(beat);
    const shown=reduced.matches ? S.at(beat===S.total ? beat : Math.floor(beat*2)/2) : S.at(beat);
    byId('pen').setAttribute('transform','translate('+shown.s.x*10+' '+shown.s.y*10+') rotate('+shown.s.a+')');
    for(const h of ['L','R']){
      byId('hand'+h).setAttribute('transform','translate('+shown.hands[h][0]*10+' '+shown.hands[h][1]*10+')');
      byId('hand'+h).classList.toggle('touched',s[h]);
    }
    write('contact',S.contact(s));
    write('sectionno',String(e.section+1).padStart(2,'0')+' ／ 06');
    write('sectionname',sec.name);write('direction',sec.direction);
    write('count',String(reading.number));write('half',finished?'片段收束':reading.half);
    write('onset',finished?'—':S.count(e));write('move',finished?'接稳':beat===S.total?'终止':S.move(e));
    write('landmark',finished?S.contact(s)+'，另一只手停在歇点':S.landmark(e,s));
    for(const [h,id] of [['L','leftcue'],['R','rightcue']]) write(id,finished?(s[h]?'留在握点，片段结束':'手停歇点，片段结束'):S.cue(e,h));
    const next=S.events[e.id+1];
    write('next',finished?'练习片段结束':beat>=S.total?'全曲结束':next?(next.section!==e.section?S.sections[next.section].name+' · ':'')+S.count(next)+'拍 '+S.move(next):'四拍静止后收束');
    write('play',playing?'Ⅱ 暂停':finished?'↺ 再练':beat>=S.total?'↺ 重演':beat===0?'▶ 开演':'▶ 继续');byId('play').setAttribute('aria-pressed',String(playing));
    write('clock',clockValue(S.seconds(beat,version))+' / '+clockValue(S.seconds(S.total,version)));
    byId('seek').value=beat;
    byId('seek').setAttribute('aria-valuetext',sec.name+'，段内第 '+reading.number+' 拍，'+reading.half);
    byId('exitlesson').hidden=!lesson;byId('lessonstate').hidden=!lesson;byId('lessonhint').hidden=!lesson;
    for(const item of S.lessons) byId(item.id).setAttribute('aria-pressed',String(lesson===item));
    if(lesson){
      const overlap=lesson.release-lesson.touch;
      write('lessonstate',lesson.title+'练习 · '+(finished?'完成':playing?'示范中':'暂停'));
      const cue=finished?'接稳后可点「再练」或「回到全曲」。':beat<lesson.touch?'原持笔者留指，接手者等拍尾落指。':beat<lesson.release?'共握 '+overlap+' 拍，先别抽手。':'让手退至歇点，接手者按稳。';
      write('lessonhint',lesson.setup+' '+cue);
    }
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
    lesson=null;pause();beat=Math.max(0,Math.min(S.total,to));repeatIndex=S.at(beat).e.section;resetClock();draw();
  }
  function loop(now){
    if(!playing)return;
    const sec=S.sections[repeatIndex], repeating=byId('repeat').checked;
    let nextBeat=anchorBeat+S.beatAt((now-anchorTime)/1000,version);
    if(lesson && nextBeat>=lesson.end){beat=lesson.end;pause();return;}
    if(repeating && nextBeat>=sec.end){
      beat=sec.start+(nextBeat-sec.start)%(sec.end-sec.start);resetClock(now);nextBeat=beat;
    }
    if(nextBeat>=S.total){beat=S.total;pause();return;}
    beat=nextBeat;
    if(ctx && ctx.state==='running' && byId('audible').checked){
      const until=Math.min(lesson?lesson.end:repeating?sec.end:S.total,beat+S.beatAt(.12,version));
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
    if(lesson && beat>=lesson.end) beat=lesson.begin;
    else if(beat>=S.total)beat=0;
    repeatIndex=S.at(beat).e.section;
    if(ctx && byId('audible').checked) ctx.resume().catch(()=>write('notice','浏览器未能开启拍点音。'));
    resetClock();playing=true;draw();frame=requestAnimationFrame(loop);
  }
  for(const item of S.lessons) {
    byId(item.id).onclick=()=>{
      jump(item.begin);lesson=item;byId('repeat').checked=false;
      version='study';byId('tempo').value=version;play();
      byId('studio').scrollIntoView?.({block:'start',behavior:'instant'});
    };
  }
  byId('exitlesson').onclick=()=>jump(beat);
  byId('play').onclick=play;
  byId('prev').onclick=()=>{const e=S.at(beat).e;jump(beat>e.begin+.001?e.begin:S.events[Math.max(0,e.id-1)].begin)};
  byId('step').onclick=()=>jump(S.at(beat).e.end);
  byId('seek').oninput=()=>jump(Number(byId('seek').value));
  byId('tempo').onchange=()=>{version=byId('tempo').value;resetClock();draw()};
  byId('repeat').onchange=()=>{lesson=null;repeatIndex=S.at(beat).e.section;resetClock();draw()};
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
