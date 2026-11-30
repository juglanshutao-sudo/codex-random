(() => {
  'use strict';

  const $ = id => document.getElementById(id);
  const motion = window.ShadowMotion;
  const figures = window.ShadowPuppets;
  const art = window.ShadowScenery;
  const icons = {
    book: '<path d="M3 5.5c3.5-1.3 6.2-.9 9 1 2.8-1.9 5.5-2.3 9-1v13c-3.5-1.1-6.1-.8-9 1.1-2.9-1.9-5.5-2.2-9-1.1zM12 6.5v13"/>',
    export: '<path d="M12 3v12m-4-4 4 4 4-4M4 15v5h16v-5"/>',
    layers: '<path d="M3 7.5 12 3l9 4.5-9 4.5zM3 12l9 4.5 9-4.5M3 16.5l9 4.5 9-4.5"/>',
    play: '<path d="M7 3.8v16.4L20 12Z" fill="currentColor" stroke="none"/>',
    pause: '<path d="M7.5 5v14M16.5 5v14" stroke-width="4"/>',
    loop: '<path d="M4.5 11V8.5A2.5 2.5 0 0 1 7 6h12m-3-3 3 3-3 3M19.5 13v2.5A2.5 2.5 0 0 1 17 18H5m3 3-3-3 3-3"/>',
    expand: '<path d="M9 4H4v5m11-5h5v5M4 15v5h5m11-5v5h-5"/>',
    collapse: '<path d="M4 9h5V4m6 0v5h5M9 20v-5H4m11 5v-5h5"/>',
    joint: '<circle cx="6" cy="17" r="3"/><circle cx="12" cy="7" r="2.7"/><circle cx="20" cy="11" r="1.8"/><path d="m7.5 14.4 3.3-5.2m3.7-.8 3.9 1.8M7.6 19.4 11 22"/>',
    drag: '<path d="M12 2v20M2 12h20M9 5l3-3 3 3M9 19l3 3 3-3M5 9l-3 3 3 3m14-6 3 3-3 3"/>',
    film: '<rect x="3" y="4" width="18" height="16" rx="1"/><path d="M7 4v16m10-16v16M3 9h4m-4 6h4m10-6h4m-4 6h4"/>',
    undo: '<path d="m8 5-5 5 5 5m-5-5h10a6 6 0 0 1 6 6v2"/>',
    redo: '<path d="m16 5 5 5-5 5m5-5H11a6 6 0 0 0-6 6v2"/>',
    addframe: '<path d="m10 3 8 8-8 8-8-8zM18 15v7m-3.5-3.5h7"/>',
    trash: '<path d="M4 6h16M8 6V3h8v3m-10 0 1 15h10l1-15M10 10v7m4-7v7"/>',
    disk: '<path d="M3.5 4h14l3 3v13.5h-17zM7 4v5h9V4m-9 16v-7h10v7"/>',
    close: '<path d="m5 5 14 14M19 5 5 19"/>',
    picture: '<rect x="3" y="4" width="18" height="16" rx="1"/><circle cx="8" cy="9" r="1.5"/><path d="m4 18 6-6 3 3 3-5 5 7"/>',
    check: '<path d="m4 12 5 5L20 6"/>'
  };
  function icon(name) {
    return '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">' + icons[name] + '</svg>';
  }
  document.querySelectorAll('[data-icon]').forEach(el => { el.outerHTML = icon(el.dataset.icon); });

  const cast = ['monkey', 'princess'];
  const acts = ['壹折', '贰折', '叁折'];
  const parameters = [
    ['x', '左右站位', 150, 850, ''], ['y', '上下站位', 350, 445, ''],
    ['body', '俯仰', -24, 24, '°'], ['arm', '扬臂', -65, 65, '°'], ['elbow', '屈肘', -70, 70, '°']
  ];
  const backgrounds = new Map();
  const sessionScenes = new Map();
  const histories = new Map();
  const saveResults = new Map();
  let scene;
  let actor = 'monkey';
  let time = 0;
  let playing = false;
  let looping = true;
  let animation = 0;
  let startClock = 0;
  let editBefore = null;
  let undoStack = [];
  let redoStack = [];
  let drag = null;
  let toastTimer;
  let downloadURL = '';
  let exporting = false;
  let exportSelection;
  let frameThumbs = new Map();
  let optionURLs = [];
  const neutral = { x: 0, y: 0, body: 0, arm: 0, elbow: 0 };
  const clamp = (value, min, max) => Math.min(max, Math.max(min,value));
  const roundTime = t => Math.round(t * 10) / 10;
  const sceneInfo = id => motion.scenes.find(item => item.id === id);
  const currentIndex = () => scene.frames.findIndex(f => Math.abs(f.time - time) < .001);

  function notice(message) {
    $('notice').textContent = message;
    $('notice').classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => $('notice').classList.remove('show'), 1800);
  }
  function background(id) {
    if (!backgrounds.has(id)) backgrounds.set(id,art.backdrop(id));
    return backgrounds.get(id);
  }
  function sceneSVG(doc, t, detail = false) {
    const poses = motion.sample(doc,t);
    let viewBox = '0 0 1000 490';
    if (detail) {
      // A closer shot makes small joint changes legible on the contact sheet.
      const left = Math.min(poses.monkey.x, poses.princess.x) - 142;
      const right = Math.max(poses.monkey.x, poses.princess.x) + 142;
      const width = Math.min(1000,Math.max(725,right - left));
      const height = width * .49;
      const x = clamp((left + right - width) / 2,0,1000 - width);
      const y = clamp(Math.max(poses.monkey.y,poses.princess.y) + 10 - height,0,490 - height);
      viewBox = [x,y,width,height].join(' ');
    }
    return '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="490" viewBox="' + viewBox + '">' +
      background(doc.id) + cast.map(id => figures.render(id,poses[id])).join('') + '</svg>';
  }
  function imageURL(doc,t,detail = false) {
    return URL.createObjectURL(new Blob([sceneSVG(doc,t,detail)],{type:'image/svg+xml;charset=utf-8'}));
  }
  function rangeFill(input) {
    const percentage = (Number(input.value) - Number(input.min)) / (Number(input.max) - Number(input.min));
    input.style.setProperty('--fill', (percentage * 100) + '%');
  }

  const fields = parameters.map(([key, label, min, max, unit]) => {
    const wrap = document.createElement('label');
    wrap.className = 'parameter';
    wrap.htmlFor = 'pose-' + key;
    wrap.innerHTML = '<span class="param-head"><span>' + label + '</span><output aria-hidden="true"></output></span>' +
      '<input type="range" id="pose-' + key + '" aria-label="' + label + '" step="1" min="' + min + '" max="' + max + '">';
    $('pose-controls').append(wrap);
    const input = wrap.querySelector('input');
    input.addEventListener('input', () => {
      const value = Number(input.value);
      beginEdit();
      const poses = motion.sample(scene,time);
      poses[actor][key] = value;
      motion.upsertFrame(scene,time,poses);
      paint();
    });
    input.addEventListener('change', finishEdit);
    input.addEventListener('blur', finishEdit);
    return {key, unit, input, output:wrap.querySelector('output')};
  });

  const liveFigures = {};
  for (const id of cast) {
    const group = document.createElementNS('http://www.w3.org/2000/svg','g');
    group.dataset.figure = id;
    group.innerHTML = figures.render(id, neutral);
    liveFigures[id] = group;
    $('actors').append(group);
    const crop = id === 'monkey' ? '-50 -278 95 95' : '-54 -295 100 100';
    document.querySelector('.portrait.' + id).innerHTML = '<svg viewBox="' + crop + '" aria-hidden="true">' + figures.render(id,neutral) + '</svg>';
  }
  function paint() {
    const poses = motion.sample(scene,time);
    for (const id of cast) figures.update(liveFigures[id], id, poses[id]);
    for (const {key,unit,input,output} of fields) {
      const value = Math.round(poses[actor][key]);
      input.value = value;
      output.textContent = (value > 0 && unit ? '+' : '') + value + unit;
      rangeFill(input);
    }
    $('time-now').textContent = time.toFixed(1);
    $('scrubber').value = time;
    rangeFill($('scrubber'));
    const at = currentIndex();
    [...$('frame-list').children].forEach((el,i) => el.setAttribute('aria-current', String(i === at)));
    $('delete-frame').disabled = playing || at <= 0 || at === scene.frames.length - 1;
    $('add-frame').disabled = playing || at >= 0;
    $('add-frame').title = at >= 0 ? '此刻已有关键帧' : '在当前时刻插入关键帧';
  }

  function refreshFrames() {
    const next = new Map();
    const row = document.createDocumentFragment();
    for (const f of scene.frames) {
      const key = scene.id + ':' + JSON.stringify(f);
      const url = frameThumbs.get(key) || imageURL(scene,f.time,true);
      next.set(key,url);
      const b = document.createElement('button');
      b.className = 'frame';
      b.title = f.time.toFixed(1) + ' 秒';
      b.setAttribute('aria-label', b.title + '关键帧');
      b.dataset.time = f.time;
      b.innerHTML = '<img alt="" draggable="false"><span class="frame-meta"><span>' + f.time.toFixed(1) + ' s</span><span class="frame-diamond"></span></span>';
      b.firstChild.src = url;
      row.append(b);
    }
    const focusedTime = document.activeElement?.closest('.frame')?.dataset.time;
    $('frame-list').replaceChildren(row);
    if (focusedTime !== undefined) {
      $('frame-list').querySelector('[data-time="' + focusedTime + '"]')?.focus({preventScroll:true});
    }
    for (const [key,url] of frameThumbs) if (!next.has(key)) URL.revokeObjectURL(url);
    frameThumbs = next;
    $('frame-count').textContent = scene.frames.length + ' 帧';
    $('undo').disabled = !undoStack.length;
    $('redo').disabled = !redoStack.length;
    paint();
  }
  function persist() {
    sessionScenes.set(scene.id, scene);
    const ok = motion.saveScene(scene);
    saveResults.set(scene.id,ok);
    $('save-status').lastElementChild.textContent = ok ? '已保存到本机' : '浏览器存储不可用 · 仅本次保留';
  }
  function snapshot() {
    return { json:JSON.stringify(scene), time };
  }
  function beginEdit() {
    if (editBefore) return;
    pause();
    time = roundTime(time);
    editBefore = snapshot();
  }
  function finishEdit() {
    if (!editBefore) return;
    if (JSON.stringify(scene) !== editBefore.json) {
      undoStack.push(editBefore);
      if (undoStack.length > 80) undoStack.shift();
      redoStack = [];
      persist();
    }
    editBefore = null;
    refreshFrames();
  }
  function restore(from,to) {
    if (!from.length) return;
    pause();
    const saved = from.pop();
    to.push(snapshot());
    scene = JSON.parse(saved.json);
    time = saved.time;
    persist();
    refreshFrames();
  }
  $('undo').onclick = () => restore(undoStack,redoStack);
  $('redo').onclick = () => restore(redoStack,undoStack);
  $('add-frame').onclick = () => {
    beginEdit();
    motion.upsertFrame(scene,time,motion.sample(scene,time));
    finishEdit();
    notice('已加入关键帧');
  };
  $('delete-frame').onclick = () => {
    beginEdit();
    motion.deleteFrame(scene,time);
    finishEdit();
    notice('已删除关键帧');
  };
  function seek(t) {
    pause();
    time = clamp(roundTime(t),0,scene.duration);
    paint();
  }
  $('frame-list').onclick = e => {
    const b = e.target.closest('[data-time]');
    if (b) seek(Number(b.dataset.time));
  };
  $('scrubber').oninput = () => seek(Number($('scrubber').value));

  function selectActor(id) {
    actor = id;
    for (const el of document.querySelectorAll('[data-actor]')) el.setAttribute('aria-pressed',String(el.dataset.actor === id));
    paint();
  }
  document.querySelectorAll('[data-actor]').forEach(el => el.onclick = () => selectActor(el.dataset.actor));
  function stagePoint(e) {
    return new DOMPoint(e.clientX,e.clientY).matrixTransform($('stage').getScreenCTM().inverse());
  }
  $('stage').addEventListener('pointerdown', e => {
    if (!e.isPrimary || e.button !== 0) return;
    const target = e.target.closest('[data-figure]');
    if (!target) return;
    pause();
    time = roundTime(time);
    selectActor(target.dataset.figure);
    const point = stagePoint(e);
    drag = { pointer:e.pointerId, point, pose:motion.sample(scene,time)[actor] };
    $('stage').setPointerCapture(e.pointerId);
    $('stage').classList.add('dragging');
    e.preventDefault();
  });
  $('stage').addEventListener('pointermove', e => {
    if (!drag || e.pointerId !== drag.pointer) return;
    const point = stagePoint(e);
    const dx = point.x - drag.point.x;
    const dy = point.y - drag.point.y;
    if (!editBefore && Math.hypot(dx,dy) < 2) return;
    beginEdit();
    const poses = motion.sample(scene,time);
    poses[actor].x = Math.round(drag.pose.x + dx);
    poses[actor].y = Math.round(drag.pose.y + dy);
    motion.upsertFrame(scene,time,poses);
    paint();
  });
  function endDrag(e) {
    if (!drag || e.pointerId !== drag.pointer) return;
    drag = null;
    $('stage').classList.remove('dragging');
    finishEdit();
  }
  for (const event of ['pointerup','pointercancel','lostpointercapture']) $('stage').addEventListener(event,endDrag);

  function playButton() {
    const label = playing ? '暂停' : '播放';
    $('play').innerHTML = icon(playing ? 'pause' : 'play');
    $('play').setAttribute('aria-label',label);
    $('play').title = label + '（空格键）';
  }
  function pause() {
    if (!playing) return;
    playing = false;
    cancelAnimationFrame(animation);
    time = roundTime(time);
    playButton();
    paint();
  }
  function tick(now) {
    if (!playing) return;
    time = (now - startClock)/1000;
    if (time >= scene.duration) {
      if (!looping) { time = scene.duration; pause(); return; }
      time %= scene.duration;
      startClock = now - time * 1000;
    }
    paint();
    animation = requestAnimationFrame(tick);
  }
  function togglePlay() {
    if (playing) { pause(); return; }
    finishEdit();
    if (time >= scene.duration) time = 0;
    startClock = performance.now() - time * 1000;
    playing = true;
    playButton();
    animation = requestAnimationFrame(tick);
  }
  $('play').onclick = togglePlay;
  $('loop').onclick = () => {
    looping = !looping;
    $('loop').setAttribute('aria-pressed',String(looping));
    notice(looping ? '已开启循环' : '播放至末帧后停止');
  };
  document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });
  window.addEventListener('pagehide',finishEdit);

  function expanded() { return !!document.fullscreenElement || $('theatre').classList.contains('expanded'); }
  function showExpandIcon() {
    const label = expanded() ? '退出全屏' : '舞台全屏';
    $('fullscreen').setAttribute('aria-label',label);
    $('fullscreen').title = label;
    $('fullscreen').innerHTML = icon(expanded() ? 'collapse' : 'expand');
  }
  $('fullscreen').onclick = async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else if ($('theatre').classList.contains('expanded')) $('theatre').classList.remove('expanded');
      else if ($('theatre').requestFullscreen) await $('theatre').requestFullscreen();
      else $('theatre').classList.add('expanded');
    } catch { $('theatre').classList.toggle('expanded'); }
    showExpandIcon();
  };
  document.addEventListener('fullscreenchange',showExpandIcon);

  function openScene(id) {
    if (scene) {
      finishEdit();
      pause();
      histories.set(scene.id, {undoStack, redoStack});
    }
    scene = sessionScenes.get(id) || motion.loadScene(id);
    const meta = sceneInfo(id);
    time = 0;
    undoStack = histories.get(id)?.undoStack || [];
    redoStack = histories.get(id)?.redoStack || [];
    $('scene-title').textContent = meta.name;
    $('synopsis').textContent = meta.synopsis;
    $('act-seal').textContent = acts[motion.scenes.indexOf(meta)];
    $('time-end').textContent = scene.duration.toFixed(1) + ' s';
    $('scrubber').max = scene.duration;
    $('backdrop').innerHTML = background(id);
    $('save-status').lastElementChild.textContent = saveResults.has(id)
      ? (saveResults.get(id) ? '已保存到本机' : '浏览器存储不可用 · 仅本次保留')
      : '改动自动保存到本机';
    refreshFrames();
  }
  function showDialog(id) { pause(); $(id).showModal(); }
  $('guide-open').onclick = () => showDialog('guide-dialog');
  $('scenes-open').onclick = () => {
    const list = $('scene-list');
    list.replaceChildren();
    motion.scenes.forEach((meta,i) => {
      const doc = sessionScenes.get(meta.id) || motion.loadScene(meta.id);
      const url = imageURL(doc,0);
      optionURLs.push(url);
      const b = document.createElement('button');
      b.className = 'scene-option';
      b.setAttribute('aria-current', String(meta.id === scene.id));
      b.innerHTML = '<img alt=""><span><strong>' + meta.name + '</strong><small>' + acts[i] + ' · ' + doc.duration.toFixed(1) + ' 秒</small></span>' + (meta.id === scene.id ? icon('check') : '');
      b.firstChild.src = url;
      b.onclick = () => { $('scene-dialog').close(); if (meta.id !== scene.id) openScene(meta.id); };
      list.append(b);
    });
    $('reset-scene').disabled = JSON.stringify(scene) === JSON.stringify(motion.newScene(scene.id));
    showDialog('scene-dialog');
  };
  $('reset-scene').onclick = () => {
    beginEdit();
    scene = motion.newScene(scene.id);
    time = 0;
    finishEdit();
    $('scene-dialog').close();
    notice('已恢复本折原谱，可撤销');
  };
  $('scene-dialog').addEventListener('close', () => {
    optionURLs.forEach(url => URL.revokeObjectURL(url));
    optionURLs = [];
  });
  document.querySelectorAll('dialog').forEach(dialog => {
    dialog.querySelector('.close').onclick = () => dialog.close();
    dialog.addEventListener('click', e => { if (e.target === dialog) dialog.close(); });
  });

  function format() { return document.querySelector('input[name=format]:checked').value; }
  function clearDownload() {
    if (downloadURL) URL.revokeObjectURL(downloadURL);
    downloadURL = '';
    $('download-again').hidden = true;
    $('download-again').removeAttribute('href');
    $('export-status').textContent = '';
    $('export-start').lastElementChild.textContent = format() === 'gif' ? '导出动图' : '导出剧照';
  }
  $('export-open').onclick = () => {
    pause();
    if (!exporting) {
      exportSelection = { doc:JSON.parse(JSON.stringify(scene)), time };
      $('export-scene-name').textContent = sceneInfo(exportSelection.doc.id).name;
      clearDownload();
    }
    showDialog('export-dialog');
  };
  document.querySelectorAll('input[name=format]').forEach(el => el.onchange = clearDownload);
  $('export-start').onclick = async () => {
    if (exporting) return;
    clearDownload();
    const type = format();
    const { doc, time:stillTime } = exportSelection;
    const progress = $('export-progress');
    exporting = true;
    $('export-start').disabled = true;
    document.querySelector('.formats').disabled = true;
    progress.value = 0;
    progress.hidden = type !== 'gif';
    $('export-status').textContent = type === 'gif' ? '正在逐帧制作用于循环播放的动图…' : '正在制作剧照…';
    try {
      const blob = type === 'gif' ? await window.ShadowExport.gif({
        duration:doc.duration, renderAt:t => sceneSVG(doc,t), onProgress:n => { progress.value = n; }
      }) : await window.ShadowExport.png(sceneSVG(doc,stillTime));
      downloadURL = URL.createObjectURL(blob);
      const link = $('download-again');
      link.href = downloadURL;
      link.download = '幕间-' + sceneInfo(doc.id).name + (type === 'png' ? '-' + stillTime.toFixed(1) + 's' : '') + '.' + type;
      link.hidden = false;
      link.click();
      $('export-status').textContent = '文件已生成，可再次下载。';
    } catch {
      $('export-status').textContent = '这次导出失败，可重试。';
    } finally {
      exporting = false;
      progress.hidden = true;
      $('export-start').disabled = false;
      document.querySelector('.formats').disabled = false;
    }
  };

  document.addEventListener('keydown', e => {
    if (document.querySelector('dialog[open]')) return;
    if (e.key === 'Escape' && $('theatre').classList.contains('expanded')) {
      $('theatre').classList.remove('expanded'); showExpandIcon(); return;
    }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
      e.preventDefault();
      if (e.shiftKey) restore(redoStack,undoStack); else restore(undoStack,redoStack);
      return;
    }
    const range = e.target.matches('input[type=range]');
    if (e.code === 'Space' && (range || e.target.closest('.frame') || !e.target.closest('input,textarea,select,button,a'))) {
      e.preventDefault();
      if (!e.repeat) togglePlay();
      return;
    }
    if (e.target.closest('input,textarea,select')) return;
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      e.preventDefault();
      const frames = e.key === 'ArrowLeft' ? [...scene.frames].reverse() : scene.frames;
      const frame = frames.find(f => e.key === 'ArrowLeft' ? f.time < time - .001 : f.time > time + .001);
      if (frame) {
        seek(frame.time);
        $('frame-list').querySelector('[aria-current=true]')?.scrollIntoView({block:'nearest',inline:'nearest'});
      }
    }
  });
  openScene('borrow');
})();
