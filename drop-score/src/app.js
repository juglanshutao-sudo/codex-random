(function () {
  'use strict';
  const $ = id => document.getElementById(id);
  const svgNS = 'http://www.w3.org/2000/svg';
  const model = DropEditor.create(DropLayouts);
  const motionQuery = matchMedia('(prefers-reduced-motion: reduce)');
  let selected = model.score.bars[0].id;
  let score, simulation, pcm, scoreDuration;
  let muted = false;
  let reduced = motionQuery.matches;
  let trail = true;
  let context, gain, source, animation;
  let run = null;
  let finished = false;
  let lastTime = null;
  let cursor = null;
  let emphasized = null;
  let markers = [];
  let dragged = false;

  const board = DropBoard.create($('board'), {
    select: selectBar,
    previewMove(id, x, y) {
      dragged = true;
      previewBar(id, { x, y });
    },
    commitMove(id, x, y) {
      dragged = false;
      model.updateBar(id, { x, y });
      refresh();
    },
    cancelMove() { dragged = false; refresh(); },
    nudge(id, dx, dy) {
      const bar = model.score.bars.find(b => b.id === id);
      if (bar) editBar(id, { x: bar.x + dx, y: bar.y + dy });
    },
    play: release
  });

  for (const layout of DropLayouts) $('layout').add(new Option(layout.name, layout.id));
  DropSound.pitches.forEach((note, index) => $('pitch').add(new Option(note, index)));

  function svgNode(name, attrs) {
    const node = document.createElementNS(svgNS, name);
    for (const [key, val] of Object.entries(attrs)) node.setAttribute(key, val);
    return node;
  }

  function drawRoll() {
    const roll = $('roll');
    const w = Math.max(120, roll.clientWidth);
    const h = roll.clientHeight || 46;
    const duration = scoreDuration;
    roll.setAttribute('viewBox', '0 0 ' + w + ' ' + h);
    const content = document.createDocumentFragment();
    const pos = t => 3 + t / duration * (w - 6);
    let lines = '';
    for (let t = 0; t < duration; t += 0.25) {
      const x = pos(t);
      const size = t % 1 === 0 ? 7 : 3;
      lines += 'M' + x + ' ' + (h - 1) + 'v-' + size;
    }
    content.append(svgNode('path', { d: lines, stroke: '#a4a999', fill: 'none', 'stroke-width': 1 }));
    content.append(svgNode('path', { d: 'M2 ' + (h - 1) + 'H' + (w - 2), stroke: '#b3b7a8' }));
    const labelEnds = [-Infinity, -Infinity];
    const description = [];
    markers = [];
    emphasized = null;
    for (const hit of simulation.hits) {
      const note = DropSound.pitches[hit.pitch];
      const x = pos(hit.t);
      const mark = svgNode('g', { 'data-hit': hit.barId, 'data-t': hit.t.toFixed(5) });
      const title = svgNode('title', {});
      title.textContent = note + ' · ' + hit.t.toFixed(3) + ' 秒';
      description.push(title.textContent);
      mark.append(title);
      const stemY = h - 9 - hit.strength * 9;
      mark.append(svgNode('path', { d: 'M' + x + ' ' + (h - 1) + 'V' + stemY, stroke: '#6a7064' }));
      mark.append(svgNode('circle', { cx: x, cy: stemY - 1, r: 3.5, fill: DropBoard.color(hit.pitch), stroke: '#343b30', 'stroke-width': 1 }));
      const lane = labelEnds.findIndex(end => end < x - 7);
      if (lane >= 0) {
        const label = svgNode('text', { x, y: lane ? 19 : 10, 'text-anchor': 'middle', fill: '#4e5549', 'font-family': 'monospace', 'font-size': 10 });
        label.textContent = note;
        mark.append(label);
        labelEnds[lane] = x + 8;
      }
      const ring = svgNode('circle', { cx: x, cy: stemY - 1, r: 6, fill: 'none', stroke: '#424a37', 'stroke-width': 1, visibility: 'hidden' });
      mark.append(ring);
      markers.push({ ring, label: mark.querySelector('text'), note });
      content.append(mark);
    }
    cursor = svgNode('line', { x1: 0, x2: 0, y1: 0, y2: h, stroke: '#9d441f', 'stroke-width': 1.5, visibility: 'hidden' });
    content.append(cursor);
    roll.replaceChildren(content);
    roll.setAttribute('aria-label', description.length ? '撞击时间：' + description.join('，') : '本次没有撞击');
    $('empty').hidden = simulation.hits.length > 0;
    $('hitCount').textContent = '预计 ' + simulation.hits.length + ' 击';
    nextMarker(0);
    $('runTime').textContent = duration.toFixed(2) + ' s';
    $('rollEnd').textContent = duration.toFixed(1) + ' s';
    if (finished) showComplete();
    else if (run && lastTime !== null) showFrame(lastTime);

  }

  function nextMarker(index) {
    if (emphasized === index) return;
    const before = markers[emphasized];
    if (before) {
      before.ring.setAttribute('visibility', 'hidden');
      if (before.label) { before.label.textContent = before.note; before.label.removeAttribute('font-weight'); }
    }
    const next = markers[index];
    if (next) {
      next.ring.setAttribute('visibility', 'visible');
      if (next.label) {
        next.label.textContent = (index + 1) + '·' + next.note;
        next.label.setAttribute('font-weight', 'bold');
      }
    }
    emphasized = index;
  }

  function showFrame(t) {
    lastTime = t;
    board.frame(t, reduced);
    if (t === null) {
      cursor?.setAttribute('visibility', 'hidden');
      $('hitCount').textContent = '预计 ' + simulation.hits.length + ' 击';
      nextMarker(0);
      return;
    }
    const next = simulation.hits.findIndex(hit => hit.t > t);
    const count = next === -1 ? simulation.hits.length : next;
    const countText = '已响 ' + count + ' / ' + simulation.hits.length + ' 击';
    if ($('hitCount').textContent !== countText) $('hitCount').textContent = countText;
    nextMarker(next);
    const x = 3 + (Math.max(120, $('roll').clientWidth) - 6) * Math.min(1, t / scoreDuration);
    cursor.setAttribute('x1', x);
    cursor.setAttribute('x2', x);
    cursor.setAttribute('visibility', reduced ? 'hidden' : 'visible');
  }

  function showComplete() {
    board.frame(scoreDuration, reduced);
    cursor?.setAttribute('visibility', 'hidden');
    nextMarker(-1);
    $('hitCount').textContent = '已响 ' + simulation.hits.length + ' 击';
    $('runState').textContent = '播放完毕';
  }

  function renderInspector() {
    const index = score.bars.findIndex(bar => bar.id === selected);
    const bar = score.bars[index];
    const color = DropBoard.color(bar.pitch);
    $('barName').textContent = '音条 ' + String(index + 1).padStart(2, '0') + ' · 音高';
    $('keyFace').setAttribute('fill', color);
    $('keyIcon').parentElement.style.setProperty('--selected', color);
    $('angle').value = bar.angle;
    $('pitch').value = bar.pitch;
    $('source').value = score.sourceX;
    $('layout').value = model.activeId;
    const percent = Math.round(score.sourceX / DropPhysics.constants.width * 100);
    $('sourceRead').textContent = percent + '%';
    $('source').setAttribute('aria-valuetext', '场宽的 ' + percent + '%');
    $('angleRead').textContent = (bar.angle > 0 ? '+' : '') + bar.angle + '°';
    $('angle').setAttribute('aria-valuetext', bar.angle + ' 度');
    for (const id of ['angle', 'source']) {
      const input = $(id);
      input.style.setProperty('--fill', (input.value - input.min) / (input.max - input.min) * 100 + '%');
    }
    $('undo').disabled = !model.canUndo;
    $('reset').disabled = !model.dirty;
    $('download').disabled = simulation.hits.length === 0;
    $('download').title = simulation.hits.length ? '下载当前谱面的 44.1 kHz WAV' : '发生碰撞后可导出 WAV';
    const problem = model.saveIssue || model.loadIssue;
    $('saveText').textContent = problem || (model.dirty ? '本谱改动已保存到本机' : '改动保存到本机');
    $('saveText').parentElement.classList.toggle('warn', Boolean(problem));
  }

  function refresh(next = model.score) {
    stop();
    score = next;
    $('notice').textContent = '';
    simulation = DropPhysics.simulate(score);
    scoreDuration = DropSound.frameCount(simulation.hits, simulation.duration) / DropSound.rate;
    pcm = null;
    board.render(score, simulation, selected, trail);
    renderInspector();
    drawRoll();
    showFrame(null);
  }

  function selectBar(id) {
    if (!score.bars.some(bar => bar.id === id)) return;
    selected = id;
    board.render(score, simulation, selected, trail);
    renderInspector();
  }

  function editBar(id, patch) {
    model.updateBar(id, patch);
    refresh();
  }

  function previewBar(id, patch) {
    const draft = model.score;
    draft.bars = draft.bars.map(bar => bar.id === id ? DropEditor.normalizeBar(bar, patch) : bar);
    refresh(draft);
  }

  function stepBar(delta) {
    const index = score.bars.findIndex(bar => bar.id === selected);
    selectBar(score.bars[(index + delta + score.bars.length) % score.bars.length].id);
  }

  function samples() {
    if (!pcm) pcm = DropSound.render(simulation.hits, simulation.duration);
    return pcm;
  }

  function setRunning(isPlaying) {
    $('release').setAttribute('aria-pressed', String(isPlaying));
    $('release').querySelector('use').setAttribute('href', isPlaying ? '#i-stop' : '#i-play');
    $('release').querySelector('span').textContent = isPlaying ? '停止播放' : '释放小球';
    $('runState').textContent = isPlaying ? '播放中' : '待释放';
    $('pilot').classList.toggle('on', isPlaying);
  }

  function stop() {
    run = null;
    finished = false;
    cancelAnimationFrame(animation);
    if (source) {
      source.stop();
      source.disconnect();
      source = null;
    }
    setRunning(false);
    if (simulation && cursor) showFrame(null);
  }

  async function release() {
    if (dragged) return;
    if (run) { stop(); return; }
    const session = { started: performance.now(), audioStart: null };
    run = session;
    finished = false;
    setRunning(true);
    $('notice').textContent = simulation.hits.length ? '' : '本次无撞击，可以移动发球口或音条再试。';
    const data = samples();
    try {
      const Audio = window.AudioContext || window.webkitAudioContext;
      if (!context) {
        context = new Audio();
        gain = context.createGain();
        gain.connect(context.destination);
      }
      if (context.state !== 'running') {
        let timeout;
        try {
          await Promise.race([context.resume(), new Promise((_, reject) => {
            timeout = setTimeout(() => reject(new Error('音频输出未就绪')), 1500);
          })]);
        } finally { clearTimeout(timeout); }
      }
      if (run !== session) return;
      gain.gain.value = muted ? 0 : 0.88;
      const buffer = context.createBuffer(1, data.length, DropSound.rate);
      buffer.copyToChannel(data, 0);
      source = context.createBufferSource();
      source.buffer = buffer;
      source.connect(gain);
      session.audioStart = context.currentTime;
      source.start();
    } catch {
      if (run !== session) return;
      $('notice').textContent = '声音输出暂不可用，可查看碰撞轨迹并导出 WAV。';
    }
    session.started = performance.now();
    function tick() {
      if (run !== session) return;
      const time = session.audioStart === null ? (performance.now() - session.started) / 1000 : context.currentTime - session.audioStart;
      if (time >= data.length / DropSound.rate) {
        stop();
        finished = true;
        showComplete();
        return;
      }
      showFrame(time);
      animation = requestAnimationFrame(tick);
    }
    tick();
  }

  $('pitch').addEventListener('change', () => editBar(selected, { pitch: Number($('pitch').value) }));
  $('angle').addEventListener('input', () => previewBar(selected, { angle: Number($('angle').value) }));
  $('angle').addEventListener('change', () => editBar(selected, { angle: Number($('angle').value) }));
  $('source').addEventListener('input', () => {
    const draft = model.score;
    draft.sourceX = Number($('source').value);
    refresh(draft);
  });
  $('source').addEventListener('change', () => { model.setSource(Number($('source').value)); refresh(); });
  $('layout').addEventListener('change', () => {
    model.select($('layout').value);
    selected = model.score.bars[0].id;
    refresh();
  });
  $('prevBar').onclick = () => stepBar(-1);
  $('nextBar').onclick = () => stepBar(1);
  $('undo').onclick = () => { model.undo(); refresh(); };
  $('reset').onclick = () => { model.reset(); refresh(); $('notice').textContent = '本谱已还原，可撤销这次操作。'; };
  $('release').onclick = release;
  $('download').onclick = () => {
    if (!simulation.hits.length) return;
    try {
      const wav = DropSound.toWav(samples());
      const url = URL.createObjectURL(new Blob([wav], { type: 'audio/wav' }));
      const link = document.createElement('a');
      link.href = url;
      link.download = '落音-' + DropLayouts.find(layout => layout.id === model.activeId).name + '.wav';
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 10000);
      $('notice').textContent = '已生成 WAV：' + link.download;
    } catch { $('notice').textContent = '浏览器未能生成下载文件，请重新导出。'; }
  };
  $('trail').onclick = () => {
    trail = !trail;
    $('trail').setAttribute('aria-checked', String(trail));
    board.render(score, simulation, selected, trail);
  };
  $('mute').onclick = () => {
    muted = !muted;
    if (gain) gain.gain.setTargetAtTime(muted ? 0 : 0.88, context.currentTime, 0.012);
    $('mute').setAttribute('aria-pressed', String(muted));
    $('mute').setAttribute('aria-label', muted ? '取消静音' : '静音');
    $('mute').querySelector('span').textContent = muted ? '已静音' : '声音开';
    $('mute').querySelector('use').setAttribute('href', muted ? '#i-muted' : '#i-sound');
  };
  $('help').onclick = () => { stop(); $('guide').showModal(); };
  $('guide').addEventListener('click', e => {
    if (e.target !== $('guide')) return;
    const box = $('guide').getBoundingClientRect();
    if (e.clientX < box.left || e.clientX > box.right || e.clientY < box.top || e.clientY > box.bottom) $('guide').close();
  });
  $('reduced').checked = reduced;
  $('reduced').onchange = () => { reduced = $('reduced').checked; };
  motionQuery.addEventListener('change', e => { reduced = e.matches; $('reduced').checked = reduced; });
  document.addEventListener('keydown', e => {
    if ($('guide').open || e.defaultPrevented || e.isComposing) return;
    if ((e.ctrlKey || e.metaKey) && !e.shiftKey && e.key.toLowerCase() === 'z') {
      if (model.canUndo) { e.preventDefault(); model.undo(); refresh(); }
      return;
    }
    if (e.code === 'Space' && !e.repeat && !e.target.closest('button,select,input,[role=button]')) {
      e.preventDefault();
      release();
    }
  });
  document.addEventListener('visibilitychange', () => { if (document.hidden && run) stop(); });
  refresh();
  new ResizeObserver(drawRoll).observe($('roll'));
})();
