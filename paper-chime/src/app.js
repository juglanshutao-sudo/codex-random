(() => {
  'use strict';

  const byId = id => document.getElementById(id);
  const library = ChimeLibrary.create(ChimeMusic.songs);
  const cases = ChimeCases.create(ChimeMusic.songs);
  const instrument = ChimeMusic.createInstrument();
  const englishTitles = ['Rain on the Eaves', 'Letters on the Wing', 'The Midnight Local'];
  const panel = byId('panel');
  const panelBody = byId('panel-body');
  const roll = ChimeRoll.mount(byId('roll-host'), {
    onToggle(step, pitch) {
      const model = cases.current ? cases : library;
      const adding = !model.score.notes.some(([s, p]) => step === s && pitch === p);
      if (!model.toggle(step, pitch)) return;
      if (cases.current) {
        stopExcerpt();
        caseFeedback = '';
      }
      render();
      if (adding && !playing) audition(pitch);
    },
    onPreview: pitch => {
      if (excerptMode) stopExcerpt();
      audition(pitch);
    },
    onSeek: step => {
      if (cases.current) {
        stopExcerpt();
        cursor = step;
        roll.setPlayhead(step, { scroll:true });
      } else seek(step);
    },
  });
  const caseView = ChimeCaseView.mount(byId('case-docket'), {
    onReference: () => playExcerpt('reference'),
    onCompare: () => playExcerpt('compare'),
    onCheck: checkRepair,
    onHint: giveHint,
    onCollect: collectRepair,
    onNext: nextRepair,
    onRestart: restartRepair,
    onPick: showCases,
  }, byId('case-listen'));

  let cursor = (cases.current?.bar || 0) * 8;
  let playing = false;
  let looping = false;
  let ended = false;
  let generation = 0;
  let pendingStart = false;
  let timer = 0;
  let origin = 0;
  let nextStep = 0;
  let passEnd = 0;
  let lastDrawn = -1;
  let noticeTimer;
  let excerptMode = null;
  let excerptToken = 0;
  let excerptTimer = 0;
  let caseFeedback = '';

  function icon(name) {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('class', 'icon');
    svg.setAttribute('aria-hidden', 'true');
    const use = document.createElementNS(svg.namespaceURI, 'use');
    use.setAttribute('href', '#i-' + name);
    svg.append(use);
    return svg;
  }

  function element(tag, className, text) {
    const item = document.createElement(tag);
    if (className) item.className = className;
    if (text !== undefined) item.textContent = text;
    return item;
  }

  function button(className, label, action, iconName) {
    const item = element('button', className);
    item.type = 'button';
    if (iconName) item.append(icon(iconName));
    item.append(element('span', '', label));
    item.addEventListener('click', action);
    return item;
  }

  function notice(text) {
    clearTimeout(noticeTimer);
    byId('notice').textContent = text;
    noticeTimer = setTimeout(() => { byId('notice').textContent = ''; }, 3200);
  }

  function showPanel(kicker, title) {
    byId('panel-kicker').textContent = kicker;
    byId('panel-title').textContent = title;
    panelBody.replaceChildren();
    if (!panel.open) panel.showModal();
    panel.scrollTop = 0;
  }

  function panelMessage(text) {
    let message = panelBody.querySelector('.panel-message');
    if (!message) {
      message = element('p', 'panel-message');
      message.setAttribute('role', 'alert');
      panelBody.append(message);
    }
    message.textContent = text;
  }

  function printClock(seconds) {
    const total = Math.max(0, Math.floor(seconds));
    return Math.floor(total / 60) + ':' + String(total % 60).padStart(2, '0');
  }

  function renderTransport() {
    const score = library.score;
    const interval = ChimeMusic.stepSeconds(score.bpm);
    const label = playing || pendingStart ? '暂停播放' : '播放纸带';
    const play = byId('play');
    play.replaceChildren(icon(playing || pendingStart ? 'pause' : 'play'), element('span', '', label));
    play.setAttribute('aria-label', label);
    byId('loop').setAttribute('aria-pressed', String(looping));
    byId('elapsed').textContent = printClock((ended ? score.steps : cursor) * interval);
    byId('duration').textContent = printClock(score.steps * interval);
  }

  function render() {
    const commission = cases.current;
    const model = commission ? cases : library;
    const score = model.score;
    const index = ChimeMusic.songs.findIndex(song => song.id === score.id);
    const original = index >= 0;
    const caseIndex = commission ? cases.entries.findIndex(item => item.id === commission.id) : -1;
    byId('catalog-label').textContent = commission ? '残谱修复室' : original ? '馆藏曲谱' : '我的纸带';
    byId('catalog-id').textContent = commission || original ? 'Nº ' + String((commission ? caseIndex : index) + 1).padStart(2, '0') : 'MANUSCRIPT';
    const title = byId('score-title');
    title.textContent = score.title;
    title.title = score.title;
    title.classList.toggle('long-title', Array.from(score.title).length > 13);
    document.title = score.title + (commission ? ' · 回针残谱修复室' : ' · 回针纸带八音盒');
    const sourceIndex = ChimeMusic.songs.findIndex(song => song.title === score.title);
    byId('subtitle').textContent = sourceIndex >= 0 ? englishTitles[sourceIndex] : 'A Paper Chime Composition';
    byId('song-description').textContent = commission?.story || score.description || '十五枚簧片，奏出你写下的旋律。';
    byId('tempo').value = score.bpm;
    byId('tempo-number').value = score.bpm;
    byId('tempo').setAttribute('aria-valuetext', score.bpm + ' 拍每分钟');
    byId('length').value = score.steps;
    byId('undo').disabled = !model.canUndo;
    byId('redo').disabled = !model.canRedo;
    const isCase = Boolean(commission);
    const restored = isCase && cases.completed() && cases.isComplete;
    document.body.classList.toggle('is-case', isCase);
    document.body.classList.toggle('case-solved', restored);
    document.querySelector('.cover-copy > .transport').hidden = isCase;
    byId('rename').hidden = isCase;
    byId('export').hidden = isCase;
    byId('studio').hidden = !isCase;
    byId('case-meta').hidden = !isCase;
    byId('case-meta').textContent = score.bpm + ' BPM　·　4/4 拍';
    byId('desk-heading').textContent = isCase ? '打孔修谱台' : '纸带工作台';
    byId('shelf-nav').classList.toggle('nav-current', !isCase);
    byId('desk-nav').classList.toggle('nav-current', isCase);
    byId('save-state').textContent = isCase ? '可编辑红框标记的小节' : !library.storageOK ? '临时编辑 · 可导出文件保存' : original ? '编辑将自动另存为我的纸带' : '已保存在此浏览器';
    caseView.render(isCase ? {
      index: caseIndex, bar: commission.bar, total: cases.entries.length,
      task: commission.task, solved: restored, status: caseFeedback,
    } : null);
    caseView.setReferencePlaying(excerptMode);
    roll.render(score);
    roll.setRepairBar(isCase ? commission.bar : null);
    cursor = Math.min(cursor, score.steps - 1);
    roll.setPlayhead(cursor);
    renderTransport();
  }

  async function resumeAudio() {
    let timeout;
    try {
      await Promise.race([instrument.resume(), new Promise((_, reject) => {
        timeout = setTimeout(() => reject(new Error('audio timeout')), 2500);
      })]);
    } finally {
      clearTimeout(timeout);
    }
  }

  async function audition(pitch) {
    try {
      await resumeAudio();
      instrument.strike(pitch);
    } catch {
      notice('音频设备暂不可用。仍可编辑纸带和导出 WAV。');
    }
  }

  function pause({ silence = true } = {}) {
    generation++;
    pendingStart = false;
    clearInterval(timer);
    playing = false;
    if (silence) instrument.stop();
    renderTransport();
  }

  // The visible transport uses elapsed time. Audio gets a short look-ahead against
  // its own clock so DOM work between ticks does not alter a note's onset.
  function tick() {
    const score = library.score;
    const interval = ChimeMusic.stepSeconds(score.bpm);
    const now = performance.now() / 1000;
    const position = (now - origin) / interval;
    const step = Math.floor(position);
    if (!looping && step >= passEnd) {
      cursor = score.steps - 1;
      ended = true;
      roll.setPlayhead(cursor);
      pause({ silence: false });
      return;
    }
    if (step >= 0 && lastDrawn !== step) {
      cursor = step % score.steps;
      lastDrawn = step;
      roll.setPlayhead(cursor, { scroll: true });
      byId('elapsed').textContent = printClock(cursor * interval);
    }
    // Avoid replaying a backlog after a browser or device stall.
    nextStep = Math.max(nextStep, Math.ceil((now - origin - 0.085) / interval));
    const horizon = (now + 0.095 - origin) / interval;
    while (nextStep <= horizon && (looping || nextStep < passEnd)) {
      const target = nextStep % score.steps;
      const audioTime = instrument.now() + Math.max(0, origin + nextStep * interval - now);
      for (const [noteStep, pitch] of score.notes) {
        if (noteStep === target) instrument.strike(pitch, audioTime);
      }
      nextStep++;
    }
  }

  async function start() {
    if (playing || pendingStart) return;
    if (ended) cursor = 0;
    ended = false;
    const token = ++generation;
    pendingStart = true;
    renderTransport();
    try {
      await resumeAudio();
      if (token !== generation) return;
      playing = true;
      pendingStart = false;
      origin = performance.now() / 1000 + 0.05 - cursor * ChimeMusic.stepSeconds(library.score.bpm);
      nextStep = cursor;
      passEnd = library.score.steps;
      lastDrawn = cursor - 1;
      tick();
      timer = setInterval(tick, 24);
      renderTransport();
    } catch {
      if (token === generation) {
        pause();
        notice('无法启用音频，请检查设备后再播放。');
      }
    }
  }

  function seek(step) {
    const resume = playing || pendingStart;
    pause();
    cursor = step;
    ended = false;
    roll.setPlayhead(step, { scroll: true });
    renderTransport();
    if (resume) start();
  }

  function changeTiming(action) {
    const resume = playing || pendingStart;
    pause();
    action();
    ended = false;
    render();
    if (resume) start();
  }

  function switchScore(action) {
    pause();
    stopExcerpt();
    cases.leave();
    caseFeedback = '';
    action();
    cursor = 0;
    ended = false;
    render();
    roll.reveal(0);
    panel.close();
  }

  function stopExcerpt(silence = true) {
    excerptToken++;
    clearInterval(excerptTimer);
    if (excerptMode && silence) instrument.stop();
    excerptMode = null;
    caseView.setReferencePlaying(null);
  }

  async function playExcerpt(mode) {
    if (!cases.current) return;
    const stopping = mode === excerptMode;
    stopExcerpt();
    if (stopping) return;
    const score = mode === 'reference' ? cases.target : cases.score;
    const firstStep = cases.current.bar * 8;
    const interval = ChimeMusic.stepSeconds(score.bpm);
    const token = excerptToken;
    excerptMode = mode;
    caseView.setReferencePlaying(mode);
    roll.clearHint();
    try {
      await resumeAudio();
      if (token !== excerptToken) return;
      instrument.stop();
      const startTime = instrument.now() + 0.05;
      for (const [step, pitch] of score.notes) {
        if (step >= firstStep && step < firstStep + 8) {
          instrument.strike(pitch, startTime + (step - firstStep) * interval);
        }
      }
      const clock = performance.now() + 50;
      cursor = firstStep;
      roll.setPlayhead(cursor, { scroll:true });
      excerptTimer = setInterval(() => {
        const elapsed = Math.max(0, Math.floor((performance.now() - clock) / (interval * 1000)));
        if (elapsed < 8) {
          cursor = firstStep + elapsed;
          roll.setPlayhead(cursor, { scroll:true });
        } else {
          stopExcerpt(false);
        }
      }, 25);
    } catch {
      if (token === excerptToken) {
        stopExcerpt();
        caseFeedback = '音频设备暂不可用。点提示，也可以按音高和拍位修复。';
        caseView.message(caseFeedback);
      }
    }
  }

  function checkRepair() {
    stopExcerpt();
    const { solved, missing, extra } = cases.check();
    caseFeedback = solved ? '所有音孔都与原段吻合。' : [
      missing ? '还缺 ' + missing + ' 个孔' : '',
      extra ? '多出 ' + extra + ' 个孔' : '',
    ].filter(Boolean).join('，') + '。可以再听原段，或点提示。';
    roll.clearHint();
    render();
    caseView.message(caseFeedback);
  }

  function giveHint() {
    stopExcerpt();
    const hint = cases.hint();
    if (Number.isInteger(hint.step)) roll.markHint(hint.step, hint.pitch ?? null);
    caseFeedback = hint.text;
    caseView.message(caseFeedback);
  }

  function collectRepair() {
    if (!cases.isComplete || !cases.completed()) return;
    const restored = { ...cases.score, title: cases.score.title + ' · 修复版' };
    switchScore(() => library.importScore(ChimeLibrary.serialize(restored)));
    notice('修复版已收入曲谱架，可继续改编或导出');
  }

  function openCase(id, reset = false) {
    stopExcerpt();
    pause();
    cases.select(id);
    if (reset) cases.reset(id);
    cursor = cases.current.bar * 8;
    ended = false;
    caseFeedback = '';
    render();
    roll.clearHint();
    roll.reveal(cursor);
    panel.close();
  }

  function restartRepair() {
    showPanel('RESTORATION', '重新修复这份残谱？');
    panelBody.append(element('p', '', '这份委托将回到最初的受损状态。已收入曲谱架的修复版会保留。'));
    const buttons = element('div', 'dialog-actions');
    buttons.append(button('outline', '继续当前委托', () => panel.close()), button('primary', '重新开始', () => openCase(cases.activeId, true)));
    panelBody.append(buttons);
  }

  function nextRepair() {
    const index = cases.entries.findIndex(item => item.id === cases.activeId);
    if (index + 1 < cases.entries.length) openCase(cases.entries[index + 1].id);
    else showCases();
  }

  function showCases() {
    showPanel('RESTORATION ARCHIVE', '修谱委托册');
    cases.entries.forEach((item, i) => {
      const choice = element('button', 'case-list');
      choice.append(element('strong', '', String(i + 1).padStart(2, '0') + '　' + item.title),
        element('small', '', (cases.completed(item.id) ? '已修复 · ' : '') + item.task));
      choice.addEventListener('click', () => openCase(item.id));
      panelBody.append(choice);
    });
    panelBody.append(button('outline shelf-new', '进入自由作曲', () => switchScore(() => {}), 'edit'));
  }

  function entry(title, details, action, iconName) {
    const item = element('button', 'export-choice');
    item.append(icon(iconName));
    const copy = element('span');
    copy.append(element('strong', '', title), element('small', '', details));
    item.append(copy);
    item.addEventListener('click', action);
    return item;
  }

  function showShelf() {
    showPanel('SCORE LIBRARY', '曲谱架');
    const addRow = (score, index, user) => {
      const row = element('div', 'shelf-row');
      row.dataset.selected = String(score.id === library.selectedId);
      const choice = element('button', 'shelf-choice');
      choice.append(element('i', 'shelf-num', user ? '♪' : String(index + 1).padStart(2, '0')));
      const copy = element('span');
      copy.append(element('strong', '', score.title), element('small', '', score.steps / 8 + ' 小节 · ' + score.bpm + ' BPM · ' + score.notes.length + ' 孔'));
      choice.append(copy);
      choice.addEventListener('click', () => switchScore(() => library.select(score.id)));
      row.append(choice);
      if (user) {
        const remove = element('button', 'icon-btn');
        remove.setAttribute('aria-label', '删除「' + score.title + '」');
        remove.append(icon('trash'));
        remove.addEventListener('click', () => confirmRemove(score));
        row.append(remove);
      }
      panelBody.append(row);
    };
    panelBody.append(element('h3', '', '馆藏曲谱'));
    ChimeMusic.songs.forEach((song, i) => addRow(song, i, false));
    panelBody.append(element('h3', '', '我的纸带'));
    const mine = library.list();
    if (!mine.length) panelBody.append(element('p', '', '改编馆藏曲谱或新建纸带后，作品会出现在这里。'));
    mine.forEach((song, i) => addRow(song, i, true));
    const actions = element('div', 'shelf-tools');
    actions.append(button('outline shelf-new', '新建纸带', () => nameScore(true), 'plus'), button('outline shelf-new', '导入曲谱文件', importFile));
    panelBody.append(actions);
  }

  function confirmRemove(score) {
    showPanel('SCORE LIBRARY', '删除这张纸带？');
    panelBody.append(element('p', '', '「' + score.title + '」将从此浏览器的曲谱架移除。'));
    const actions = element('div', 'dialog-actions');
    actions.append(button('outline', '保留', showShelf), button('primary', '删除纸带', () => {
      const wasSelected = score.id === library.selectedId;
      const removed = library.remove(score.id);
      if (removed && wasSelected) {
        pause();
        cursor = 0;
        ended = false;
      }
      render();
      showShelf();
      if (!removed) panelMessage('曲谱架已在其他窗口更新。请核对曲目后再删除。');
    }));
    panelBody.append(actions);
  }

  function nameScore(isNew) {
    showPanel('MANUSCRIPT', isNew ? '新建纸带' : '修改曲名');
    const form = element('form');
    const label = element('label', 'dialog-label', '曲名');
    const input = element('input', 'text-input');
    input.type = 'text';
    input.maxLength = 80;
    input.required = true;
    input.value = isNew ? '未题名纸带' : library.score.title;
    label.append(input);
    const actions = element('div', 'dialog-actions');
    const submit = element('button', 'primary', isNew ? '开始打孔' : '保存曲名');
    submit.type = 'submit';
    actions.append(submit);
    form.append(label, actions);
    form.addEventListener('submit', event => {
      event.preventDefault();
      const title = input.value.trim();
      if (!title) { input.focus(); return; }
      if (isNew) switchScore(() => library.newScore(title));
      else { library.rename(title); render(); panel.close(); }
    });
    panelBody.append(form);
    input.focus();
    input.select();
  }

  function download(content, type, filename) {
    const url = URL.createObjectURL(new Blob([content], { type }));
    const anchor = element('a');
    anchor.href = url;
    anchor.download = filename;
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 15000);
  }

  function showExport() {
    showPanel('PAPER CHIME EDITIONS', '导出曲谱');
    const score = library.score;
    const basename = score.title.replace(/[<>:"/\\|?*\u0000-\u001f]/g, '_');
    panelBody.append(
      entry('WAV 音频', '含簧片尾音，可在播放器中收听', () => {
        download(ChimeMusic.renderWav(score), 'audio/wav', basename + '.wav');
        panel.close();
        notice('已生成 WAV 音频');
      }, 'note'),
      entry('打印打孔纸带', 'A4 横向，附校准尺与接纸标记', () => {
        if (ChimePrint.open(score)) panel.close();
        else panelMessage('请允许浏览器打开打印窗口，再试一次。');
      }, 'print'),
      entry('可编辑曲谱文件', '将音孔和速度带到另一台设备，继续创作', () => {
        download(ChimeLibrary.serialize(score), 'application/json', basename + '.chime.json');
        panel.close();
        notice('已生成可编辑曲谱文件');
      }, 'export')
    );
  }

  function importFile() {
    const picker = element('input');
    picker.type = 'file';
    picker.accept = '.json,application/json';
    picker.addEventListener('change', async () => {
      const file = picker.files[0];
      if (!file) return;
      try {
        if (file.size > 131072) throw new Error('文件过大，请选择回针导出的曲谱。');
        const text = await file.text();
        const id = library.importScore(text);
        switchScore(() => library.select(id));
        notice('已导入曲谱');
      } catch (error) {
        panelMessage(error.message || '无法读取该曲谱文件。');
      }
    });
    picker.click();
  }

  function showHelp() {
    showPanel('OPERATOR’S MANUAL', '使用手册');
    const sections = [
      ['修好一小节', '进「修谱室」接一份委托。先听原段，再听同一小节的待修段，在纸带标记的小节里打孔、补孔。点「核对纸带」检查差异，提示会逐步给出拍位和音名。修复后可把整首曲子收入曲谱架。'],
      ['让纸带发声', '点「播放纸带」试听。点左边的音名可单独试听一枚簧片，点小节编号可跳到该小节。循环按钮会让纸带从头再走一遍。'],
      ['打一排音孔', '横向每格是一个八分音符，纵向从 C4 到 C6。同一列打几个孔，就能听到和音。在格子里可用方向键移动，用空格或回车打孔、补孔。手机上横向滑动纸带即可查看后续小节。'],
      ['收起你的曲子', '编辑馆藏曲谱时，曲谱架会保留一份个人改编。此浏览器保存作品。换设备或清理数据之前，可从「导出曲谱」保存可编辑文件。'],
      ['装进实体机芯', '打印时选择 A4 横向、实际大小 100%，先量校准尺。不同机芯的音序、孔距和重复拨音间隔有差异，请按实物核对后打孔。'],
    ];
    for (const [title, body] of sections) panelBody.append(element('h3', '', title), element('p', '', body));
  }

  byId('play').onclick = () => playing || pendingStart ? pause() : start();
  byId('rewind').onclick = () => seek(0);
  byId('loop').onclick = () => {
    looping = !looping;
    if (playing && !looping) {
      const { steps, bpm } = library.score;
      const elapsedSteps = (performance.now() / 1000 - origin) / ChimeMusic.stepSeconds(bpm);
      passEnd = (Math.floor(Math.max(0, elapsedSteps) / steps) + 1) * steps;
    }
    renderTransport();
  };
  byId('shelf-nav').onclick = showShelf;
  byId('desk-nav').onclick = showCases;
  byId('studio').onclick = () => switchScore(() => {});
  byId('help-nav').onclick = showHelp;
  byId('export').onclick = showExport;
  byId('rename').onclick = () => nameScore(false);
  byId('close').onclick = () => panel.close();
  function historyEdit(method) {
    if (cases.current) {
      stopExcerpt();
      cases[method]();
      caseFeedback = '';
      roll.clearHint();
      render();
    } else changeTiming(() => library[method]());
  }
  byId('undo').onclick = () => historyEdit('undo');
  byId('redo').onclick = () => historyEdit('redo');
  byId('tempo').oninput = event => { byId('tempo-number').value = event.target.value; };
  byId('tempo').onchange = event => changeTiming(() => library.setTempo(event.target.value));
  byId('length').onchange = event => {
    const length = Number(event.target.value);
    const removed = library.score.notes.filter(([step]) => step >= length).length;
    changeTiming(() => library.setLength(length));
    if (removed) notice('已收起后四小节，可点撤销恢复音孔。');
  };
  panel.addEventListener('click', event => {
    const rect = panel.getBoundingClientRect();
    if (event.target === panel && (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom)) panel.close();
  });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && (playing || pendingStart)) pause();
    if (document.hidden && excerptMode) stopExcerpt();
  });
  document.addEventListener('keydown', event => {
    if (panel.open || event.isComposing || event.target.closest('input,select,textarea')) return;
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'z') {
      event.preventDefault();
      (event.shiftKey ? byId('redo') : byId('undo')).click();
    } else if (event.code === 'Space' && !event.repeat && !event.target.closest('button,a,[role="gridcell"]')) {
      event.preventDefault();
      if (cases.current) playExcerpt('compare');
      else byId('play').click();
    }
  });

  render();
  roll.reveal(cursor);
})();
