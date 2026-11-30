(() => {
  "use strict";
  const el = id => document.getElementById(id);
  const key = "sounding-isles.voyage.1";
  const directions = ["北", "东北", "东", "东南", "南", "西南", "西", "西北"];
  const blank = () => Voyage.create(crypto.getRandomValues(new Uint32Array(1))[0]);
  let saved;
  try { saved = JSON.parse(localStorage.getItem(key)); } catch {}
  let state = saved && Voyage.valid(saved.game) ? saved.game : blank();
  state.pingAt = 0;
  let muted = saved?.muted === true;
  let visual = saved?.visual !== false;
  let lastHeard = saved?.heard || "";
  let audioTicket = 0;
  let transient = "";
  let frame = 0;
  let diskOK = true;
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const chart = el("chart");
  const wave = el("wave");
  const dialog = el("dialog");
  FogRadio.setMuted(muted);
  const station = () => state.stations[state.activeIndex];
  const positionKey = () => [state.seed, state.activeIndex, state.ship.x, state.ship.y].join("/");
  const hasSignal = () => !state.complete && lastHeard === positionKey();
  const headingText = n => String(Math.round(n) % 360).padStart(3, "0") + "° " + directions[Math.round(n / 45) % 8];
  const sheetNo = () => state.seed.toString(16).toUpperCase().padStart(8,"0");

  function persist() {
    try {
      localStorage.setItem(key, JSON.stringify({game: state, muted, visual, heard:lastHeard}));
      diskOK = true;
    } catch { diskOK = false; }
  }

  function nextStep() {
    if (state.complete) return "三座灯塔已归位。打开航海日志，带走这次航行的海图。";
    if (state.pin && state.observations.length >= 2) return "标记已落在海图上。可以调整落点，然后确认塔位。";
    if (state.observations.length >= 2) return "在虚线的前方找交点，点击交点标记塔位。两线太平时，可换位置再测。";
    if (state.observations.length === 1) {
      const first = state.observations[0];
      if (Math.hypot(first.x - state.ship.x, first.y - state.ship.y) < 70)
        return "第一条方位线已记下。把船首转向虚线侧面，前进两程，再测一次。";
      return "已换到新的船位。在这里再听一次雾号，转向声源，记录第二条线。";
    }
    return hasSignal() ? "让号声对准船首，再按「记录方位」，海图就会多一条测向线。" : "先按「监听雾号」，听听这声雾号从哪边来。";
  }

  function cueText() {
    if (state.complete) return "最后一声雾号落下，三盏灯都有了名字。";
    if (!hasSignal()) return state.observations.length ? "船位已改变，等待重新监听。" : "接收机待命。戴上耳机，听辨左右。";
    if (!visual && !muted) return "已收到雾号。转动船舵，比较两耳的响度。";
    const c = Voyage.peek(state);
    if (c.aligned) return "听感 · 船首附近，两耳接近平衡。可以记录。";
    return "听感 · " + c.sector + "，" + c.level + "。";
  }

  function render() {
    const s = station();
    const finished = state.complete;
    const count = state.stations.filter(item => item.found).length;
    el("mute-text").textContent = muted ? "已静音" : "声音开";
    el("mute").setAttribute("aria-pressed", String(muted));
    el("mute").setAttribute("aria-label", muted ? "开启声音" : "切换静音");
    el("sheet-no").textContent = "№ " + sheetNo();
    el("heading").textContent = headingText(state.ship.heading);
    el("signal-label").textContent = finished ? "航区状态" : "搜寻呼号";
    el("signal-id").textContent = finished ? "全域点亮" : s.code;
    el("frequency").textContent = finished ? "■ ■ ■" : s.frequency;
    el("signature").textContent = finished ? "三座灯塔已定位" : "号型  " + s.signature;
    el("visual").checked = visual || muted;
    el("visual").disabled = muted || finished;
    el("cue").textContent = cueText();
    el("record").disabled = !hasSignal();
    for (const id of ["listen","left","right","sail"]) el(id).disabled = finished;
    el("log-count").textContent = count + " / 3";
    el("progress-marks").replaceChildren(...state.stations.map((item,i) => {
      const mark = document.createElement("span");
      mark.className = item.found ? "found" : i === state.activeIndex ? "active" : "";
      mark.setAttribute("aria-hidden","true");
      return mark;
    }));
    el("confirm").hidden = !state.pin || state.observations.length < 2 || finished;
    el("chart-hint").textContent = transient || nextStep();
    el("step-note").textContent = transient || (finished ? "本次测绘已完成。" : state.observations.length ? nextStep() : "每次转舵 15°。前进会留下新的船位。");
    requestDraw();
  }

  function drawWave(now) {
    const box = wave.getBoundingClientRect();
    if (!box.width || !box.height) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = box.width, h = box.height;
    const px = Math.round(w * dpr), py = Math.round(h * dpr);
    if (wave.width !== px || wave.height !== py) { wave.width = px; wave.height = py; }
    const ctx = wave.getContext("2d");
    ctx.setTransform(dpr,0,0,dpr,0,0);
    ctx.fillStyle="#102824"; ctx.fillRect(0,0,w,h);
    ctx.strokeStyle="rgba(155,192,170,.12)"; ctx.lineWidth=1;
    ctx.beginPath();
    for (let x = 0.5; x < w; x += 16) { ctx.moveTo(x,0); ctx.lineTo(x,h); }
    for (let y = Math.round(h/2)%12 +.5; y<h; y+=12) {ctx.moveTo(0,y);ctx.lineTo(w,y);}
    ctx.stroke();
    const elapsed = state.pingAt ? now - state.pingAt : 1e5;
    const live = elapsed >= 0 && elapsed < 2120 && !state.complete;
    const index = Math.min(state.activeIndex,2);
    const pulses = index === 0 ? [[.17,.83]] : index === 1 ? [[.20,.40],[.59,.79]] : [[.11,.30],[.46,.90]];
    ctx.strokeStyle = state.complete ? "#839a8b" : live ? "#f5c38e" : "#93bba6";
    ctx.lineWidth = 1.45;
    const mid = h/2;
    ctx.beginPath();
    for(let x=0; x<=w; x+=.7) {
      const t = x/w;
      let envelope = 0;
      for (const [start,end] of pulses) if (t>start && t<end) {
        const u = (t-start)/(end-start);
        envelope = Math.min(1,u*6,(1-u)*5) * (.74+.22*Math.sin(u*Math.PI));
      }
      const phase = live && !reducedMotion.matches ? elapsed*.017 : 0;
      const carrier = Math.sin(t*(index+5)*Math.PI*12+phase) + .20*Math.sin(t*151+phase/2);
      const y = mid + (state.complete ? 0 : envelope*carrier*h*.29);
      if (x===0) ctx.moveTo(x,y); else ctx.lineTo(x,y);
    }
    ctx.stroke();
    if(live && !reducedMotion.matches) {
      const x = (elapsed / 2120) * w;
      ctx.fillStyle = "#d89c69";ctx.fillRect(x,3,1.2,h-6);
    }
  }

  function requestDraw() {
    if (!frame) frame = requestAnimationFrame(draw);
  }
  function draw(now) {
    frame = 0;
    SoundChart.draw(chart, reducedMotion.matches ? {...state, pingAt:0} : state, now);
    drawWave(now);
    const receiving = state.pingAt > 0 && now - state.pingAt < 2120;
    el("listen").classList.toggle("receiving", receiving);
    if (state.pingAt > 0 && now - state.pingAt < (reducedMotion.matches ? 2120 : 3400) && !document.hidden) requestDraw();
  }

  async function emitSignal(cue) {
    const ticket = ++audioTicket;
    if (muted || !cue) return;
    const index = state.activeIndex;
    const enabled = await FogRadio.enable();
    if (ticket !== audioTicket || document.hidden) return;
    if (enabled) await FogRadio.playSignal({stationIndex:index, bearing:cue.bearing, heading:cue.heading, distance:cue.distance});
    else {
      muted = true;
      FogRadio.setMuted(true);
      transient = "当前浏览器未能播放声音。接收机已打开文字听感，可以继续测向。";
      persist(); render();
    }
  }
  function stopSignal() { audioTicket++; FogRadio.stop(); state.pingAt = 0; }
  function listen() {
    if (state.complete) return;
    const cue = Voyage.listen(state);
    lastHeard = positionKey();
    state.pingAt = performance.now();
    transient = "";
    emitSignal(cue);
    persist(); render();
  }
  function turn(delta) {
    if (state.complete) return;
    Voyage.turn(state,delta);
    transient = "";
    if (hasSignal()) {
      state.pingAt = performance.now();
      emitSignal(Voyage.peek(state));
    }
    persist(); render();
  }
  function sail() {
    if (state.complete) return;
    const result = Voyage.sail(state);
    if (result.ok) { stopSignal(); lastHeard = ""; }
    transient = result.ok ? "" : result.reason;
    persist(); render();
  }
  function record() {
    if (!hasSignal()) return;
    const result = Voyage.record(state);
    transient = result.ok ? "" : (!visual && !muted && !Voyage.peek(state).aligned ? "船首与声源仍有偏差，请转舵后再试。" : result.reason);
    persist(); render();
  }

  function mark(point) {
    if (state.complete || !point || point.inside === false) return;
    if (state.observations.length < 2) {
      transient = "要在不同船位记下两条方位线，才能标记塔位。"; render(); return;
    }
    state.pin = {x:Math.max(0,Math.min(1000,point.x)),y:Math.max(0,Math.min(700,point.y))};
    transient = "";
    persist(); render();
  }
  function locate() {
    if (!state.pin || state.complete) return;
    const index = state.activeIndex;
    const result = Voyage.locate(state,state.pin);
    if (result.ok) {
      stopSignal();
      lastHeard = "";
      if (!muted) {
        const ticket = audioTicket;
        FogRadio.enable().then(ready => { if (ticket===audioTicket && ready) FogRadio.discover(index); });
      }
      transient = "";
    } else transient = result.reason;
    persist(); render();
    if (result.ok) receipt(result.station || state.stations[index]);
  }

  function exportMap() {
    const a = document.createElement("a");
    a.download = "盲听群岛-航图-" + sheetNo() + ".png";
    a.href = SoundChart.exportChart(state);
    document.body.append(a); a.click(); a.remove();
  }
  function paragraph(text, cls) {
    const p = document.createElement("p");
    if (cls) p.className = cls;
    p.textContent = text;
    return p;
  }
  function action(label, callback, primary=false) {
    const b = document.createElement("button");
    b.type = "button"; b.textContent = label; b.className = primary ? "primary" : "secondary";
    b.addEventListener("click", callback);
    return b;
  }
  function showSheet(title,nodes,buttons) {
    el("dialog-title").textContent = title;
    el("dialog-body").replaceChildren(...nodes);
    el("dialog-actions").replaceChildren(...buttons);
    if (!dialog.open) dialog.showModal();
    (el("dialog-actions").querySelector(".primary") || el("dialog-close")).focus({preventScroll:true});
  }
  function crossing() {
    // Pick the most distinct pair of forward bearings actually drawn on the chart.
    let best = null, separation = 0.035;
    const rays = state.observations.map(ob => {
      const a = ob.bearing * Math.PI / 180;
      return {...ob, dx:Math.sin(a), dy:-Math.cos(a)};
    });
    for (let i = 0; i < rays.length; i++) for (let j = i+1; j < rays.length; j++) {
      const a = rays[i], b = rays[j], det = a.dx*b.dy - a.dy*b.dx;
      if (Math.abs(det) <= separation) continue;
      const dx = b.x-a.x, dy = b.y-a.y;
      const t = (dx*b.dy-dy*b.dx)/det, u = (dx*a.dy-dy*a.dx)/det;
      if (t < 0 || u < 0) continue;
      const x = a.x+t*a.dx, y = a.y+t*a.dy;
      if (x<0 || x>1000 || y<0 || y>700) continue;
      best = {x,y}; separation = Math.abs(det);
    }
    return best;
  }
  function coordinates(p) { return "横 " + Math.round(p.x) + "，纵 " + Math.round(p.y); }
  function readChart() {
    const p = crossing();
    const nodes = [paragraph("海图左上角为原点，向东横坐标增大，向南纵坐标增大。"),
      paragraph("船位：" + coordinates(state.ship) + "。船首 " + headingText(state.ship.heading) + "。", "note")];
    state.observations.forEach((ob,i)=>nodes.push(paragraph("方位线 " + (i+1) + " 从" + coordinates(ob) + "出发，指向 " + ob.bearing + "°。")));
    if (state.pin) nodes.push(paragraph("当前图针：" + coordinates(state.pin) + "。"));
    const actions = [action("回到海图",()=>dialog.close())];
    if (p) {
      nodes.push(paragraph("两条方位线的估计交点：" + coordinates(p) + "。"));
      actions.push(action("在交点落针",()=>{mark(p);dialog.close();el("confirm").focus();},true));
    } else if (!state.complete) nodes.push(paragraph(state.observations.length < 2 ? "记下两条方位线后，读图尺可以读出交点、协助落针。" : "目前读不到可靠交点。请把船横向多开一段再测。"));
    showSheet("读图尺",nodes,actions);
  }
  function manual() {
    showSheet("航行手册",[
      paragraph("三座灯塔各有一种雾号。每次只接收一个呼号，从两个不同的船位听同一座塔，就能找出它的位置。"),
      paragraph("一　听声转舵","note"),paragraph("按「监听雾号」，转舵后会再响一遍。右耳更响就向右转，左耳更响就向左转。船尾的声音也可能居中，但更闷、更轻；把清楚的号声对准船首。用扬声器或静音时，可看「显示听感」。"),
      paragraph("二　横移再测","note"),paragraph("对准后按「记录方位」。转约 90°，横着开两程，再监听、对准并记录。两个船位隔得越开，通常越容易看清交点。"),
      paragraph("三　在海图上落针","note"),paragraph("点击两条方位虚线的交点，再按「确认塔位」。测向有少量误差，交点附近都可以尝试。也可使用「读图尺」读出两条线的交点，再落针。"),
      paragraph("键盘：A / D 转舵，Shift 加 A / D 转 90°，W 前进，L 监听，R 记录。在海图上用方向键移针，Shift 可加速，回车确认。","keys")
    ],[action("回到船上",()=>dialog.close(),true)]);
  }
  function receipt(item) {
    const entries = [
      paragraph(item.code + "　·　" + item.signature, "note"),
      paragraph("“" + item.quote + "”","letter"),
      paragraph("—— " + item.name + "值班记录","keys")
    ];
    if (state.complete) entries.push(paragraph("三处塔位已落在海图上。你可以带走整张海图，也可以在日志里重读三段记录。"));
    showSheet(item.name + "来信",entries,state.complete
      ? [action("航海日志",journal),action("保存航图 PNG",exportMap,true)]
      : [action("接收下一座灯塔",()=>dialog.close(),true)]);
  }
  function journal() {
    const nodes = [paragraph("海图 № " + sheetNo() + "　·　前进 " + state.stats.sails + " 程　·　监听 " + state.stats.listens + " 次","keys")];
    state.stations.forEach((s,i)=>{
      const block = document.createElement("section"); block.className="entry";
      const h = document.createElement("h3");
      h.textContent = s.found ? s.name + "　" + s.code : "未定位　" + s.code;
      block.append(h,paragraph(s.found ? "“" + s.quote + "”" : (i === state.activeIndex ? "接收机正守听这个频段。" : "等待前一座灯塔归位。")));
      nodes.push(block);
    });
    nodes.push(paragraph(diskOK ? "本次航程保存在当前浏览器中。" : "当前浏览器无法保存进度。请在关闭前导出海图。","keys"));
    showSheet("航海日志",nodes,[action("回到海图",()=>dialog.close()),action("保存航图 PNG",exportMap,true)]);
  }
  function newVoyage() {
    showSheet("换一片海域",[
      paragraph("新海域会有另一组塔位，并替换这次航程。你可以先把当前海图保存下来。")
    ],[action("保存当前海图",exportMap),action("保留此航程",()=>dialog.close()),action("开始新航程",()=>{
      stopSignal(); let candidate = blank(); if(candidate.seed===state.seed) candidate=Voyage.create((state.seed+1)>>>0);
      state = candidate; lastHeard = ""; transient = ""; persist(); dialog.close(); render();window.scrollTo({top:0,behavior:"instant"});
    },true)]);
  }

  el("listen").onclick=listen; el("record").onclick=record; el("left").onclick=()=>turn(-15); el("right").onclick=()=>turn(15); el("sail").onclick=sail;
  el("read-chart").onclick=readChart; el("manual").onclick=manual; el("journal").onclick=journal; el("restart").onclick=newVoyage; el("confirm").onclick=locate; el("dialog-close").onclick=()=>dialog.close();
  el("mute").onclick=()=>{
    muted=!muted; transient=""; stopSignal(); FogRadio.setMuted(muted);
    if (!muted && hasSignal()) { state.pingAt=performance.now();emitSignal(Voyage.peek(state)); }
    persist();render();
  };
  el("visual").onchange=()=>{visual=el("visual").checked;persist();render();};
  chart.addEventListener("click",event=>mark(SoundChart.toWorld(chart,event.clientX,event.clientY)));
  chart.addEventListener("keydown",event=>{
    if(event.key==="Enter") {event.preventDefault();locate();return;}
    const vectors = {ArrowRight:[1,0],ArrowLeft:[-1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
    const vector = vectors[event.key];
    if(!vector) return;
    event.preventDefault();const p=state.pin || state.ship;const step=event.shiftKey?50:10;
    mark({x:p.x+vector[0]*step,y:p.y+vector[1]*step});
  });
  document.addEventListener("keydown",event=>{
    if (dialog.open || event.repeat || event.ctrlKey || event.altKey || event.metaKey || /INPUT|TEXTAREA|SELECT/.test(event.target.tagName)) return;
    const callbacks={a:()=>turn(event.shiftKey?-90:-15),d:()=>turn(event.shiftKey?90:15),w:sail,l:listen,r:record};
    const callback=callbacks[event.key.toLowerCase()]; if(callback){event.preventDefault();callback();}
  });
  document.addEventListener("visibilitychange",()=>{if(document.hidden){stopSignal();}else requestDraw();});
  window.addEventListener("resize",requestDraw);
  if(window.ResizeObserver) { const observer=new ResizeObserver(requestDraw);observer.observe(chart);observer.observe(wave);}
  persist(); render();
})();
