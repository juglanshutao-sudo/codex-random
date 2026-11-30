(() => {
  'use strict';

  const $ = id => document.getElementById(id);
  const {presets, clone, normalize, mutate} = LoomPatterns;
  let storage;
  try { storage = window.localStorage; } catch { /* Private windows may block storage. */ }
  const library = LoomLibrary.create(storage, normalize);
  let current = library.loadDraft() || clone(presets[0]);
  const past = [];
  const future = [];
  const languageKey = 'shuttle-score.language';
  let english = false;
  try { english = storage.getItem(languageKey) === 'en'; } catch { /* Chinese is the default. */ }
  const t = (zh, en) => english ? en : zh;
  const structureNames = {diamond: ['菱纹', 'Diamond'], twill: ['斜纹', 'Twill'], block: ['方格', 'Check'], wave: ['波纹', 'Wave']};
  const colorNames = [['底纱', 'Ground yarn'], ['浅色纱', 'Light yarn'], ['主花纱', 'Main accent yarn'], ['辅花纱', 'Second accent yarn']];
  const staticText = Array.from(document.querySelectorAll('[data-en]'), node => [node, node.textContent]);
  const staticLabels = Array.from(document.querySelectorAll('[data-label-en]'), node => [node, node.getAttribute('aria-label')]);
  const descriptionMeta = document.querySelector('meta[name="description"]');
  const defaultDescription = descriptionMeta.content;
  const optionName = (control, value) => Array.from($(control).options).find(option => option.value === value).text;
  function titleOf(pattern) {
    const preset = presets.find(item => item.id === pattern.id);
    return english && preset && pattern.name === preset.name ? pattern.en : pattern.name;
  }
  let activeStep = -1;
  let visualFrame = 0;
  let toastTimer;
  const cells = [];
  const colorInputs = [];
  const shelfItems = [];
  const bars = [];
  const noteMarks = [];
  const rowLabels = [];
  const dialog = $('dialog');
  const player = LoomAudio.createPlayer({
    getPattern: () => current,
    onStep: highlightStep,
    onError: () => {
      stopped();
      toast(() => t('声音播放中断，可以重新播放。', 'Audio playback was interrupted. Press Play to resume.'));
    }
  });

  let toastMessage;
  function toast(getMessage) {
    toastMessage = getMessage;
    $('toast').textContent = getMessage();
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { toastMessage = null; $('toast').textContent = ''; }, 3300);
  }

  function rememberDraft() {
    try {
      library.saveDraft(current);
    } catch {
      $('storage-status').hidden = false;
    }
  }

  function commit(next) {
    if (JSON.stringify(current) === JSON.stringify(next)) return;
    past.push(current);
    if (past.length > 96) past.shift();
    future.length = 0;
    current = next;
    rememberDraft();
    render();
  }

  function historyMove(backward) {
    const from = backward ? past : future;
    if (!from.length) return;
    (backward ? future : past).push(current);
    current = from.pop();
    rememberDraft();
    render();
  }

  function make(tag, className, content) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (content !== undefined) node.textContent = content;
    return node;
  }

  function switchPattern(pattern) {
    stop();
    commit(clone(pattern));
    if (window.scrollY > $('stage-box').getBoundingClientRect().height / 2) {
      window.scrollTo({top: 0, behavior: 'instant'});
    }
  }

  function initGrid() {
    for (let row = 0; row < 8; row++) {
      const mark = make('span', '', String(row + 1));
      rowLabels.push(mark);
      $('y-axis').append(mark);
      const bar = make('span', 'step-column');
      const notes = make('span', 'step-notes');
      const marks = Array.from({length:8}, () => make('i'));
      notes.append(...marks.slice().reverse());
      noteMarks.push(marks);
      bar.append(notes, make('small', '', String(row + 1)));
      bars.push(bar);
      $('step-bars').append(bar);
      for (let col = 0; col < 8; col++) {
        const cell = make('button');
        cell.type = 'button';
        cell.tabIndex = row === 0 && col === 0 ? 0 : -1;
        cell.addEventListener('focus', () => {
          for (const other of cells) other.tabIndex = other === cell ? 0 : -1;
        });
        cell.addEventListener('keydown', event => {
          const shifts = {ArrowDown: [1,0], ArrowUp: [-1,0], ArrowLeft: [0,-1], ArrowRight: [0,1]};
          if (!Object.hasOwn(shifts, event.key)) return;
          event.preventDefault();
          const [dr, dc] = shifts[event.key];
          cells[((row + dr + 8) % 8) * 8 + ((col + dc + 8) % 8)].focus();
        });
        cell.addEventListener('click', () => {
          const next = clone(current);
          next.grid[row][col] ^= 1;
          commit(next);
        });
        cells.push(cell);
        $('grid').append(cell);
      }
    }
  }

  function initColors() {
    colorNames.forEach((_, index) => {
      const label = make('label', 'color-holder');
      const input = make('input');
      input.type = 'color';
      input.addEventListener('change', () => {
        const next = clone(current);
        next.colors[index] = input.value;
        commit(next);
      });
      label.append(input);
      $('thread-colors').append(label);
      $('palette-key').append(make('i'));
      colorInputs.push(input);
    });
  }

  function initShelf() {
    presets.forEach((preset, index) => {
      const button = make('button', 'sample');
      button.type = 'button';
      const art = make('div', 'sample-art');
      const canvas = make('canvas');
      canvas.setAttribute('aria-hidden', 'true');
      art.append(canvas);
      const description = make('div', 'sample-text');
      const title = make('b');
      const detail = make('span', 'shelf-voice');
      description.append(make('span', 'shelf-no', String(index + 1).padStart(2, '0')), title, detail);
      button.addEventListener('click', () => switchPattern(preset));
      button.append(art, description);
      $('shelf').append(button);
      shelfItems.push({preset, canvas, button, title, detail});
    });
  }

  function drawVisuals() {
    visualFrame = 0;
    Fabric.draw($('fabric'), current, {kind:'stage'});
    for (const item of shelfItems) Fabric.draw(item.canvas, item.preset, {kind:'thumb'});
    if (dialog.open && !$('pane-expand').hidden) {
      Fabric.draw($('expanded-canvas'), current, {kind:'print'});
    }
  }

  function queueDraw() {
    if (!visualFrame) visualFrame = requestAnimationFrame(drawVisuals);
  }

  function renderTempo(value) {
    $('tempo-value').textContent = value + ' BPM';
    $('meter').replaceChildren(document.createTextNode(value + ' '), make('small', '', 'BPM'));
  }

  function render() {
    const presetIndex = presets.findIndex(item => item.id === current.id);
    const exactPreset = presets.findIndex(item => LoomLibrary.encode(item) === LoomLibrary.encode(current));
    const number = String(presetIndex + 1).padStart(2, '0');
    $('catalog').textContent = presetIndex < 0 ? t('个人织谱 / CUSTOM SCORE', 'Custom score')
      : t('织物样本 / STUDY No. ', 'Textile study No. ') + number + (exactPreset < 0 ? t(' · 变体', ' · Variation') : '');
    const title = titleOf(current);
    const subtitle = title === current.en ? current.name : current.en;
    $('pattern-title').textContent = title;
    $('pattern-en').textContent = subtitle;
    $('pattern-en').hidden = subtitle === title;
    $('pattern-en').lang = subtitle === current.en ? 'en' : 'zh-CN';
    const structure = t(...structureNames[current.structure]);
    $('structure-caption').textContent = structure + t(' / 4 色', ' / 4 colors');
    $('fabric').setAttribute('aria-label', t(title + '，' + structure + '四色织物布样', title + ', four-color ' + structure.toLowerCase() + ' swatch'));
    $('undo').disabled = !past.length;
    $('redo').disabled = !future.length;
    $('tempo').value = current.tempo;
    $('scale').value = current.scale;
    $('voice').value = current.voice;
    renderTempo(current.tempo);
    current.grid.forEach((row, r) => {
      row.forEach((bit, c) => cells[r * 8 + c].setAttribute('aria-pressed', String(Boolean(bit))));
      row.forEach((bit, c) => noteMarks[r][c].classList.toggle('note', Boolean(bit)));
    });
    current.colors.forEach((color, i) => {
      const input = colorInputs[i];
      input.value = color;
      input.parentElement.style.backgroundColor = color;
      input.parentElement.title = t(...colorNames[i]) + ' ' + color;
      $('palette-key').children[i].style.background = color;
    });
    shelfItems.forEach(({button}, i) => {
      if (i === exactPreset) button.setAttribute('aria-current', 'true');
      else button.removeAttribute('aria-current');
    });
    queueDraw();
  }

  function highlightStep(step) {
    if (activeStep !== -1) {
      rowLabels[activeStep].classList.remove('active');
      bars[activeStep].classList.remove('active');
      cells.slice(activeStep * 8, activeStep * 8 + 8).forEach(cell => cell.classList.remove('sounding'));
    }
    activeStep = step;
    if (step !== -1) {
      rowLabels[step].classList.add('active');
      bars[step].classList.add('active');
      cells.slice(step * 8, step * 8 + 8).forEach(cell => cell.classList.add('sounding'));
    }
    $('sequence-label').textContent = step < 0 ? t('8 步循环', '8-step loop') : t('第 ' + (step + 1) + ' / 8 步', 'Step ' + (step + 1) + ' / 8');
  }

  function playbackButton(playing) {
    $('play-label').textContent = playing ? t('停止播放', 'Stop') : t('播放织谱', 'Play score');
    $('play-icon').setAttribute('href', playing ? '#i-stop' : '#i-play');
    $('play').setAttribute('aria-pressed', String(playing));
  }

  function stopped() {
    highlightStep(-1);
    playbackButton(false);
  }

  function stop() {
    player.stop();
    stopped();
  }

  async function togglePlay() {
    if (player.isPlaying()) { stop(); return; }
    playbackButton(true);
    try { await player.play(); }
    catch { stopped(); toast(() => t('无法启动声音，请检查浏览器的音频权限。', 'Sound could not start. Check your browser’s audio permissions.')); }
  }

  function openPane(key, title) {
    $('dialog-title').textContent = title;
    $('dialog-status').textContent = '';
    for (const section of dialog.querySelectorAll('section')) section.hidden = section.id !== 'pane-' + key;
    dialog.classList.toggle('expanded', key === 'expand');
    if (!dialog.open) dialog.showModal();
    dialog.scrollTop = 0;
    if (key === 'expand') queueDraw();
  }

  function showLibrary() {
    openPane('library', t('我的样本册', 'Library'));
    const list = $('saved-list');
    list.replaceChildren();
    let entries;
    try {
      entries = library.list();
    } catch {
      list.append(make('p', 'empty-library', t('浏览器无法读取本机样本册。你仍可以导入、编辑和导出织谱文件。', 'Local storage is unavailable. You can still import, edit and export score files.')));
      return;
    }
    if (!entries.length) {
      list.append(make('p', 'empty-library', t('样本册还是空的。把工作台上的织谱存进来，或导入一份织谱文件。', 'Your library is empty. Save a swatch from the studio or import a score file.')));
    }
    entries.forEach(({key, pattern}) => {
      const row = make('div', 'saved-item');
      const open = make('button', 'saved-open');
      const preview = make('canvas');
      preview.setAttribute('aria-hidden','true');
      const info = make('span', 'saved-info');
      info.append(make('b', '', titleOf(pattern)), make('small', '', pattern.tempo + ' BPM · ' + optionName('voice', pattern.voice) + ' · ' + optionName('scale', pattern.scale)));
      open.append(preview, info);
      open.addEventListener('click', () => {
        dialog.close();
        switchPattern(pattern);
        toast(() => t('已打开「' + pattern.name + '」', 'Opened “' + titleOf(pattern) + '”'));
      });
      const remove = make('button', 'saved-remove', t('移除', 'Remove'));
      remove.setAttribute('aria-label', t('移除' + pattern.name, 'Remove ' + titleOf(pattern)));
      remove.addEventListener('click', () => {
        if (remove.dataset.confirm !== 'yes') {
          remove.dataset.confirm = 'yes';
          remove.textContent = t('确认移除', 'Confirm removal');
          remove.setAttribute('aria-label', t('确认移除' + pattern.name, 'Confirm removal of ' + titleOf(pattern)));
          return;
        }
        try { library.remove(key); showLibrary(); }
        catch { $('dialog-status').textContent = t('浏览器无法修改样本册。', 'Your browser could not update the library.'); }
      });
      row.append(open, remove);
      list.append(row);
      Fabric.draw(preview, pattern, {kind:'thumb', width:75, height:46});
    });
  }

  function download(blob, filename) {
    const url = URL.createObjectURL(blob);
    const anchor = make('a');
    anchor.download = filename;
    anchor.href = url;
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }

  async function exportFile(type) {
    const button = $('download-' + type);
    const snapshot = clone(current);
    const name = titleOf(snapshot).replace(/[\\/:*?"<>|]/g, '_');
    button.disabled = true;
    $('dialog-status').textContent = t('正在生成文件…', 'Preparing your file…');
    try {
      let blob;
      if (type === 'png') {
        await new Promise(resolve => setTimeout(resolve, 20));
        const sheet = make('canvas');
        Fabric.draw(sheet, snapshot, {kind:'print', width:2400, height:1600, dpr:1});
        blob = await new Promise(resolve => sheet.toBlob(resolve, 'image/png'));
      } else if (type === 'wav') {
        blob = await LoomAudio.renderWav(snapshot, 4);
      } else {
        blob = new Blob([LoomLibrary.encode(snapshot)], {type:'application/json'});
      }
      if (!blob) throw new Error('empty file');
      download(blob, name + '.' + type);
      if (!$('pane-export').hidden) $('dialog-status').textContent = type.toUpperCase() + t(' 文件已生成。', ' file is ready.');
    } catch {
      if (!$('pane-export').hidden) $('dialog-status').textContent = t('导出遇到问题，请再试一次。', 'Export failed. Please try again.');
    } finally { button.disabled = false; }
  }

  $('play').addEventListener('click', togglePlay);
  $('undo').addEventListener('click', () => historyMove(true));
  $('redo').addEventListener('click', () => historyMove(false));
  $('mutate').addEventListener('click', () => commit(mutate(current)));
  $('tempo').addEventListener('input', () => renderTempo($('tempo').value));
  for (const key of ['tempo', 'voice', 'scale']) {
    $(key).addEventListener('change', () => {
      const next = clone(current);
      next[key] = key === 'tempo' ? Number($(key).value) : $(key).value;
      commit(next);
    });
  }
  $('studio').addEventListener('click', () => {
    if (dialog.open) dialog.close();
    window.scrollTo({top:0, behavior:'instant'});
  });
  $('help').addEventListener('click', () => openPane('help', t('使用说明', 'How to use')));
  $('expand').addEventListener('click', () => openPane('expand', titleOf(current) + t(' · 织物细节', ' · Fabric detail')));
  $('export').addEventListener('click', () => {
    $('export-name').textContent = titleOf(current) + ' · ' + current.tempo + ' BPM';
    openPane('export', t('导出作品', 'Export'));
  });
  for (const type of ['png','wav','json']) $('download-' + type).addEventListener('click', () => exportFile(type));
  $('library').addEventListener('click', showLibrary);
  $('close').addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
  });
  $('save').addEventListener('click', () => {
    $('save-name').value = titleOf(current);
    openPane('save', t('存入样本册', 'Save to library'));
    $('save-name').focus();
    $('save-name').select();
  });
  $('save-form').addEventListener('submit', event => {
    event.preventDefault();
    const next = clone(current);
    const enteredName = $('save-name').value.trim();
    if (enteredName !== titleOf(current)) next.name = enteredName;
    if (!normalize(next)) {
      $('dialog-status').textContent = t('给样本起个名字，可使用汉字、字母、数字或常用标点。', 'Enter a name using letters, numbers or ordinary punctuation.');
      return;
    }
    try {
      library.save(next);
      commit(next);
      dialog.close();
      toast(() => t('「' + next.name + '」已存入样本册', 'Saved “' + titleOf(next) + '” to your library'));
    } catch (error) {
      $('dialog-status').textContent = /48/.test(error.message)
        ? t('样本册已有 48 份，请先导出或移除旧样本。', 'Your library holds 48 swatches. Export or remove a swatch to make room.')
        : t('浏览器无法保存此样本，可导出织谱文件留存。', 'Your browser could not save this swatch. Export an editable score to keep it.');
    }
  });
  $('import').addEventListener('click', () => $('import-file').click());
  $('import-file').addEventListener('change', async event => {
    const file = event.target.files[0];
    event.target.value = '';
    if (!file) return;
    if (file.size > 65536) { $('dialog-status').textContent = t('请选择小于 64 KB 的梭间织谱文件。', 'Choose a Shuttle Score file no larger than 64 KB.'); return; }
    try {
      const pattern = LoomLibrary.decode(await file.text(), normalize);
      dialog.close();
      switchPattern(pattern);
      toast(() => t('已导入「' + pattern.name + '」', 'Imported “' + titleOf(pattern) + '”'));
    } catch {
      $('dialog-status').textContent = t('无法读取，请使用梭间导出的第 1 版 JSON 织谱文件。', 'This file could not be read. Choose a version 1 JSON file exported by Shuttle Score.');
    }
  });
  window.addEventListener('keydown', event => {
    if (dialog.open || event.defaultPrevented || event.altKey) return;
    const target = event.target;
    if (target.matches('input,select,textarea,[contenteditable=true]')) return;
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'z') {
      event.preventDefault();
      historyMove(!event.shiftKey);
    } else if (event.code === 'Space' && !event.ctrlKey && !event.metaKey && !target.closest('button,a')) {
      event.preventDefault();
      if (!event.repeat) togglePlay();
    }
  });
  window.addEventListener('pagehide', stop);
  document.addEventListener('visibilitychange', () => { if (document.hidden && player.isPlaying()) stop(); });
  function applyLanguage() {
    document.documentElement.lang = t('zh-CN', 'en');
    descriptionMeta.content = t(defaultDescription, 'Weave an eight-by-eight grid into cloth and music with this offline textile instrument.');
    for (const [node, zh] of staticText) node.textContent = t(zh, node.dataset.en);
    for (const [node, zh] of staticLabels) {
      const label = t(zh, node.dataset.labelEn);
      node.setAttribute('aria-label', label);
      if (node.hasAttribute('title')) node.title = label;
    }
    const target = t('Switch to English', '切换到中文');
    for (const button of [$('language'), $('help-language')]) {
      button.lang = t('en', 'zh-CN');
      button.title = target;
      button.setAttribute('aria-label', target);
    }
    $('language').textContent = t('EN', '中文');
    $('help-language').textContent = t('English', '中文');
    cells.forEach((cell, index) => {
      const row = Math.floor(index / 8) + 1;
      const note = index % 8 + 1;
      cell.setAttribute('aria-label', t('第 ' + row + ' 步，第 ' + note + ' 音', 'Step ' + row + ', note ' + note));
    });
    colorInputs.forEach((input, i) => input.setAttribute('aria-label', t(...colorNames[i]) + t('颜色', ' color')));
    shelfItems.forEach(({preset, title, detail, button}) => {
      title.textContent = titleOf(preset);
      detail.textContent = optionName('voice', preset.voice) + ' · ' + preset.tempo;
      button.setAttribute('aria-label', t('载入' + preset.name + '样本', 'Load ' + titleOf(preset) + ' swatch'));
    });
    if (dialog.open && !$('pane-help').hidden) $('dialog-title').textContent = t('使用说明', 'How to use');
    if (toastMessage) $('toast').textContent = toastMessage();
    playbackButton($('play').getAttribute('aria-pressed') === 'true');
    highlightStep(activeStep);
    render();
  }

  function switchLanguage() {
    english = !english;
    try { storage.setItem(languageKey, t('zh-CN', 'en')); } catch { /* Keep the choice for this visit. */ }
    applyLanguage();
  }

  $('language').addEventListener('click', switchLanguage);
  $('help-language').addEventListener('click', switchLanguage);
  initGrid();
  initColors();
  initShelf();
  applyLanguage();
  const observer = new ResizeObserver(queueDraw);
  observer.observe($('stage-box'));
  observer.observe($('shelf'));
  observer.observe($('pane-expand'));
})();
