(() => {
  'use strict';

  const cases = window.CUTBACK_CASES;
  const foley = window.CutbackFoley;
  const media = window.CutbackMedia;
  const $ = (id) => document.getElementById(id);
  const icon = (name) => '<svg aria-hidden="true"><use href="#i-' + name + '"/></svg>';
  const pad = (n) => String(n).padStart(2, '0');
  const key = 'cutback-room:v1';
  const cutLength = 3;
  const cover = { ferry: 4, cinema: 2, press: 3 };
  const initial = { ferry: [4, 1, 3, 0, 2], cinema: [2, 4, 0, 3, 1], press: [3, 0, 4, 2, 1] };
  let stored = {};
  let persistent = true;
  try {
    stored = JSON.parse(localStorage.getItem(key)) || {};
  } catch {
    stored = {};
  }
  let item = cases.find((c) => c.id === stored.active) || cases[0];
  let audible = stored.sound === true;
  let selected,
    playing = false,
    timer = null,
    mode = '',
    dragged = '',
    returnFocus = null;
  let cueRun = 0,
    noteIndex = 0,
    clockFrame = 0;
  const modal = $('modal');
  const states = Object.fromEntries(cases.map((c) => [c.id, restore(c, stored.reels?.[c.id])]));

  function restore(c, old = {}) {
    const ids = c.frames.map((frame) => frame.id);
    const validOrder =
      Array.isArray(old?.order) &&
      old.order.length === ids.length &&
      ids.every((id) => old.order.includes(id));
    const order = validOrder ? [...old.order] : initial[c.id].map((i) => ids[i]);
    const ordered = order.every((id, i) => id === ids[i]);
    const links = [0, 1].map((i) => (ids.includes(old?.links?.[i]) ? old.links[i] : ''));
    const soundCorrect = foley.cues[c.id].every((cue, i) => cue.target === links[i]);
    let stage = 0;
    if (ordered && [1, 2].includes(old?.stage)) stage = old.stage === 2 && soundCorrect ? 2 : 1;
    return {
      order,
      stage,
      attempts: Number.isSafeInteger(old?.attempts) ? Math.max(0, old.attempts) : 0,
      marked: [0, 1, 2].map((i) => old?.marked?.[i] === true),
      links,
    };
  }
  function state() {
    return states[item.id];
  }
  function save() {
    try {
      localStorage.setItem(key, JSON.stringify({ active: item.id, sound: audible, reels: states }));
    } catch {
      persistent = false;
    }
  }
  function reel(c = item) {
    return pad(cases.indexOf(c) + 1);
  }
  function frame(id = selected) {
    return item.frames.find((f) => f.id === id);
  }
  function stageName(stage) {
    return ['待剪辑', '待配声', '已修复'][stage];
  }
  function tell(message) {
    $('announce').textContent = message;
  }
  function feedback(message = '') {
    $('feedback').textContent = message;
  }
  function footer() {
    const done = Object.values(states).filter((s) => s.stage === 2).length;
    $('footer-progress').textContent =
      (persistent ? '' : '当前浏览器仅保留本次进度 · ') +
      '已修复 ' +
      pad(done) +
      ' / ' +
      pad(cases.length) +
      ' 卷';
  }
  function renderNotes() {
    $('note-count').textContent = '线索 ' + (noteIndex + 1) + ' / ' + item.clues.length;
    $('note-prev').disabled = noteIndex === 0;
    $('note-next').disabled = noteIndex === item.clues.length - 1;
    $('clues').innerHTML = item.clues
      .map((line, i) => {
        const [source, quote] = line.split(' · ');
        const marked = state().marked[i];
        return (
          '<li class="' +
          (i === noteIndex ? 'current-note' : '') +
          '"><button class="clue" data-note="' +
          i +
          '" aria-pressed="' +
          marked +
          '" title="标记已读线索"><span class="clue-number" aria-hidden="true">' +
          (marked ? '✓' : pad(i + 1)) +
          '</span><span><strong>' +
          source +
          '</strong><q>' +
          quote +
          '</q></span></button></li>'
        );
      })
      .join('');
  }
  // Keep the physical action inside the widescreen crop. The lightbox shows the full negative.
  const cropPosition = {
    K: 33,
    R: 75,
    F: 100,
    M: 72,
    B: 54,
    V: 81,
    H: 68,
    Q: 46,
    D: 71,
    N: 66,
    S: 52,
    C: 82,
    W: 79,
    J: 62,
    P: 79,
  };
  function renderStrip() {
    const s = state();
    $('strip').innerHTML = s.order
      .map((id, i) => {
        const f = frame(id);
        return (
          '<li><button class="clip" data-frame="' +
          id +
          '" aria-label="第 ' +
          (i + 1) +
          ' 格，镜头 ' +
          id +
          '，' +
          f.title +
          '" aria-pressed="' +
          (id === selected) +
          '" draggable="' +
          (!s.stage && !playing) +
          '"><span class="clip-photo"><img draggable="false" alt="" style="object-position:50% ' +
          cropPosition[id] +
          '%" src="' +
          f.image +
          '"><span class="code">' +
          id +
          '</span></span><span class="clip-bottom"><span class="clip-pos">' +
          pad(i + 1) +
          '</span><span class="clip-title">' +
          f.title +
          '</span>' +
          icon(s.stage ? 'film' : 'grip') +
          '</span></button></li>'
        );
      })
      .join('');
  }
  function renderMonitor() {
    const s = state(),
      i = s.order.indexOf(selected),
      f = frame();
    $('still').src = f.image;
    $('still').style.objectPosition = '50% ' + cropPosition[f.id] + '%';
    $('still').alt = f.observation;
    $('edge-frame').textContent = '▶  ' + f.id + '  /  ' + pad(i + 1) + 'A';
    $('counter').textContent = pad(i + 1) + ' / ' + pad(s.order.length);
    $('timecode').textContent = '00:00:' + pad(i * cutLength) + ':00';
    $('subtitle').textContent = playing ? f.subtitle : '';
    $('subtitle').hidden = !playing;
    $('play').innerHTML =
      icon(playing ? 'stop' : 'play') +
      '<span>' +
      (playing ? '停止放映' : s.stage === 2 ? '放映修复版' : '试看剪辑') +
      '</span>';
    $('prev').disabled = i === 0;
    $('next').disabled = i === s.order.length - 1;
    $('selection').textContent = '选中镜头 ' + selected;
    $('move-back').disabled = !!s.stage || playing || i === 0;
    $('move-forward').disabled = !!s.stage || playing || i === s.order.length - 1;
    document.querySelector('.move-group').hidden = !!s.stage;
    if (s.stage) $('selection').textContent = '';
    $('verify').innerHTML =
      '<span>' +
      ['核对剪辑', '匹配声轨', '修复档案'][s.stage] +
      '</span>' +
      icon(s.stage === 2 ? 'check' : 'next');
    $('edit-hint').textContent = [
      matchMedia('(max-width:720px)').matches
        ? '横滑查看五格镜头，选中后用移位键排序。'
        : '拖动镜头调整顺序，或选中后用移位键。',
      '画面顺序已确认。把两段录音接到对应镜头。',
      '声画已同步。现在可以放映短片或保存样片。',
    ][s.stage];
    renderStrip();
  }
  function renderSound() {
    const label = audible ? '关闭放映声音' : '开启放映声音';
    $('sound').innerHTML = icon(audible ? 'volume' : 'mute');
    $('sound').title = label;
    $('sound').setAttribute('aria-label', label);
    $('sound').setAttribute('aria-pressed', audible);
  }
  function load(c) {
    halt();
    item = c;
    noteIndex = 0;
    selected = state().order[0];
    feedback();
    save();
    $('case-reel').textContent = 'REEL ' + reel() + ' / ' + pad(cases.length);
    $('case-title').textContent = c.title;
    $('case-english').textContent = c.english;
    $('case-year').textContent = c.year;
    $('case-place').textContent = c.location;
    $('stock').textContent = 'CB ' + c.year + ' · ' + (c.id === 'press' ? 'B/W NEG' : 'COLOR NEG');
    $('synopsis').textContent = c.synopsis;
    document.title = c.title + ' · 倒片室';
    renderNotes();
    renderMonitor();
    renderSound();
    footer();
    $('strip').scrollLeft = 0;
  }
  function revealSelected() {
    const strip = $('strip');
    const clip = strip.querySelector('[data-frame="' + selected + '"]');
    if (!clip || strip.scrollWidth <= strip.clientWidth) return;
    const bounds = strip.getBoundingClientRect(),
      shot = clip.getBoundingClientRect();
    if (shot.left < bounds.left) strip.scrollLeft += shot.left - bounds.left;
    else if (shot.right > bounds.right) strip.scrollLeft += shot.right - bounds.right;
  }
  function halt() {
    clearTimeout(timer);
    timer = null;
    cancelAnimationFrame(clockFrame);
    if (playing) {
      playing = false;
      media.sound(false);
      foley.stop();
    }
  }
  function userSelect(id, focusClip = false) {
    halt();
    selected = id;
    renderMonitor();
    revealSelected();
    if (focusClip)
      $('strip')
        .querySelector('[data-frame="' + selected + '"]')
        .focus({ preventScroll: true });
  }
  function step(by, focusClip = false) {
    const s = state();
    const dest = s.order.indexOf(selected) + by;
    if (dest >= 0 && dest < s.order.length) userSelect(s.order[dest], focusClip);
  }
  function move(id, dest, focusClip = false) {
    const s = state(),
      source = s.order.indexOf(id);
    if (s.stage || source < 0 || dest < 0 || dest >= s.order.length) return;
    halt();
    s.order.splice(dest, 0, s.order.splice(source, 1)[0]);
    selected = id;
    feedback();
    save();
    renderMonitor();
    revealSelected();
    tell('镜头 ' + id + ' 已移到第 ' + (dest + 1) + ' 格');
    if (focusClip)
      $('strip')
        .querySelector('[data-frame="' + id + '"]')
        .focus();
  }
  function playFrame(index) {
    if (!playing) return;
    const s = state();
    if (index >= s.order.length) {
      halt();
      renderMonitor();
      tell('本卷放映结束');
      return;
    }
    selected = s.order[index];
    renderMonitor();
    revealSelected();
    if (audible && s.stage === 2) {
      const cue = foley.cues[item.id].findIndex((c) => c.target === selected);
      if (cue >= 0) foley.play(item.id, cue);
    }
    const start = performance.now();
    cancelAnimationFrame(clockFrame);
    function tick(now) {
      const frames = Math.min(cutLength * 24 - 1, Math.floor((now - start) * 0.024));
      $('timecode').textContent =
        '00:00:' + pad(index * cutLength + Math.floor(frames / 24)) + ':' + pad(frames % 24);
      if (playing) clockFrame = requestAnimationFrame(tick);
    }
    clockFrame = requestAnimationFrame(tick);
    timer = setTimeout(() => playFrame(index + 1), cutLength * 1000);
  }
  function startPlayback() {
    if (playing) {
      halt();
      renderMonitor();
      return;
    }
    playing = true;
    media.sound(audible, item.id);
    playFrame(0);
  }
  function openDialog(name, content, wide = false, titleId = 'dialog-heading') {
    halt();
    renderMonitor();
    foley.stop();
    cueRun++;
    if (!modal.open) returnFocus = document.activeElement;
    mode = name;
    modal.classList.toggle('lightbox', wide);
    $('modal-body').innerHTML = content;
    modal.setAttribute('aria-labelledby', titleId);
    if (!modal.open) modal.showModal();
    modal.scrollTop = 0;
    $('dismiss').focus({ preventScroll: true });
  }
  function closeDialog() {
    if (modal.open) modal.close();
  }
  function heading(kicker, title) {
    return (
      '<span class="small-en modal-kicker">' +
      kicker +
      '</span><h2 class="modal-title" id="dialog-heading">' +
      title +
      '</h2>'
    );
  }
  function library() {
    const list = cases
      .map(
        (c) =>
          '<button class="library-row" data-case="' +
          c.id +
          '"><img alt="" src="' +
          c.frames[cover[c.id]].image +
          '"><span><small>REEL ' +
          reel(c) +
          ' / ' +
          c.year +
          '</small><strong>' +
          c.title +
          '</strong></span><span class="library-status">' +
          stageName(states[c.id].stage) +
          ' ↗</span></button>',
      )
      .join('');
    openDialog('library', heading('FILM ARCHIVE', '胶片库') + '<div class="library-list">' + list + '</div>');
  }
  function help() {
    openDialog(
      'help',
      heading('EDITOR’S HANDBOOK', '操作指南') +
        '<ol class="help-list"><li><b>01　看片</b><p>点选下方镜头切换画面，用画面右上角的放大键看完整底片。点场记可以标记已读线索。</p></li>' +
        '<li><b>02　剪辑</b><p>按场记推断先后。拖动镜头，或选中后使用左移和右移。核对剪辑会告诉你接对了几处。</p></li>' +
        '<li><b>03　配声</b><p>顺序正确后，试听两段录音，选出各自对应的镜头。每段录音都附有声音描述。</p></li>' +
        '<li><b>键盘</b><p>左右方向键切换镜头，Shift 加方向键移位，空格放映，F 放大，Esc 关闭窗口。</p></li></ol><p class="guide-credit">三卷故事均属虚构。剧照为本作生成，拟音在浏览器中实时合成。</p>',
    );
  }
  function lightbox() {
    const f = frame(),
      pos = state().order.indexOf(selected);
    openDialog(
      'light',
      heading('FRAME ' + f.id + ' / ' + pad(pos + 1), f.title) +
        '<img class="lightbox-photo" alt="' +
        f.observation +
        '" src="' +
        f.image +
        '"><div class="light-nav"><button class="icon-btn" data-light="-1" aria-label="上一个镜头" ' +
        (!pos ? 'disabled' : '') +
        '>' +
        icon('left') +
        '</button><p class="modal-copy">' +
        f.observation +
        '</p><button class="icon-btn" data-light="1" aria-label="下一个镜头" ' +
        (pos === state().order.length - 1 ? 'disabled' : '') +
        '>' +
        icon('right') +
        '</button></div>',
      true,
    );
  }
  function syncDialog() {
    const s = state();
    const rows = foley.cues[item.id]
      .map((cue, i) => {
        const opts = s.order
          .map(
            (id, index) =>
              '<option value="' +
              id +
              '" ' +
              (s.links[i] === id ? 'selected' : '') +
              '>' +
              pad(index + 1) +
              '　' +
              frame(id).title +
              ' · ' +
              id +
              '</option>',
          )
          .join('');
        return (
          '<div class="cue-row"><button class="sound-play" data-cue="' +
          i +
          '">' +
          icon('play') +
          '<span>试听录音 ' +
          pad(i + 1) +
          '</span></button><p>' +
          cue.description +
          '</p><select data-link="' +
          i +
          '" aria-label="录音 ' +
          pad(i + 1) +
          ' 对应镜头"><option value="">选择对应镜头</option>' +
          opts +
          '</select></div>'
        );
      })
      .join('');
    openDialog(
      'sync',
      heading('SOUND SYNC / REEL ' + reel(), '给画面配声') +
        '<p class="modal-lead">画面已接好。两段散落的现场录音，各属于哪一格？</p><div class="cue-list">' +
        rows +
        '</div><p id="sync-msg" class="dialog-feedback" role="status"></p><div class="modal-actions"><button class="primary" data-act="check-sound">核对声轨 ' +
        icon('check') +
        '</button></div>',
    );
  }
  function verify() {
    const s = state();
    if (s.stage === 2) {
      result();
      return;
    }
    if (s.stage === 1) {
      syncDialog();
      return;
    }
    halt();
    renderMonitor();
    const correct = item.frames.map((f) => f.id).join('');
    const matches = s.order.slice(1).filter((id, i) => correct.includes(s.order[i] + id)).length;
    s.attempts++;
    if (matches < s.order.length - 1) {
      save();
      feedback('四处接点已接对 ' + matches + ' 处。再对照一下场记。');
      return;
    }
    s.stage = 1;
    save();
    feedback();
    syncDialog();
  }
  function result() {
    const done = Object.values(states).filter((s) => s.stage === 2).length;
    const next = nextOpen();
    openDialog(
      'result',
      heading('RESTORED PRINT / REEL ' + reel(), '《' + item.title + '》已修复') +
        '<img class="resolution-image" alt="" src="' +
        item.frames[cover[item.id]].image +
        '"><p class="modal-copy">' +
        item.epilogue +
        '</p><p class="modal-copy">已入库 ' +
        done +
        ' / ' +
        cases.length +
        ' 卷。</p><div class="modal-actions"><button class="primary" data-act="project">' +
        icon('play') +
        '放映修复版</button><button class="secondary" data-act="export">' +
        icon('download') +
        '保存接触印样</button><button class="text-btn" data-act="next-reel">' +
        (next ? '修复下一卷' : '查看胶片库') +
        '</button><button class="text-btn" data-act="reset">重剪本卷</button></div><p class="dialog-feedback" id="export-msg" role="status"></p>',
    );
  }
  function nextOpen() {
    const index = cases.indexOf(item);
    for (let offset = 1; offset < cases.length; offset++) {
      const c = cases[(index + offset) % cases.length];
      if (states[c.id].stage < 2) return c;
    }
  }
  async function previewCue(index, button) {
    const version = ++cueRun;
    for (const b of document.querySelectorAll('[data-cue]'))
      b.querySelector('span').textContent = '试听录音 ' + pad(+b.dataset.cue + 1);
    button.querySelector('span').textContent = '正在播放 ' + pad(index + 1);
    const ok = await foley.play(item.id, index);
    if (version !== cueRun || mode !== 'sync') return;
    if (!ok) $('sync-msg').textContent = '声音暂时无法播放，可根据下方描述匹配。';
    setTimeout(
      () => {
        if (version === cueRun && mode === 'sync')
          button.querySelector('span').textContent = '试听录音 ' + pad(index + 1);
      },
      ok ? foley.cues[item.id][index].duration * 1000 : 0,
    );
  }
  async function act(action, button) {
    const s = state();
    switch (action) {
      case 'check-sound':
        if (s.links.some((id) => !id)) {
          $('sync-msg').textContent = '请先为两段录音选择镜头。';
          return;
        }
        if (!foley.cues[item.id].every((cue, i) => cue.target === s.links[i])) {
          $('sync-msg').textContent = '声音和画面还没有对齐。再听一遍，留意动作发生的瞬间。';
          return;
        }
        s.stage = 2;
        save();
        footer();
        result();
        break;
      case 'project':
        closeDialog();
        startPlayback();
        $('play').focus({ preventScroll: true });
        $('still').scrollIntoView({ block: 'nearest' });
        break;
      case 'export': {
        const message = $('export-msg');
        button.disabled = true;
        try {
          const format = await media.exportSheet(item, s.attempts);
          message.textContent = format === 'print' ? '已打开打印窗口，可保存为 PDF。' : '接触印样已生成。';
        } catch {
          message.textContent = '暂时无法导出。可用本地静态服务器打开后重试。';
        } finally {
          button.disabled = false;
        }
        break;
      }
      case 'next-reel': {
        const next = nextOpen();
        if (next) {
          closeDialog();
          load(next);
          window.scrollTo(0, 0);
        } else library();
        break;
      }
      case 'reset':
        openDialog(
          'reset',
          heading('NEW CUT', '重新剪辑本卷？') +
            '<p class="modal-copy">本卷的剪辑顺序、配声和修复记录将清空。</p><div class="modal-actions"><button class="primary" data-act="confirm-reset">重新剪辑</button><button class="secondary" data-act="cancel-reset">保留记录</button></div>',
        );
        break;
      case 'confirm-reset':
        states[item.id] = restore(item);
        closeDialog();
        load(item);
        break;
      case 'cancel-reset':
        result();
        break;
    }
  }

  $('library').onclick = library;
  $('help').onclick = help;
  $('enlarge').onclick = lightbox;
  $('verify').onclick = verify;
  $('play').onclick = startPlayback;
  $('dismiss').onclick = closeDialog;
  $('sound').onclick = () => {
    audible = !audible;
    renderSound();
    save();
    if (playing) media.sound(audible, item.id);
    if (!audible) foley.stop();
  };
  $('prev').onclick = () => step(-1);
  $('next').onclick = () => step(1);
  $('move-back').onclick = () => move(selected, state().order.indexOf(selected) - 1);
  $('move-forward').onclick = () => move(selected, state().order.indexOf(selected) + 1);
  function stepNote(by) {
    const next = noteIndex + by;
    if (next < 0 || next >= item.clues.length) return;
    noteIndex = next;
    renderNotes();
    tell(item.clues[noteIndex]);
  }
  $('note-prev').onclick = () => stepNote(-1);
  $('note-next').onclick = () => stepNote(1);
  $('clues').onclick = (event) => {
    const button = event.target.closest('[data-note]');
    if (!button) return;
    const i = +button.dataset.note;
    state().marked[i] = !state().marked[i];
    save();
    renderNotes();
    $('clues')
      .querySelector('[data-note="' + i + '"]')
      .focus({ preventScroll: true });
  };
  const strip = $('strip');
  strip.onclick = (e) => {
    const b = e.target.closest('[data-frame]');
    if (b) userSelect(b.dataset.frame, true);
  };
  strip.ondragstart = (e) => {
    const b = e.target.closest('[data-frame]');
    if (!b || state().stage || playing) {
      e.preventDefault();
      return;
    }
    dragged = b.dataset.frame;
    e.dataTransfer.effectAllowed = 'move';
    e.dataTransfer.setData('text/plain', dragged);
  };
  function clearDrop() {
    strip.querySelectorAll('.drop').forEach((li) => li.classList.remove('drop'));
  }
  strip.ondragover = (e) => {
    const b = e.target.closest('[data-frame]');
    if (!dragged || !b) return;
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
    clearDrop();
    b.parentElement.classList.add('drop');
  };
  strip.ondrop = (e) => {
    e.preventDefault();
    const b = e.target.closest('[data-frame]');
    if (dragged && b) move(dragged, state().order.indexOf(b.dataset.frame), true);
    dragged = '';
    clearDrop();
  };
  strip.ondragend = () => {
    dragged = '';
    clearDrop();
  };
  modal.addEventListener('close', () => {
    if (modal.open) return;
    if (!playing) foley.stop();
    cueRun++;
    mode = '';
    if (!playing && returnFocus?.isConnected) returnFocus.focus({ preventScroll: true });
  });
  modal.onclick = (event) => {
    if (event.target === modal) {
      const rect = modal.getBoundingClientRect();
      if (
        event.clientX < rect.left ||
        event.clientX > rect.right ||
        event.clientY < rect.top ||
        event.clientY > rect.bottom
      )
        closeDialog();
      return;
    }
    const b = event.target.closest('button');
    if (!b) return;
    if (b.dataset.case) {
      closeDialog();
      load(cases.find((c) => c.id === b.dataset.case));
      window.scrollTo(0, 0);
    } else if (b.dataset.light) {
      step(+b.dataset.light);
      lightbox();
    } else if (b.dataset.cue !== undefined) previewCue(+b.dataset.cue, b);
    else if (b.dataset.act) act(b.dataset.act, b);
  };
  modal.onchange = (e) => {
    if (e.target.dataset.link === undefined) return;
    state().links[+e.target.dataset.link] = e.target.value;
    save();
    $('sync-msg').textContent = '';
  };
  document.addEventListener('keydown', (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.isComposing) return;
    const direction = e.key === 'ArrowLeft' ? -1 : e.key === 'ArrowRight' ? 1 : 0;
    if (modal.open) {
      if (mode === 'light' && direction) {
        e.preventDefault();
        step(direction);
        lightbox();
      }
      return;
    }
    if (direction) {
      e.preventDefault();
      if (e.shiftKey) move(selected, state().order.indexOf(selected) + direction, true);
      else step(direction, !!document.activeElement.closest('.clip'));
    } else if (e.key.toLowerCase() === 'f') {
      e.preventDefault();
      lightbox();
    } else if (
      e.code === 'Space' &&
      !e.repeat &&
      (!document.activeElement.closest('button') || document.activeElement.matches('#play,.clip'))
    ) {
      e.preventDefault();
      startPlayback();
    }
  });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
      halt();
      foley.stop();
      renderMonitor();
    }
  });
  window.addEventListener('pagehide', () => {
    halt();
    foley.stop();
  });
  matchMedia('(max-width:720px)').addEventListener('change', () => renderMonitor());
  load(item);
})();
