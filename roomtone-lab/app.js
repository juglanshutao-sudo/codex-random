(() => {
  'use strict';
  const byId = id => document.getElementById(id);
  const iconPaths = {
    position: '<circle cx="12" cy="12" r="6.5"/><path d="M12 2v5m0 10v5M2 12h5m10 0h5"/><circle cx="12" cy="12" r="1.2"/>',
    book: '<path d="M3 4.5c3.4-.8 6-.2 9 1.6 3-1.8 5.6-2.4 9-1.6v14c-3.6-.7-6-.1-9 1.5-3-1.6-5.4-2.2-9-1.5zM12 6.1V20"/>',
    download: '<path d="M12 3v11m-4-4 4 4 4-4M4 15v5h16v-5"/>',
    cube: '<path d="m12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5m-9 5v10"/>',
    chart: '<path d="M3 3v18h18M7 16v-4m4 4V6m4 10v-6m4 6v-3"/>',
    rooms: '<path d="m3 8 9-5 9 5-9 5zM3 12l9 5 9-5M3 16l9 5 9-5"/>',
    sliders: '<path d="M3 7h5m4 0h9M3 17h11m4 0h3"/><circle cx="10" cy="7" r="2"/><circle cx="16" cy="17" r="2"/>',
    play: '<path fill="currentColor" stroke="none" d="M7 3.9a.8.8 0 0 1 1.2-.7l12 8.1a.8.8 0 0 1 0 1.4l-12 8a.8.8 0 0 1-1.2-.6z"/>',
    volume: '<path d="M3 9h4l5-4v14l-5-4H3zM16 8c2.6 2.5 2.6 5.5 0 8m3-11c4.2 4.1 4.2 9.9 0 14"/>',
    reset: '<path d="M3.5 10A8.5 8.5 0 1 1 5.4 17M3.5 4v6h6"/>',
    close: '<path d="m5 5 14 14M19 5 5 19"/>'
  };
  for (const element of document.querySelectorAll('[data-icon]')) {
    element.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">' + iconPaths[element.dataset.icon] + '</svg>';
  }

  const presets = {
    studio: { name: '吸音小室', width: 6, depth: 4, material: 'felt' },
    hall: { name: '木质排练厅', width: 14, depth: 10, material: 'wood' },
    gallery: { name: '石砌长廊', width: 24, depth: 9, material: 'stone' }
  };
  const materials = {
    felt: { name: '软毡', reflection: .34 },
    wood: { name: '木板', reflection: .78 },
    stone: { name: '石材', reflection: .93 }
  };
  const kinds = { clap: '拍手', knock: '木击', click: '短脉冲' };
  const state = { preset: 'hall', kind: 'clap', material: 'wood', selected: 'source', showPaths: true, activeWall: 'back' };
  let scene, paths, stage, chart, context, playing, playbackVersion = 0, noticeTimer;

  function notify(message) {
    const notice = byId('feedback');
    clearTimeout(noticeTimer);
    notice.textContent = message;
    noticeTimer = setTimeout(() => { notice.textContent = ''; }, 2600);
  }

  function positionScene() {
    const {width, depth} = presets[state.preset];
    scene = { width, depth, reflection: materials[state.material].reflection,
      source: {x: width*.25, y: depth*.32}, listener: {x: width*.75, y: depth*.56} };
  }
  function optionGroup(parent, entries, field, textFor, onChoose) {
    for (const [id, entry] of Object.entries(entries)) {
      const button = document.createElement('button');
      button.type = 'button';
      button.dataset[field] = id;
      if (field === 'preset') button.className = 'room-option';
      button.innerHTML = textFor(id, entry);
      button.addEventListener('click', () => onChoose(id));
      parent.append(button);
    }
  }
  function markGroup(field) {
    for (const button of document.querySelectorAll('button[data-' + field + ']')) {
      button.setAttribute('aria-pressed', String(button.dataset[field] === state[field]));
    }
  }
  function stageUpdate() {
    stage.update(scene, { ...state, paths });
  }
  function update() {
    scene.reflection = materials[state.material].reflection;
    paths = RoomModel.compute(scene);
    const direct = paths.find(p => p.order === 0);
    const first = paths.find(p => p.order === 1);
    byId('distance').textContent = direct.distance.toFixed(2);
    byId('delay').textContent = ((first.time - direct.time) * 1000).toFixed(2);
    byId('path-count').textContent = paths.length + ' 条声路';
    const room = presets[state.preset];
    byId('plate-code').textContent = room.name + '  /  ' + room.width + ' × ' + room.depth + ' m';
    byId('wall').value = state.activeWall;
    byId('wall').disabled = !state.showPaths;
    stageUpdate();
    chart.update(paths,state.activeWall);
  }

  optionGroup(byId('presets'),presets,'preset',(id,room) =>
    '<canvas width="156" height="106" aria-hidden="true"></canvas><span><strong>' + room.name + '</strong><small>' + room.width + ' × ' + room.depth + ' m</small></span><i class="room-radio" aria-hidden="true"></i>',
    id => {
      if (id === state.preset) return;
      state.preset = id;
      state.material = presets[id].material;
      positionScene();
      markGroup('preset'); markGroup('material'); update();
    });
  optionGroup(byId('materials'),materials,'material',(id,m) => '<i class="swatch ' + id + '" aria-hidden="true"></i>' + m.name,
    id => { state.material = id; markGroup('material'); update(); });
  optionGroup(byId('kinds'),kinds,'kind',(id,name) => name,
    id => { state.kind = id; markGroup('kind'); });
  for (const button of byId('presets').children) RoomStage.thumbnail(button.querySelector('canvas'),button.dataset.preset);
  stage = RoomStage.mount(byId('stage'),{
    onMove(role, position) { scene[role] = { x: Math.max(0,Math.min(scene.width,position.x)), y: Math.max(0,Math.min(scene.depth,position.y)) }; update(); },
    onSelect(role) { state.selected = role; stageUpdate(); }
  });
  chart = RoomChart.mount(byId('chart'),{ onInspect(path) {
    if (!path.wall) return;
    state.activeWall = path.wall;
    byId('wall').value = path.wall;
    stageUpdate();
    chart.update(paths,state.activeWall);
  }});
  byId('paths').addEventListener('change', event => { state.showPaths = event.target.checked; byId('wall').disabled = !state.showPaths; stageUpdate(); });
  byId('wall').addEventListener('change',event => { state.activeWall = event.target.value; stageUpdate(); chart.update(paths,state.activeWall); });
  byId('reset').addEventListener('click',() => { positionScene(); update(); notify('声源和听者已回到初始位置'); });
  for (const field of ['preset','material','kind']) markGroup(field);
  positionScene(); update();

  async function play(dry) {
    const version = ++playbackVersion;
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) throw new Error('no Web Audio');
      context ||= new AudioCtx();
      if (context.state !== 'running') await context.resume();
      if (version !== playbackVersion) return;
      if (playing) { playing.stop(); playing = null; }
      const {samples,sampleRate} = RoomSound.render(paths,state.kind,dry);
      const buffer = context.createBuffer(1,samples.length,sampleRate);
      buffer.copyToChannel(samples,0);
      const source = context.createBufferSource();
      source.buffer = buffer; source.connect(context.destination);
      source.onended = () => { source.disconnect(); if (playing === source) playing = null; };
      playing = source;
      source.start();
      stage.pulse();
      notify((dry ? '仅听直达声' : presets[state.preset].name) + ' · ' + kinds[state.kind]);
    } catch { notify('浏览器未能播放音频，可导出 WAV 后试听。'); }
  }
  byId('play').addEventListener('click',() => play(false));
  byId('dry').addEventListener('click',() => play(true));
  byId('export').addEventListener('click',() => {
    try {
      const bytes = RoomSound.wav(RoomSound.render(paths,state.kind,false));
      const url = URL.createObjectURL(new Blob([bytes],{type:'audio/wav'}));
      const a = document.createElement('a');
      a.href = url; a.download = 'roomtone-' + state.preset + '-' + state.material + '-' + state.kind + '.wav';
      document.body.append(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(url),10000);
      notify('已生成当前空间的 WAV');
    } catch { notify('WAV 生成失败，请重试。'); }
  });
  const coords = byId('coords');
  function fillCoords() {
    const point = scene[byId('point-role').value];
    byId('coord-x').max = scene.width;
    byId('coord-y').max = scene.depth;
    byId('coord-x').value = Number(point.x.toFixed(3));
    byId('coord-y').value = Number(point.y.toFixed(3));
    byId('coord-range').textContent = 'X 范围 0–' + scene.width + ' m，Y 范围 0–' + scene.depth + ' m。';
  }
  byId('coords-open').addEventListener('click',() => {
    byId('point-role').value = state.selected;
    fillCoords(); coords.showModal();
  });
  byId('point-role').addEventListener('change',fillCoords);
  byId('coords-close').addEventListener('click',() => coords.close());
  byId('coord-form').addEventListener('submit',event => {
    event.preventDefault();
    state.selected = byId('point-role').value;
    scene[state.selected] = { x: byId('coord-x').valueAsNumber, y: byId('coord-y').valueAsNumber };
    update(); coords.close();
    notify('坐标已更新');
  });
  const manual = byId('manual');
  byId('guide').addEventListener('click',() => manual.showModal());
  byId('close-guide').addEventListener('click',() => manual.close());
  manual.addEventListener('click',event => {
    const rect = manual.getBoundingClientRect();
    if (event.target === manual && (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom)) manual.close();
  });
})();
