(() => {
  'use strict';

  const $ = id => document.getElementById(id);
  const music = window.PunchMusic;
  const library = window.PunchLibrary.open(music.presets);
  const svgNS = 'http://www.w3.org/2000/svg';
  const originalIds = music.presets.map(score => score.id);
  let position = 0;
  let loop = false;
  let manualFresh = true;
  let angle = 0;
  let noticeTimer;
  let naming = 'new';
  let confirmRemove = false;

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function icon(name) {
    const svg = document.createElementNS(svgNS, 'svg');
    svg.setAttribute('class', 'icon');
    svg.setAttribute('aria-hidden', 'true');
    const use = document.createElementNS(svgNS, 'use');
    use.setAttribute('href', '#i-' + name);
    svg.append(use);
    return svg;
  }

  function notice(text) {
    const node = $('message');
    node.textContent = text;
    node.classList.add('visible');
    clearTimeout(noticeTimer);
    noticeTimer = setTimeout(() => node.classList.remove('visible'), 3600);
  }

  function formatTime(score) {
    const seconds = Math.round(score.steps * 30 / score.bpm);
    return Math.floor(seconds / 60) + ':' + String(seconds % 60).padStart(2,'0');
  }

  function setPosition(step, follow = false) {
    const score = library.current();
    position = Math.min(score.steps - 1, Math.max(0, step));
    editor.setPosition(position, follow);
    $('position').replaceChildren(String(position + 1).padStart(2,'0') + ' ', element('small', '', '/ ' + score.steps));
    $('hand-crank').style.setProperty('--angle', angle + 'deg');
  }

  const player = music.createPlayer({
    onStep(step) {
      angle = step * 22.5;
      manualFresh = false;
      setPosition(step);
    },
    onEnd() {
      manualFresh = true;
      angle = 0;
      setPosition(0);
      displayTransport();
    },
    onError() { notice('当前浏览器无法播放声音，可导出 MIDI 试听。'); }
  });

  const editor = window.PunchEditor.mount($('editor'), {
    onToggle(step, pitch) {
      const score = library.toggle(step, pitch);
      if (!player.isPlaying() && score.notes.some(n => n.step === step && n.pitch === pitch)) player.audition(pitch);
      refresh();
    },
    onSeek(step) {
      manualFresh = true;
      setPosition(step);
      if (player.isPlaying()) startAt(step);
    },
    onAudition: pitch => player.audition(pitch)
  });

  async function startAt(step) {
    const pending = player.play(library.current(), step, loop);
    displayTransport();
    await pending;
    displayTransport();
  }

  function pause() {
    player.pause();
    displayTransport();
  }

  function togglePlayback() {
    if (player.isPlaying()) pause();
    else startAt(position);
  }

  function displayTransport() {
    const playing = player.isPlaying();
    $('studio').dataset.playing = String(playing);
    const action = playing ? '暂停' : '播放';
    $('hero-play').replaceChildren(icon(playing ? 'pause' : 'play'), element('span','', action + '纸带'));
    $('hero-play').setAttribute('aria-label', action + '纸带');
    $('transport-play').replaceChildren(icon(playing ? 'pause' : 'play'));
    $('transport-play').setAttribute('aria-label', action);
    $('transport-play').title = action;
    editor.setPlaying(playing);
  }

  // Each miniature sleeve gets a separate two-ink cover cut to the same format.
  function sleeveArt(id) {
    const kind = originalIds.indexOf(id);
    const serial = Array.from(id).reduce((total, ch) => total + ch.charCodeAt(0), 0);
    const base = ['#ac3726','#334e52','#d8b862'][kind] || ['#666044','#685362','#946447'][serial % 3];
    const cut = ['#f9dbab','#dacfa9','#322e27'][kind] || '#f0dbb8';
    const svg = document.createElementNS(svgNS, 'svg');
    svg.setAttribute('viewBox', '0 0 56 56');
    svg.setAttribute('aria-hidden','true');
    function draw(tag, attrs) {
      const shape = document.createElementNS(svgNS, tag);
      for (const [name,value] of Object.entries(attrs)) shape.setAttribute(name, value);
      svg.append(shape);
    }
    draw('rect',{x:0,y:0,width:56,height:56,fill:base});
    if (kind === 0) {
      for (let i = 0; i < 10; i++) {
        draw('path',{d:'M' + (i * 7 - 25) + ' 62 Q' + (i * 7 + 22) + ' 25 ' + (i * 7 + 7) + ' -4',fill:'none',stroke:cut,'stroke-width':1.5});
      }
    } else if (kind === 1) {
      draw('circle',{cx:40,cy:16,r:9,fill:cut});
      draw('path',{d:'M4 37 29 13 29 37ZM32 22l13 15H32z',fill:cut});
      for (let i = 0; i < 4; i++) draw('path',{d:'M0 ' + (41 + i * 4) + 'q9-3 18 0t18 0t20 0',fill:'none',stroke:cut,'stroke-width':1.4});
    } else if (kind === 2) {
      for (let i = 0; i < 26; i++) {
        const a = (i / 26) * Math.PI * 2, radius = i % 2 ? 18 : 32;
        draw('path',{d:'M27 29l' + (Math.cos(a) * radius) + ' ' + (Math.sin(a) * radius),stroke:cut,'stroke-width':i % 2 ? .9 : 1.65});
      }
      draw('circle',{cx:27,cy:29,r:5,fill:cut});
    } else {
      for (let i = 0; i < 6; i++) draw('path',{d:'M-4 '+(13 + i*7)+'l64 -14',stroke:cut,'stroke-width':1});
      for (let i = 0; i < 8; i++) draw('circle',{cx:7+(i*19+serial)%42,cy:7+(i*11+serial)%41,r:2.8,fill:cut});
    }
    return svg;
  }

  function renderLibrary() {
    const scores = library.list(), current = library.current();
    const list = $('library-list');
    const focusId = list.contains(document.activeElement) ? document.activeElement.closest('[data-id]')?.dataset.id : null;
    const activeChanged = list.dataset.active !== current.id;
    const nodes = scores.map(score => {
      const button = element('button', 'track');
      button.type = 'button';
      button.dataset.id = score.id;
      button.setAttribute('aria-current', String(score.id === current.id));
      button.setAttribute('aria-label', '打开曲谱：' + score.title);
      const art = element('span', 'track-art');
      art.append(sleeveArt(score.id));
      const words = element('span', 'track-copy');
      words.append(element('span','track-title',score.title),
        element('span','track-sub desktop-sub', score.titleEn || (score.steps / 8) + ' 小节'),
        element('span','track-sub mobile-sub', formatTime(score)));
      const meta = element('span', 'track-meta');
      if (score.id === current.id) {
        const bars = element('span', 'bars');
        bars.setAttribute('aria-hidden','true');
        for (let i = 0; i < 4; i++) bars.append(element('i'));
        meta.append(bars);
      }
      meta.append(formatTime(score));
      button.append(art, words, meta);
      return button;
    });
    list.replaceChildren(...nodes);
    list.dataset.active = current.id;
    if (focusId) nodes.find(row => row.dataset.id === focusId)?.focus({preventScroll:true});
    if (activeChanged) {
      const row = nodes.find(button => button.dataset.id === current.id);
      const dx = row.offsetLeft - list.offsetLeft, dy = row.offsetTop - list.offsetTop;
      if (list.scrollWidth > list.clientWidth) list.scrollLeft = Math.max(0, dx - 12);
      if (list.scrollHeight > list.clientHeight) list.scrollTop = Math.max(0, dy - 48);
    }
    $('library-count').textContent = scores.length + ' 份曲谱';
  }

  function displaySave() {
    const saved = library.isSaved();
    $('save-state').replaceChildren(...(saved ? [icon('check')] : []), saved ? '已存本机' : '仅在此页');
    $('save-state').title = saved ? '编辑保存在此浏览器' : '本机存储不可用，请导出 JSON 保留曲谱';
  }

  function refresh() {
    const score = library.current();
    const original = originalIds.indexOf(score.id);
    $('sleeve-kicker').textContent = original < 0 ? '自编曲目' : '原创曲目';
    $('sleeve-index').textContent = original < 0 ? '' : 'PT—0' + (original + 1);
    $('score-title').textContent = score.title;
    $('score-title').title = score.title;
    $('score-title').classList.toggle('long-title', Array.from(score.title).length > 5);
    $('score-title-en').textContent = score.titleEn;
    $('score-title-en').hidden = !score.titleEn;
    $('sleeve-duration').textContent = formatTime(score) + '  /  ' + score.steps / 8 + ' 小节';
    $('tempo').value = score.bpm;
    $('tempo-value').textContent = score.bpm;
    $('roll-info').textContent = score.notes.length + ' 个孔';
    $('undo').disabled = !library.canUndo();
    $('redo').disabled = !library.canRedo();
    $('add-bar').disabled = score.steps >= 128;
    $('add-bar').title = score.steps >= 128 ? '已达 16 小节' : '增加 8 格';
    editor.setScore(score);
    updateScrollHint();
    setPosition(position);
    player.setScore(score);
    renderLibrary();
    displaySave();
    displayTransport();
  }

  function changeTrack(action) {
    action(); // Validate new data before interrupting the current performance.
    pause();
    position = 0;
    angle = 0;
    manualFresh = true;
    refresh();
    setPosition(0, true);
  }

  $('library-list').addEventListener('click', event => {
    const row = event.target.closest('button[data-id]');
    if (row && row.dataset.id !== library.current().id) changeTrack(() => library.select(row.dataset.id));
  });
  $('hero-play').onclick = $('transport-play').onclick = togglePlayback;
  $('rewind').onclick = () => {
    manualFresh = true;
    angle = 0;
    setPosition(0, true);
    if (player.isPlaying()) startAt(0);
  };
  $('toggle-loop').onclick = () => {
    loop = !loop;
    player.setLoop(loop);
    $('toggle-loop').setAttribute('aria-pressed', String(loop));
  };
  $('tempo').oninput = () => {
    const value = Number($('tempo').value);
    $('tempo-value').textContent = value;
    player.setTempo(value);
  };
  $('tempo').onchange = () => { library.edit({bpm: Number($('tempo').value)}); refresh(); };
  $('add-bar').onclick = () => {
    const score = library.current();
    if (score.steps >= 128) return;
    library.edit({steps:score.steps + 8});
    refresh();
    notice('已加至 ' + library.current().steps / 8 + ' 小节');
  };
  function undo() { library.undo(); refresh(); }
  function redo() { library.redo(); refresh(); }
  $('undo').onclick = undo;
  $('redo').onclick = redo;

  function handStep(direction) {
    const score = library.current();
    if (player.isPlaying()) pause();
    const next = manualFresh && direction > 0 ? position : (position + direction + score.steps) % score.steps;
    manualFresh = false;
    angle += direction * 22.5;
    setPosition(next, true);
    for (const note of score.notes) if (note.step === next) player.audition(note.pitch);
  }

  const hand = $('hand-crank');
  let drag = null;
  function pointerAngle(event, point) {
    return Math.atan2(event.clientY - point.y, event.clientX - point.x) * 180 / Math.PI;
  }
  hand.onpointerdown = event => {
    if (!event.isPrimary || event.button !== 0) return;
    const rect = hand.querySelector('.crank-wheel').getBoundingClientRect();
    const center = {x:rect.left + rect.width / 2, y:rect.top + rect.height / 2};
    drag = {center, angle:pointerAngle(event, center), change:0, turned:false};
    hand.setPointerCapture(event.pointerId);
  };
  hand.onpointermove = event => {
    if (!drag || !event.isPrimary) return;
    const next = pointerAngle(event, drag.center);
    const delta = ((next - drag.angle + 540) % 360) - 180;
    drag.angle = next;
    drag.change += delta;
    while (Math.abs(drag.change) >= 22.5) {
      const direction = Math.sign(drag.change);
      handStep(direction);
      drag.change -= 22.5 * direction;
      drag.turned = true;
    }
  };
  hand.onpointerup = event => {
    if (!drag || !event.isPrimary) return;
    if (!drag.turned) handStep(1);
    drag = null;
  };
  hand.onlostpointercapture = hand.onpointercancel = () => { drag = null; };
  hand.onclick = event => { if (event.detail === 0) handStep(1); };
  hand.onkeydown = event => {
    if (!['ArrowLeft','ArrowRight'].includes(event.key)) return;
    event.preventDefault();
    handStep(event.key === 'ArrowLeft' ? -1 : 1);
  };

  document.querySelectorAll('dialog [data-close]').forEach(btn => btn.onclick = () => btn.closest('dialog').close());
  document.querySelectorAll('dialog').forEach(dialog => dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const box = dialog.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) dialog.close();
  }));
  $('help-open').onclick = () => $('help-dialog').showModal();
  function nameDialog(mode) {
    naming = mode;
    confirmRemove = false;
    const edit = mode === 'edit';
    $('name-heading').textContent = edit ? '编辑曲名' : '新纸带';
    $('name-save').textContent = edit ? '保存曲名' : '建立纸带';
    $('manage-score').hidden = !edit;
    $('manage-score').textContent = library.isPreset() ? '还原原谱' : '删除纸带';
    $('name-input').value = edit ? library.current().title : '';
    $('name-input').setCustomValidity('');
    $('name-dialog').showModal();
    $('name-input').focus();
    $('name-input').select();
  }
  $('new-score').onclick = () => nameDialog('new');
  $('rename-score').onclick = () => nameDialog('edit');
  $('name-input').oninput = () => $('name-input').setCustomValidity('');
  $('name-form').onsubmit = event => {
    event.preventDefault();
    try {
      const title = $('name-input').value.trim();
      if (naming === 'new') changeTrack(() => library.newScore(title));
      else if (title !== library.current().title) { library.edit({title,titleEn:''}); refresh(); }
      $('name-dialog').close();
      notice(naming === 'new' ? '空白纸带已就绪' : '曲名已保存');
    } catch (error) {
      $('name-input').setCustomValidity(error.message);
      $('name-input').reportValidity();
    }
  };
  $('manage-score').onclick = () => {
    if (library.isPreset()) {
      library.resetPreset();
      refresh();
      notice('已还原原谱，可撤销');
    } else {
      if (!confirmRemove) {
        confirmRemove = true;
        $('manage-score').textContent = '确认删除这份纸带';
        return;
      }
      changeTrack(() => library.deleteCurrent());
      notice('已删除纸带');
    }
    $('name-dialog').close();
  };

  function importArrangement(score) {
    changeTrack(() => library.importScore(JSON.stringify({format:'punch-tape', version:1, score})));
    notice('MIDI 已转为独立纸带');
  }
  $('midi-open').onclick = () => {
    pause();
    window.PunchMidiUI.open({onImport:importArrangement});
  };
  $('import-open').onclick = () => $('import-input').click();
  $('import-input').onchange = async event => {
    const file = event.target.files[0];
    event.target.value = '';
    if (!file) return;
    try {
      if (/\.midi?$/i.test(file.name) || /midi/i.test(file.type)) {
        pause();
        await window.PunchMidiUI.openFile(file, {onImport:importArrangement});
        return;
      }
      if (file.size > 160 * 1024) throw new Error('曲谱文件超过 160 KB。');
      const source = await file.text();
      changeTrack(() => library.importScore(source));
      notice('已导入为独立曲谱');
    } catch (error) { notice(error.message); }
  };

  function download(data, type, ext) {
    const blob = new Blob([data], {type});
    const url = URL.createObjectURL(blob);
    const a = element('a');
    a.href = url;
    a.download = (library.current().title.replace(/[\\/:*?"<>|\u0000-\u001f]/g, '_') || '曲谱') + '.' + ext;
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    $('export-dialog').close();
    notice('已生成 ' + ext.toUpperCase() + ' 文件');
  }
  $('export-open').onclick = () => {
    const score = library.current();
    $('export-summary').textContent = score.title + '　·　' + score.steps / 8 + ' 小节　·　' + score.bpm + ' BPM';
    $('export-dialog').showModal();
  };
  $('export-midi').onclick = () => download(music.midi(library.current()),'audio/midi','mid');
  $('export-svg').onclick = () => download(music.stripSVG(library.current()),'image/svg+xml','svg');
  $('export-json').onclick = () => download(library.serialize(),'application/json','json');

  function preparePrint() {
    const score = library.current();
    const segments = music.printSegments(score);
    const pages = $('print-pages');
    pages.replaceChildren();
    const perPage = 3;
    for (let i = 0; i < segments.length; i += perPage) {
      const page = element('section','print-sheet');
      page.append(element('h2','',score.title + '　·　孔谱'),
        element('p','', 'A4 横向 · 100% 原尺寸 · 校验 20 mm 标尺。沿外框裁切，对齐相同 J 编号并从背面连接。　' + (i / perPage + 1) + ' / ' + Math.ceil(segments.length / perPage)));
      for (const xml of segments.slice(i, i + perPage)) {
        const strip = element('div','print-strip');
        strip.append(document.importNode(new DOMParser().parseFromString(xml,'image/svg+xml').documentElement,true));
        page.append(strip);
      }
      pages.append(page);
    }
  }
  window.addEventListener('beforeprint', preparePrint);
  $('export-print').onclick = () => { $('export-dialog').close(); preparePrint(); window.print(); };
  document.addEventListener('keydown', event => {
    if (event.defaultPrevented || event.isComposing || document.querySelector('dialog[open]')) return;
    if (event.target.closest('input, textarea, select, [contenteditable=true]')) return;
    if ((event.metaKey || event.ctrlKey) && !event.altKey && event.key.toLowerCase() === 'z') {
      event.preventDefault();
      if (event.shiftKey) redo(); else undo();
    } else if (event.code === 'Space' && !event.repeat && !event.target.closest('button, a, [role=gridcell], [role=slider]')) {
      event.preventDefault();
      togglePlayback();
    }
  });
  const tapeViewport = $('editor').querySelector('.pt-strip__viewport');
  function updateScrollHint() {
    $('scroll-hint').hidden = tapeViewport.scrollWidth <= tapeViewport.clientWidth + 1;
  }
  if (window.ResizeObserver) new ResizeObserver(updateScrollHint).observe(tapeViewport);
  else window.addEventListener('resize', updateScrollHint);
  window.addEventListener('pagehide', () => player.pause());
  window.addEventListener('pageshow', displayTransport);
  refresh();
  if (!library.isSaved()) notice('本机存储不可用，请导出 JSON 保留曲谱。');
})();
