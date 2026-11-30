(() => {
  'use strict';
  const $ = selector => document.querySelector(selector);
  const $$ = selector => Array.from(document.querySelectorAll(selector));
  const svgNS = 'http://www.w3.org/2000/svg';
  const freeState = StudioState.create();
  const caseState = RepairState.create();
  let state = caseState.mode === 'free' ? freeState : caseState;
  const inRepair = () => state === caseState;
  let clue = null;
  let displayedCase = null;
  let displayedDaily = null;
  const dialog = $('#modal');
  const dialogBody = $('#dialog-body');
  const editor = DraftEditor.mount($('#draft-editor'), {
    onChange: apply,
    onModeChange: () => { if (inRepair()) drawFaultCounts(state.draft, Repair.score(state.draft, caseState.mission.target)); },
  });
  const drawdown = Drawdown.mount($('#drawdown'));
  const caseUI = RepairUI.mount({
    desk: $('#case-desk'), library: $('#cases'),
    onSelect: mission => enterCase(mission.id),
    onFree: () => switchMode('free'),
    onHint: revealClue,
    onLocate: locateCrossing,
    onReset: () => {
      if (caseState.reset()) { clue = null; render(); announce('已复原到受损织谱'); }
    },
  });
  const zooms = [1, 1.6, 2.2];
  let zoomIndex = 0;
  let view = 'fabric';
  let library = 'presets';
  let frame = 0;
  let toastTimer;
  let cards = [];
  let sampleObserver;

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function icon(id) {
    const svg = document.createElementNS(svgNS, 'svg');
    svg.setAttribute('class', 'icon');
    svg.setAttribute('aria-hidden', 'true');
    const use = document.createElementNS(svgNS, 'use');
    use.setAttribute('href', '#i-' + id);
    svg.append(use);
    return svg;
  }

  function button(label, className, action) {
    const node = el('button', className, label);
    node.type = 'button';
    node.addEventListener('click', action);
    return node;
  }

  function announce(message) {
    clearTimeout(toastTimer);
    $('#notice').textContent = message;
    toastTimer = setTimeout(() => { $('#notice').textContent = ''; }, 3500);
  }

  const pad = value => String(value).padStart(2, '0');
  function structure(draft) {
    return JSON.stringify([draft.threading, draft.treadling, draft.tieup, draft.warpOrder,
      draft.weftOrder, draft.warpColors, draft.weftColors]);
  }

  function scheduleFabric() {
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(() => {
      const draft = state.draft;
      if (view !== 'diagram') {
        const displayed = view === 'target' && inRepair() ? caseState.mission.target : draft;
        Fabric.drawScene($('#hero-cloth'), displayed, {zoom: zooms[zoomIndex]});
      }
      if ($('#live-cloth').clientWidth) Fabric.drawTile($('#live-cloth'), draft, {});
    });
  }

  function updateStats(draft) {
    const floats = Weave.floatStats(draft);
    const length = n => Number.isFinite(n) ? n + ' 格' : '∞';
    $('#warp-float').textContent = length(floats.warp);
    $('#weft-float').textContent = length(floats.weft);
  }

  function showView(next) {
    view = next;
    const cloth = view !== 'diagram';
    updateStats(view === 'target' && inRepair() ? caseState.mission.target : state.draft);
    $('#hero-cloth').hidden = !cloth;
    $('.stage-registration').hidden = !cloth;
    $('#drawdown').hidden = cloth;
    $('#zoom-tools').hidden = !cloth;
    $$('[data-view]').forEach(node => node.setAttribute('aria-pressed', node.dataset.view === view));
    $('#hero-cloth').setAttribute('aria-label', view === 'target' ? '目标布样' : state.draft.name + '试织布样');
    if (cloth) scheduleFabric();
    else drawdown.update(state.draft);
  }

  function zoom(step) {
    zoomIndex = Math.min(zooms.length - 1, Math.max(0, zoomIndex + step));
    $('#zoom-value').textContent = Math.round(100 * zooms[zoomIndex]) + '%';
    $('#zoom-out').disabled = zoomIndex === 0;
    $('#zoom-in').disabled = zoomIndex === zooms.length - 1;
    scheduleFabric();
  }

  const directions = [['warp', '经线'], ['weft', '纬线']];
  function updatePalette(draft) {
    const palette = $('#palette');
    const changedSize = directions.some(([kind]) =>
      palette.querySelectorAll('input[data-kind="' + kind + '"]').length !== draft[kind + 'Colors'].length);
    if (changedSize) {
      palette.replaceChildren();
      for (const [kind, label] of directions) {
        const group = el('div', 'palette-group');
        group.append(el('span', '', label));
        draft[kind + 'Colors'].forEach((_, i) => {
          const well = el('label', 'color-well');
          const input = el('input');
          input.type = 'color';
          input.setAttribute('aria-label', label + '颜色 ' + (i + 1));
          input.dataset.kind = kind;
          input.dataset.index = String(i);
          input.addEventListener('change', () => {
            const next = state.draft;
            next[kind + 'Colors'][i] = input.value;
            apply(next);
          });
          well.append(input);
          group.append(well);
        });
        palette.append(group);
      }
    }
    palette.querySelectorAll('input').forEach(input => {
      const color = draft[input.dataset.kind + 'Colors'][Number(input.dataset.index)];
      input.value = color;
      input.parentNode.style.setProperty('--yarn', color);
      input.parentNode.title = input.getAttribute('aria-label') + ' · ' + color.toUpperCase();
    });
  }

  function highlightCards(draft) {
    const pattern = structure(draft);
    cards.forEach(card => {
      const selected = card.pattern === pattern && card.name === draft.name;
      card.select.setAttribute('aria-pressed', selected);
      card.tick.hidden = !selected;
    });
  }

  function render() {
    const draft = state.draft;
    const index = Weave.presets.findIndex(p => p.id === draft.id);
    const origin = Weave.presets[index];
    const edited = origin && structure(origin) !== structure(draft);
    const repair = inRepair();
    const mission = repair ? caseState.mission : null;
    displayedCase = mission?.id || null;
    const daily = caseState.daily;
    displayedDaily = daily.id;
    const progress = repair ? Repair.score(draft, mission.target) : null;
    const missionIndex = mission && Repair.missions.findIndex(m => m.id === mission.id);
    document.body.dataset.workspace = repair ? 'repair' : 'free';
    $('#desk-name').textContent = repair ? '织样修复所' : '四综织机';
    $('#sample-number').textContent = repair ? (missionIndex < 0 ? 'DAILY · ' + daily.id.slice(6) : 'CASE ' + pad(missionIndex + 1)) :
      (index < 0 ? 'CUSTOM' : 'DRAFT ' + pad(index + 1)) + (edited ? ' · 改织' : '');
    $('#draft-title').textContent = repair ? mission.title : draft.name;
    $('#draft-en').textContent = draft.en;
    $('#draft-description').hidden = repair;
    $('#draft-description').textContent = edited && origin ?
      '由「' + origin.name + '」改织。切换到组织图，可以逐格检查经纬的交叠。' : draft.description;
    $('#hero-cloth').setAttribute('aria-label', view === 'target' ? '目标布样' : draft.name + '试织布样');
    $('#save-open').hidden = repair;
    $('.palette-section').hidden = repair;
    $('#library').hidden = repair;
    $('#cases').hidden = !repair;
    $('#fault-ruler').hidden = !repair;
    $('[data-view="target"]').hidden = !repair;
    $('#fabric-label').textContent = repair ? '试织' : '布面';
    $('#loom-title').textContent = repair ? '修复织谱' : '织机设置';
    $('#case-desk').hidden = !repair;
    editor.setAllowed(repair ? mission.allowed : ['threading', 'tieup', 'treadling']);
    editor.markHint(repair ? clue : null);
    caseUI.update({mission, draft, progress, completed:caseState.completed, daily, free:!repair,
      hint:clue ? clue.why : ''});
    if (repair) drawFaultCounts(draft, progress);
    updateStats(view === 'target' && mission ? mission.target : draft);
    $('#undo').disabled = !state.canUndo;
    $('#redo').disabled = !state.canRedo;
    $('#local-status').textContent = state.storageOK ? '草稿保存在此浏览器' : '本次草稿仅保存在内存中';
    editor.update(draft);
    if (!repair) { updatePalette(draft); highlightCards(draft); }
    scheduleFabric();
    if (view === 'diagram') drawdown.update(draft);
  }

  function apply(next) {
    if (inRepair() && caseState.mission.id !== displayedCase) {
      refreshDate();
      announce('已切换到今天的委托');
      return;
    }
    if (state.edit(next)) { clue = null; render(); }
  }

  function travel(direction) {
    if (state[direction]()) {
      clue = null;
      render();
      announce(direction === 'undo' ? '已撤销一步' : '已重做一步');
    }
  }

  function openDialog(title) {
    $('#dialog-title').textContent = title;
    dialogBody.replaceChildren();
    dialog.showModal();
    return dialogBody;
  }

  function openGuide() {
    const body = openDialog('织法手册');
    body.append(el('p', '', '经线纵向张在织机上。每踩一次踏板，一组经线升起，梭子就从中间送过一根横向的纬线。'));
    const list = el('dl', 'guide-list');
    const items = [
      ['穿综', '把每根经线穿进四片综框中的一片。点纸上的每一列是一根经线。'],
      ['系结', '把踏板连到综框。一块踏板可以同时提起多片综框。'],
      ['踩踏', '从左到右排出八次踩踏。每一步决定这一根纬线与哪些经线交叉。'],
      ['读浮线', '一根纱连续露在布面的长度叫浮长。∞ 表示这根纱在相邻循环间持续浮起。'],
      ['键盘操作', 'Tab 移到点纸，方向键选格，空格或回车改格。Ctrl 或 ⌘ 配合 Z 撤销，加 Shift 重做。']
    ];
    if (inRepair()) items.unshift(['接一张委托', '对照目标和试织，修改开放的工序。上下关系完全相同的 64 个交点就是修复成功。点「线索」可以在织谱上标出建议的一步。']);
    for (const [term, explanation] of items) {
      const row = el('div');
      row.append(el('dt', '', term), el('dd', '', explanation));
      list.append(row);
    }
    body.append(list);
  }

  function showOrder() {
    const body = openDialog('经纬排色');
    body.append(el('p', '', '每排是一个八根纱的循环。点一根纱，切换到同组的下一种颜色。'));
    for (const [kind, label] of directions) {
      const row = el('section', 'yarn-row');
      row.append(el('h3', '', label));
      const list = el('div', 'strand-list');
      for (let i = 0; i < 8; i++) {
        const strand = button('', '', () => {
          const draft = state.draft;
          const key = kind + 'Order';
          draft[key][i] = (draft[key][i] + 1) % draft[kind + 'Colors'].length;
          apply(draft);
          colorStrand();
        });
        const swatch = el('i');
        strand.append(swatch, el('span', '', i + 1));
        function colorStrand() {
          const draft = state.draft;
          const choice = draft[kind + 'Order'][i];
          const hex = draft[kind + 'Colors'][choice];
          strand.style.setProperty('--yarn', hex);
          strand.setAttribute('aria-label', label + '第 ' + (i + 1) + ' 根，颜色 ' + (choice + 1) + '，' + hex);
          strand.title = hex.toUpperCase();
        }
        colorStrand();
        list.append(strand);
      }
      row.append(list);
      body.append(row);
    }
    const actions = el('div', 'dialog-actions');
    actions.append(button('完成', 'btn btn-primary', () => dialog.close()));
    body.append(actions);
  }

  function saveDialog() {
    const body = openDialog('收藏织样');
    const form = el('form');
    const label = el('label', '', '织样名称');
    const name = el('input');
    name.id = 'save-name';
    name.required = true;
    name.maxLength = 48;
    name.value = state.draft.name;
    label.htmlFor = name.id;
    const status = el('p', 'modal-note', '收藏会保留此刻的组织和配色。');
    status.setAttribute('role', 'status');
    const actions = el('div', 'dialog-actions');
    const submit = el('button', 'btn btn-primary', '加入收藏');
    submit.type = 'submit';
    actions.append(submit);
    form.append(label, name, status, actions);
    body.append(form);
    name.focus();
    name.select();
    form.addEventListener('submit', e => {
      e.preventDefault();
      const key = state.save(name.value);
      if (!key) {
        status.textContent = name.value.trim() ? '收藏已达 60 份，请先移除一份。' : '请输入织样名称。';
        return;
      }
      dialog.close();
      renderLibrary();
      render();
      announce(state.storageOK ? '已加入「我的收藏」' : '已收藏到本次会话，请导出以长期保存');
    });
  }

  function removeDialog(record, trigger) {
    const body = openDialog('移除收藏');
    body.append(el('p', '', '从此浏览器的收藏中移除「' + record.name + '」？'));
    const actions = el('div', 'dialog-actions');
    actions.append(button('取消', 'btn secondary', () => dialog.close()), button('移除', 'btn btn-primary', () => {
      state.remove(record.key);
      dialog.close();
      renderLibrary();
      if (!trigger.isConnected) $('[data-library="saved"]').focus();
      announce('已移除收藏');
    }));
    body.append(actions);
  }

  function download(blob, name) {
    const url = URL.createObjectURL(blob);
    const link = el('a');
    link.href = url;
    link.download = name;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }

  function exportDialog() {
    const body = openDialog('导出织样');
    const draft = state.draft;
    const safeName = draft.name.replace(/[\\/:*?"<>|]/g, '-').slice(0, 80) || '织样';
    const entries = [
      ['img', '布面纹理 PNG', '2048 × 2048 像素 · 可无缝平铺', 'png'],
      ['file', '织造图稿 WIF', '四综升梭 · 含穿综、系结、踩踏及配色', 'wif'],
    ];
    for (const [glyph, title, info, ext] of entries) {
      const action = button('', 'menu-action', async () => {
        action.disabled = true;
        try {
          const blob = ext === 'wif' ? new Blob([Weave.toWif(draft)], {type:'text/plain;charset=us-ascii'}) : await Fabric.exportPng(draft);
          download(blob, safeName + '.' + ext);
          if (dialog.open && $('#dialog-title').textContent === '导出织样') dialog.close();
          announce('已生成 ' + ext.toUpperCase() + ' 文件');
        } catch {
          action.disabled = false;
          status.textContent = '文件生成失败，请重试。';
        }
      });
      const text = el('span');
      text.append(el('strong', '', title), el('small', '', info));
      action.append(icon(glyph), text);
      body.append(action);
    }
    const status = el('div', 'modal-note');
    status.setAttribute('role', 'status');
    body.append(status);
  }

  function renderLibrary() {
    const saved = freeState.saved;
    $('#saved-count').textContent = pad(saved.length);
    $$('[data-library]').forEach(node => node.setAttribute('aria-pressed', node.dataset.library === library));
    const list = $('#cards');
    sampleObserver?.disconnect();
    list.replaceChildren();
    cards = [];
    const entries = library === 'presets' ? Weave.presets.map(draft => ({name:draft.name, draft})) : saved;
    sampleObserver = new ResizeObserver(entries => {
      for (const entry of entries) {
        const canvas = entry.target;
        Fabric.drawTile(canvas, canvas.draft, {});
      }
    });
    entries.forEach((entry, i) => {
      const card = el('article', 'sample-card');
      const select = button('', 'card-select', () => {
        const next = Weave.cloneDraft(entry.draft);
        next.name = entry.name;
        apply(next);
        if (window.scrollY > 120) {
          history.replaceState(null, '', '#workbench');
          $('#workbench').scrollIntoView({block:'start', behavior:'instant'});
          $('#draft-title').focus({preventScroll:true});
        }
        announce('已打开「' + entry.name + '」');
      });
      select.setAttribute('aria-label', '打开' + entry.name);
      const art = el('div', 'card-art');
      const swatch = el('canvas');
      swatch.setAttribute('aria-hidden','true');
      swatch.draft = entry.draft;
      sampleObserver.observe(swatch);
      const tick = el('span', 'selected-tick');
      tick.append(icon('check'));
      art.append(swatch, tick);
      const label = el('div', 'card-label');
      label.append(el('small', '', pad(i + 1)), el('strong', '', entry.name));
      select.append(art, label);
      card.append(select);
      if (library === 'saved') {
        const remove = button('移除', 'remove-save', () => removeDialog(entry, remove));
        remove.setAttribute('aria-label', '移除收藏' + entry.name);
        card.append(remove);
      }
      list.append(card);
      cards.push({select, tick, name:entry.name, pattern:structure(entry.draft)});
    });
    if (!entries.length) list.append(el('p','cards-empty','还没有收藏。用工作台上的「收藏织样」留下一份自己的样本。'));
    highlightCards(state.draft);
  }

  function locateCrossing({end, pick}) {
    if (!inRepair()) return;
    const draft = state.draft;
    const mode = editor.getMode();
    const column = mode === 'threading' ? end : mode === 'treadling' ? pick : draft.treadling[pick];
    const row = mode === 'treadling' ? draft.treadling[pick] : draft.threading[end];
    editor.focusCell(column, row);
  }

  function drawFaultCounts(draft, progress) {
    const mode = editor.getMode();
    const isTieup = mode === 'tieup';
    const counts = Array(isTieup ? 4 : 8).fill(0);
    progress.wrong.forEach((row, pick) => row.forEach((wrong, end) => {
      if (!wrong) return;
      counts[mode === 'threading' ? end : isTieup ? draft.treadling[pick] : pick]++;
    }));
    const label = mode === 'threading' ? '经线' : isTieup ? '踏板' : '纬线';
    $('#fault-ruler h3').textContent = mode === 'threading' ? '逐经核对' : isTieup ? '逐踏板核对' : '逐纬核对';
    $('#fault-ruler p').textContent = '各' + label + '的错位交点数';
    const strip = $('#fault-columns');
    strip.style.setProperty('--fault-cols', counts.length);
    strip.replaceChildren(...counts.map((count, i) => {
      const cell = el('span', '', count);
      if (count) cell.dataset.error = '';
      cell.title = label + ' ' + (i + 1) + ' · 错位 ' + count + ' 格';
      cell.setAttribute('aria-label', cell.title);
      return cell;
    }));
  }

  function revealClue() {
    if (!inRepair()) return;
    clue = Repair.hint(caseState.draft, caseState.mission);
    render();
    if (clue) {
      const point = $('#draft-editor .is-clue');
      if (point && window.matchMedia('(max-width:740px)').matches) {
        point.focus({preventScroll:true});
        point.scrollIntoView({block:'center', behavior:'instant'});
      }
    }
  }

  function updateNav() {
    $$('[data-mode]').forEach(button => button.setAttribute('aria-pressed', button.dataset.mode === caseState.mode));
  }

  function switchMode(mode) {
    caseState.setMode(mode);
    state = mode === 'repair' ? caseState : freeState;
    clue = null;
    updateNav();
    if (!inRepair()) renderLibrary();
    zoom(0 - zoomIndex);
    showView('fabric');
    render();
    window.scrollTo(0,0);
  }

  function enterCase(id) {
    caseState.select(id.startsWith('daily-') ? 'daily' : id);
    switchMode('repair');
    $('#draft-title').focus({preventScroll:true});
  }

  $('#draft-title').tabIndex = -1;
  $('#guide-open').addEventListener('click', openGuide);
  $('#order-open').addEventListener('click', showOrder);
  $('#save-open').addEventListener('click', saveDialog);
  $('#export-open').addEventListener('click', exportDialog);
  $('#undo').addEventListener('click', () => travel('undo'));
  $('#redo').addEventListener('click', () => travel('redo'));
  $('#zoom-in').addEventListener('click', () => zoom(1));
  $('#zoom-out').addEventListener('click', () => zoom(-1));
  $$('[data-view]').forEach(node => node.addEventListener('click', () => showView(node.dataset.view)));
  $$('[data-library]').forEach(node => node.addEventListener('click', () => {
    library = node.dataset.library;
    renderLibrary();
  }));
  document.addEventListener('keydown', e => {
    if (document.querySelector('dialog[open]') || e.altKey || !(e.ctrlKey || e.metaKey) || e.key.toLowerCase() !== 'z' ||
      e.target.closest('input,textarea,[contenteditable="true"]')) return;
    e.preventDefault();
    travel(e.shiftKey ? 'redo' : 'undo');
  });
  $$('[data-mode]').forEach(node => node.addEventListener('click', () => switchMode(node.dataset.mode)));
  window.addEventListener('storage', event => {
    if (!event.key || event.key.startsWith('selvedge-studio.v1.swatch.')) renderLibrary();
  });
  function refreshDate() {
    if (inRepair() && (caseState.mission.id !== displayedCase || caseState.daily.id !== displayedDaily)) {
      clue = null;
      render();
    }
  }
  function nextDay() {
    const now = new Date();
    const midnight = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1);
    setTimeout(() => { refreshDate(); nextDay(); }, midnight - now + 100);
  }
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refreshDate(); });
  window.addEventListener('focus', refreshDate);
  nextDay();
  new ResizeObserver(scheduleFabric).observe($('.stage'));
  updateNav();
  if (!inRepair()) renderLibrary();
  render();
})();
