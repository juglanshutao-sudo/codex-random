(function () {
  'use strict';

  function element(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function button(cls, label, action) {
    const node = element('button', cls, label);
    node.type = 'button';
    node.addEventListener('click', action);
    return node;
  }

  function thumbnail(label, cls) {
    const figure = element('figure', cls);
    const canvas = element('canvas');
    canvas.setAttribute('aria-hidden', 'true');
    figure.append(canvas, element('figcaption', '', label));
    return {figure, canvas};
  }

  function mount({desk, library, onSelect, onFree, onHint, onReset, onLocate}) {
    let state;
    let deskMission;
    let dialogMode;
    const cards = new Map();
    desk.classList.add('case-desk');
    const bar = element('div', 'case-bar');
    const target = thumbnail('目标布样', 'case-target');
    const copy = element('div', 'case-copy');
    const brief = element('p', 'case-brief');
    const instruction = element('p', 'case-instruction');
    copy.append(brief, instruction);
    const gauge = element('div', 'case-gauge');
    const status = element('div', 'case-status');
    status.setAttribute('role', 'status');
    status.setAttribute('aria-atomic', 'true');
    const meter = element('div', 'case-meter');
    meter.setAttribute('aria-hidden', 'true');
    const meterFill = element('i');
    meter.append(meterFill);
    gauge.append(status, meter);
    const actions = element('div', 'case-actions');
    const diff = button('case-btn case-diff', '查看差异', () => openDialog('compare'));
    const hintBtn = button('case-btn', '线索', () => onHint());
    const nextBtn = button('case-btn case-advance', '下一案', () => {
      const next = nextCase();
      if (next) onSelect(next);
      else onFree();
    });
    actions.append(diff, hintBtn, nextBtn);
    bar.append(target.figure, copy, gauge, actions);
    const clue = element('p', 'case-clue');
    clue.setAttribute('role', 'status');
    clue.hidden = true;
    desk.replaceChildren(bar, clue);

    const libraryHead = element('div', 'case-library-head');
    const title = element('h2', '', '修复案卷');
    const dailyBtn = button('case-daily case-btn', '每日委托', () => onSelect(state.daily));
    const tally = element('span', 'case-tally');
    const libraryActions = element('div', 'case-library-actions');
    libraryActions.append(tally, dailyBtn);
    libraryHead.append(title, libraryActions);
    const shelf = element('div', 'case-shelf');
    library.classList.add('case-library');
    library.replaceChildren(libraryHead, shelf);

    const dialog = element('dialog', 'case-dialog');
    const dialogHead = element('div', 'case-dialog-head');
    const dialogTitle = element('h2');
    dialogTitle.id = 'case-comparison-title';
    dialog.setAttribute('aria-labelledby', dialogTitle.id);
    const close = button('case-btn', '关闭', () => dialog.close());
    dialogHead.append(dialogTitle, close);
    const body = element('div', 'case-dialog-body');
    dialog.append(dialogHead, body);
    document.body.append(dialog);
    dialog.addEventListener('click', event => {
      if (event.target !== dialog) return;
      const rect = dialog.getBoundingClientRect();
      if (event.clientX < rect.left || event.clientX > rect.right ||
          event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
    });
    dialog.addEventListener('close', () => { dialogMode = null; });

    function nextCase() {
      const list = window.Repair.missions;
      return list.find(m => m.id !== state.mission.id && !state.completed.includes(m.id));
    }

    function draw(canvas, draft) {
      if (canvas.clientWidth && canvas.clientHeight) window.Fabric.drawTile(canvas, draft);
    }

    function buildComparison() {
      dialogTitle.textContent = '布样差异';
      const pair = element('div', 'case-pair');
      const views = [
        {label: '当前', draft: state.draft},
        {label: '目标', draft: state.mission.target}
      ].map(({label, draft}) => {
        const view = thumbnail(label + '布样', 'case-compare-swatch');
        const frame = element('div', 'case-repeat-frame');
        const marker = element('i', 'case-repeat-marker');
        marker.setAttribute('aria-hidden', 'true');
        frame.append(view.canvas, marker);
        view.figure.prepend(frame);
        pair.append(view.figure);
        return {...view, frame, label, draft, marker};
      });

      const map = element('table', 'case-map');
      map.setAttribute('aria-label', '交点差异。列为经线，行为纬线，可用方向键选择。');
      const topRow = map.createTHead().insertRow();
      topRow.append(element('td'));
      for (let x = 1; x <= 8; x++) {
        const head = element('th', '', String(x));
        head.scope = 'col';
        topRow.append(head);
      }
      const tableBody = map.createTBody();
      const cells = [];
      let firstError;
      let selected;
      for (let y = 0; y < 8; y++) {
        const row = tableBody.insertRow();
        const head = element('th', '', String(y + 1));
        head.scope = 'row';
        row.append(head);
        cells[y] = [];
        for (let x = 0; x < 8; x++) {
          const wrong = state.progress.wrong[y][x];
          const cell = element('td', wrong ? 'case-off' : 'case-match');
          const pickCell = element('button', 'case-map-cell', wrong ? '×' : '·');
          pickCell.type = 'button';
          pickCell.dataset.end = x;
          pickCell.dataset.pick = y;
          pickCell.tabIndex = -1;
          pickCell.setAttribute('aria-pressed', 'false');
          pickCell.setAttribute('aria-label', '经 ' + (x + 1) + '，纬 ' + (y + 1) + (wrong ? '，待修复' : '，已吻合'));
          cell.append(pickCell);
          row.append(cell);
          cells[y].push(pickCell);
          if (wrong && !firstError) firstError = {end:x, pick:y};
        }
      }
      const notes = element('div', 'case-map-notes');
      const readout = element('p', 'case-crossing-readout');
      readout.setAttribute('role', 'status');
      notes.append(element('h3', '', '交点差异'),
        element('p', '', '列为经线，行为纬线。'),
        element('p', 'case-map-key', '× 待修复　· 已吻合'), readout);
      const comparison = element('div', 'case-map-pair');
      comparison.append(map, notes);

      function select(end, pick) {
        if (selected) {
          const old = cells[selected.pick][selected.end];
          old.tabIndex = -1;
          old.setAttribute('aria-pressed', 'false');
        }
        selected = {end, pick};
        const current = cells[pick][end];
        current.tabIndex = 0;
        current.setAttribute('aria-pressed', 'true');
        const readings = [];
        for (const view of views) {
          view.marker.style.left = (end * 12.5) + '%';
          view.marker.style.top = (pick * 12.5) + '%';
          const onTop = window.Weave.warpOnTop(view.draft, end, pick) ? '经线在上' : '纬线在上';
          view.figure.querySelector('figcaption').textContent = view.label + '布样 · ' + onTop;
          readings.push(view.label + onTop);
        }
        const position = '经 ' + (end + 1) + ' × 纬 ' + (pick + 1);
        const differences = state.progress.wrong[pick][end] ? '待修复' : '已吻合';
        readout.textContent = position + ' · ' + differences;
        readout.setAttribute('aria-label', position + '，' + differences + '。' + readings.join('，'));
      }

      function selectTarget(event) {
        const button = event.target.closest('.case-map-cell');
        if (button) select(Number(button.dataset.end), Number(button.dataset.pick));
      }
      map.addEventListener('click', selectTarget);
      map.addEventListener('focusin', selectTarget);
      map.addEventListener('keydown', event => {
        if (!event.target.matches('.case-map-cell')) return;
        let {end, pick} = selected;
        switch (event.key) {
          case 'ArrowLeft': end--; break;
          case 'ArrowRight': end++; break;
          case 'ArrowUp': pick--; break;
          case 'ArrowDown': pick++; break;
          case 'Home': end = 0; if (event.ctrlKey) pick = 0; break;
          case 'End': end = 7; if (event.ctrlKey) pick = 7; break;
          default: return;
        }
        event.preventDefault();
        cells[Math.max(0, Math.min(7, pick))][Math.max(0, Math.min(7, end))].focus();
      });
      const controls = element('div', 'case-dialog-actions');
      controls.append(button('case-btn', '重做本案', () => openDialog('reset')),
        button('case-btn case-advance', firstError ? '定位到织谱' : '回到织机', () => {
          dialog.close();
          if (firstError) onLocate(selected);
        }));
      body.replaceChildren(pair, comparison, controls);
      for (const view of views) window.Fabric.drawRepeat(view.canvas, view.draft);
      const initial = firstError || {end:0, pick:0};
      select(initial.end, initial.pick);
    }

    function openDialog(mode) {
      dialogMode = mode;
      if (!dialog.open) dialog.showModal();
      if (mode === 'compare') {
        buildComparison();
      } else {
        dialogTitle.textContent = '重做本案？';
        const explanation = element('p', '', '恢复这份案卷最初的受损布样，已结案的记录会保留。');
        const controls = element('div', 'case-dialog-actions');
        controls.append(button('case-btn', '取消', () => openDialog('compare')),
          button('case-btn case-advance', '恢复受损布样', () => { dialog.close(); onReset(); }));
        body.replaceChildren(explanation, controls);
      }
    }

    function updateLibrary() {
      const done = state.completed;
      for (const [index, mission] of window.Repair.missions.entries()) {
        let parts = cards.get(mission.id);
        if (!parts) {
          const card = button('case-file', '', () => onSelect(mission));
          const sample = element('canvas', 'case-file-canvas');
          sample.setAttribute('aria-hidden', 'true');
          const text = element('div', 'case-file-body');
          const label = element('div', 'case-file-meta');
          const num = element('span', 'case-num', '案 ' + String(index + 1).padStart(2, '0'));
          const tag = element('span', 'case-file-status');
          label.append(num, tag);
          text.append(label, element('h3', '', mission.title));
          card.append(sample, text);
          shelf.append(card);
          parts = {card, tag, sample, draft: mission.target};
          cards.set(mission.id, parts);
          draw(sample, mission.target);
        }
        const isActive = !state.free && state.mission && mission.id === state.mission.id;
        parts.card.setAttribute('aria-pressed', String(Boolean(isActive)));
        parts.tag.textContent = done.includes(mission.id) ? '已修复' : isActive ? '修复中' : '待修复';
        parts.card.classList.toggle('case-file-done', done.includes(mission.id));
      }
      dailyBtn.hidden = !state.daily;
      if (state.daily) {
        const active = !state.free && state.mission && state.mission.id === state.daily.id;
        dailyBtn.setAttribute('aria-pressed', String(Boolean(active)));
        dailyBtn.textContent = done.includes(state.daily.id) ? '每日委托 · 已修复' : active ? '每日委托 · 修复中' : '每日委托';
      }
      const count = window.Repair.missions.filter(mission => done.includes(mission.id)).length;
      tally.textContent = '已修复 ' + count + ' / ' + window.Repair.missions.length;
    }

    function update(next) {
      state = next;
      desk.hidden = Boolean(next.free || !next.mission);
      updateLibrary();
      if (desk.hidden) {
        if (dialog.open) dialog.close();
        deskMission = null;
        return;
      }
      const {mission, progress, hint} = next;
      const solved = progress.matches === progress.total;
      const remaining = progress.total - progress.matches;
      brief.textContent = mission.brief;
      const modeNames = {threading:'穿综', tieup:'系结', treadling:'踩踏', palette:'配色', colors:'配色', warpOrder:'经线排色', weftOrder:'纬线排色'};
      const modes = Array.isArray(mission.allowed) ? mission.allowed : [mission.allowed];
      const section = modes.map(m => modeNames[m]).filter(Boolean).join('、');
      instruction.textContent = solved ? '这块布样已经还原，可以结案。' :
        '先查看差异，再点' + (section ? '「' + section + '」中的格子' : '织机上的格子') + '，让 64 个交点吻合。';
      const score = solved ? '已修复 · 64 / 64' : '吻合 ' + progress.matches + ' / ' + progress.total;
      if (status.textContent !== score) status.textContent = score;
      meterFill.style.width = (progress.matches / progress.total * 100) + '%';
      gauge.title = '待修复 ' + remaining + ' 个交点';
      desk.classList.toggle('case-solved', solved);
      nextBtn.hidden = !solved;
      nextBtn.textContent = nextCase() ? '下一案' : '自由织造';
      hintBtn.hidden = solved;
      const hintText = solved ? '' : hint || '';
      if (clue.textContent !== hintText) clue.textContent = hintText;
      clue.hidden = !hintText;
      if (deskMission !== mission.id) {
        draw(target.canvas, mission.target);
        deskMission = mission.id;
      }
      if (dialog.open && dialogMode === 'compare') openDialog('compare');
    }

    // A hidden archive can be revealed by the host after the initial render.
    const observer = new ResizeObserver(entries => {
      for (const {target: canvas, contentRect} of entries) {
        if (!(contentRect.width && contentRect.height) || !state) continue;
        if (canvas === target.canvas) {
          if (state.mission) draw(canvas, state.mission.target);
        } else {
          const parts = [...cards.values()].find(c => c.sample === canvas);
          if (parts) draw(canvas, parts.draft);
        }
      }
    });
    observer.observe(target.canvas);
    return {
      update(next) {
        const previousCount = cards.size;
        update(next);
        if (cards.size !== previousCount) {
          for (const {sample} of cards.values()) observer.observe(sample);
        }
      }
    };
  }

  window.RepairUI = {mount};
})();
