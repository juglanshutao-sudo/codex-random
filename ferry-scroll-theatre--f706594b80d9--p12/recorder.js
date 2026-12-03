// The score stores the same discrete position changes that were shown on stage.
// A gap between two timestamps is a pause; a smaller next position is a rewind.
(() => {
  const get = id => document.getElementById(id);
  const record = get('rec-start'), play = get('rec-play'), open = get('rec-open');
  const save = get('rec-save'), file = get('rec-file'), seek = get('rec-seek');
  const status = get('rec-state'), chart = get('rec-chart'), timeLabel = get('rec-time');
  const rail = get('stage-action');
  const key = 'ferry-scroll.score.v1';
  const maxDuration = 3600000, maxEvents = 100000, maxBytes = 4 * 1024 * 1024;
  let take = null, draft = null, mode = 'idle', cursor = 0, epoch = 0, frame = 0;
  let nextEvent = 0, lastChart = 0, fileRequest = 0;

  const clock = ms => {
    const tenths = Math.floor(ms / 100);
    return Math.floor(tenths/600) + ':' + String(Math.floor(tenths/10)%60).padStart(2,'0') + '.' + tenths%10;
  };
  function validate(value) {
    if (!value || value.format !== 'ferry-scroll/1' || !Number.isInteger(value.duration_ms) ||
        value.duration_ms < 0 || value.duration_ms > maxDuration || !Array.isArray(value.events) ||
        !value.events.length || value.events.length > maxEvents) throw Error('不支持的手摇谱格式或长度');
    let last = -1;
    for (const point of value.events) {
      if (!Array.isArray(point) || point.length !== 2) throw Error('卷位记号损坏');
      const [t,x] = point;
      if (!Number.isInteger(t) || t <= last || t > value.duration_ms || !Number.isFinite(x) ||
          x < 0 || x > limit) throw Error('时间或卷位越界');
      last = t;
    }
    if (value.events[0][0] !== 0) throw Error('缺少开场卷位');
    return {format:'ferry-scroll/1',duration_ms:value.duration_ms,events:value.events};
  }
  function controls() {
    const busy = mode === 'recording';
    rail.hidden = !busy && mode !== 'playing' && status.textContent !== '已暂停';
    rail.textContent = busy ? '● 记录中 · 结束' : (mode === 'playing' ? 'Ⅱ 回放中 · 暂停' : '▶ 继续回放');
    record.textContent = busy ? '■ 结束记录' : (take ? '● 重新记录' : '● 开始记录');
    record.setAttribute('aria-pressed', String(busy));
    play.textContent = mode === 'playing' ? 'Ⅱ 暂停' : (cursor > 0 && take && cursor < take.duration_ms ? '▶ 继续回放' : '▶ 回放');
    play.disabled = !take || busy;
    save.disabled = !take || busy;
    open.disabled = busy;
    seek.disabled = busy || !take;
    chart.hidden = !draft && !take;
  }
  function updateTime(ms, duration) {
    seek.max = String(Math.max(1,duration));
    seek.value = String(ms);
    timeLabel.textContent = clock(ms) + ' / ' + clock(duration);
    const x = duration ? 760 * ms/duration : 0;
    get('playhead').setAttribute('x1', String(x));
    get('playhead').setAttribute('x2', String(x));
  }
  function draw(score) {
    if (!score) return;
    const d = Math.max(1,score.duration_ms);
    // A time bucket preserves min and max, including fast reversals, within each pixel.
    let path = '', column = -1, low = 0, high = 0, last = 0;
    const y = x => (88 - 86*x/limit).toFixed(2);
    function flush() {
      if (column < 0) return;
      if (!path) path = 'M0 ' + y(score.events[0][1]);
      path += 'H' + column + 'V' + y(low) + 'V' + y(high) + 'V' + y(last);
    }
    for (const [ms,pos] of score.events) {
      const x = Math.round(760 * ms/d);
      if (x !== column) { flush(); column=x;low=pos;high=pos; }
      else { low=Math.min(low,pos);high=Math.max(high,pos); }
      last=pos;
    }
    flush();
    get('trace').setAttribute('d',path+'H760');
  }
  function storeScore() {
    try { localStorage.setItem(key,JSON.stringify(take)); return true; }
    catch { return false; }
  }
  function stopFrame() { cancelAnimationFrame(frame);frame=0;mode='idle'; }
  function locate(ms) {
    cursor=Math.min(take.duration_ms,Math.max(0,ms));
    let a=0,b=take.events.length;
    while(a<b) {
      const mid=Math.floor((a+b)/2);
      if(take.events[mid][0]<=cursor) a=mid+1; else b=mid;
    }
    nextEvent=a;
    moveTo(take.events[a-1][1],'score');
    updateTime(cursor,take.duration_ms);
  }
  function finishRecord(message) {
    draft.duration_ms=Math.min(maxDuration,Math.round(performance.now()-epoch));
    take=draft;draft=null;
    stopFrame();cursor=take.duration_ms;
    draw(take);updateTime(cursor,take.duration_ms);
    const saved=storeScore();
    status.textContent=message || (saved?'已记录 · '+clock(take.duration_ms):'已记录，请导出保存');
    controls();
  }
  function tick(now) {
    const elapsed=Math.max(0,Math.round(now-epoch));
    if(mode==='recording') {
      draft.duration_ms=Math.min(maxDuration,elapsed);
      if(elapsed>=maxDuration) {finishRecord('已达一小时，手摇谱已完成');return;}
      if(now-lastChart>140) {draw(draft);updateTime(elapsed,elapsed);lastChart=now;}
    } else if(mode==='playing') {
      cursor=Math.min(take.duration_ms,elapsed);
      const previous=nextEvent;
      while(nextEvent<take.events.length && take.events[nextEvent][0]<=cursor) nextEvent++;
      if(previous!==nextEvent) moveTo(take.events[nextEvent-1][1],'score');
      updateTime(cursor,take.duration_ms);
      if(cursor===take.duration_ms) {
        stopFrame();status.textContent='演出结束';controls();return;
      }
    } else return;
    frame=requestAnimationFrame(tick);
  }
  window.addEventListener('ferry-move',event=>{
    if(mode==='playing') {stopFrame();status.textContent='已转为手动';controls();}
    if(mode!=='recording') return;
    const ms=Math.min(maxDuration,Math.round(performance.now()-epoch));
    const value=Math.round(event.detail*1000)/1000;
    const last=draft.events[draft.events.length-1];
    if(last[1]===value)return;
    if(ms===last[0]) last[1]=value;
    else draft.events.push([ms,value]);
    if(draft.events.length>=maxEvents)finishRecord('已到记号上限，手摇谱已完成');
  });
  record.addEventListener('click',()=>{
    fileRequest++;
    if(mode==='recording') {finishRecord();return;}
    stopFrame();mode='recording';epoch=performance.now();lastChart=0;
    draft={format:'ferry-scroll/1',duration_ms:0,events:[[0,Math.round(position*1000)/1000]]};
    status.textContent='记录中';controls();aperture.closest('.cabinet').scrollIntoView({block:'start'});draw(draft);updateTime(0,0);
    frame=requestAnimationFrame(tick);
  });
  play.addEventListener('click',()=>{
    fileRequest++;
    if(mode==='playing') {stopFrame();status.textContent='已暂停';controls();return;}
    if(!take)return;
    if(cursor>=take.duration_ms)cursor=0;
    locate(cursor);mode='playing';epoch=performance.now()-cursor;
    status.textContent='回放中';controls();aperture.closest('.cabinet').scrollIntoView({block:'start'});frame=requestAnimationFrame(tick);
  });
  rail.addEventListener('click',()=>{ if(mode==='recording')record.click();else play.click(); });
  seek.addEventListener('input',()=>{
    if(!take || mode==='recording')return;
    stopFrame();locate(Number(seek.value));status.textContent='已定位';controls();
  });
  save.addEventListener('click',()=>{
    if(!take)return;
    const url=URL.createObjectURL(new Blob([JSON.stringify(take)+'\n'],{type:'application/json'}));
    const link=document.createElement('a');link.href=url;link.download='my-performance.ferry.json';
    document.body.append(link);link.click();link.remove();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  });
  open.addEventListener('click',()=>file.click());
  file.addEventListener('change',async()=>{
    const selected=file.files[0];file.value='';if(!selected)return;
    const id=++fileRequest;
    try {
      if(selected.size>maxBytes)throw Error('文件超过 4 MB');
      const score=validate(JSON.parse(await selected.text()));
      if(id!==fileRequest || mode==='recording')return;
      stopFrame();take=score;locate(0);draw(take);const saved=storeScore();
      status.textContent=saved?'已打开 · '+clock(take.duration_ms):'已打开，仅本次可用';controls();
    } catch(error) {
      if(id===fileRequest)status.textContent='无法打开 · '+(error instanceof SyntaxError?'JSON 格式错误':error.message);
    }
  });
  document.addEventListener('visibilitychange',()=>{
    if(document.hidden && mode==='playing'){stopFrame();status.textContent='已暂停';controls();}
  });
  try {
    const raw=localStorage.getItem(key);
    if(raw){take=validate(JSON.parse(raw));draw(take);locate(0);status.textContent='上次的手摇谱';}
  } catch {take=null;}
  controls();
})();
