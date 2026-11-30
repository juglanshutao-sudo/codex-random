(() => {
  'use strict';

  const modes = {
    threading: {
      name: '穿综', heading: '经线穿综', column: '经线', row: '综框', unit: '根',
      instruction: '每一列是一根经线。点选格子，指定它穿过的综框。'
    },
    tieup: {
      name: '绑综', heading: '踏板绑综', column: '踏板', row: '综框', unit: '块',
      instruction: '每一列是一块踏板。点亮的综框会随这块踏板一起升起。'
    },
    treadling: {
      name: '踏序', heading: '投梭踏序', column: '纬线', row: '踏板', unit: '梭',
      instruction: '从左往右依次投梭。每一列选一块踏板，决定这一梭的起落。'
    }
  };

  function open(dialog, original, onApply) {
    if (dialog.open) return;
    const engine = window.LoomEngine;
    const draft = engine.clone(original);
    const trigger = document.activeElement;
    const events = new AbortController();
    const listen = (type, handler) => dialog.addEventListener(type, handler, { signal: events.signal });
    let mode = 'threading';
    let cursor = { column: 0, row: 0 };
    let backdropPressed = false;

    dialog.setAttribute('aria-labelledby', 'de-title');
    dialog.innerHTML = `
      <header class="de-head">
        <div><div class="de-kicker" lang="en">WEAVING DRAFT</div><h2 id="de-title">编辑织造图</h2></div>
        <button type="button" class="de-close" data-action="cancel" aria-label="关闭编辑器">
          <svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="m3 3 12 12M15 3 3 15"/></svg>
        </button>
      </header>
      <div class="de-body">
        <section class="de-tools">
          <div class="de-tabs" role="tablist" aria-label="织造步骤">
            ${Object.entries(modes).map(([key, value]) =>
              `<button type="button" id="de-tab-${key}" role="tab" data-mode="${key}" aria-controls="de-panel">${value.name}</button>`).join('')}
          </div>
          <section id="de-panel" role="tabpanel">
            <div class="de-controls">
              <h3 class="de-heading"></h3>
              <div class="de-length">
                <button data-action="shorten" type="button" aria-label="缩短循环">−</button>
                <span class="de-count" aria-live="polite"></span>
                <button data-action="lengthen" type="button" aria-label="延长循环">+</button>
              </div>
            </div>
            <p class="de-tip"></p>
            <div class="de-scroll"><table class="de-table"></table></div>
            <p class="de-keyhint">方向键移动，空格选定。</p>
          </section>
        </section>
        <figure class="de-preview">
          <figcaption><span>组织预览</span><small>正面</small></figcaption>
          <canvas width="384" height="320" role="img"></canvas>
          <div class="de-repeat"></div>
        </figure>
      </div>
      <footer class="de-foot">
        <button type="button" data-action="cancel" class="de-cancel">取消</button>
        <button type="button" data-action="apply" class="de-apply">应用织造图</button>
      </footer>`;

    const get = selector => dialog.querySelector(selector);
    const table = get('.de-table');
    const scroll = get('.de-scroll');
    const canvas = get('.de-preview canvas');
    const tabFor = key => get('#de-tab-' + key);
    const activeAt = (column, row) => mode === 'tieup'
      ? draft.tieup[column][row]
      : draft[mode][column] === row;

    function preview() {
      const width = draft.threading.length;
      const height = draft.treadling.length;
      const columns = Math.max(width, 16);
      const rows = Math.max(height, 12);
      const cell = 16;
      canvas.width = columns * cell;
      canvas.height = rows * cell;
      const ctx = canvas.getContext('2d');
      for (let y = 0; y < rows; y++) {
        for (let x = 0; x < columns; x++) {
          const warpUp = engine.isWarpUp(draft, x, y);
          ctx.fillStyle = engine.yarnAt(draft, x, y);
          ctx.fillRect(x * cell, y * cell, cell, cell);
          // Short shadows distinguish warp and weft even when their colours match.
          ctx.fillStyle = 'rgba(36,25,18,.24)';
          ctx.fillRect(x * cell, y * cell, warpUp ? 2 : cell, warpUp ? cell : 2);
        }
      }
      const dimensions = width + ' 经 × ' + height + ' 纬';
      canvas.setAttribute('aria-label', '当前织造图的正面组织预览，循环为' + dimensions);
      get('.de-repeat').textContent = '组织循环　' + dimensions;
    }

    function updateButtons() {
      table.querySelectorAll('[data-column]').forEach(button => {
        const column = Number(button.dataset.column);
        const row = Number(button.dataset.row);
        button.setAttribute('aria-pressed', String(activeAt(column, row)));
        button.tabIndex = column === cursor.column && row === cursor.row ? 0 : -1;
      });
    }

    function showPanel() {
      const config = modes[mode];
      const length = draft[mode].length;
      for (const key of Object.keys(modes)) {
        tabFor(key).setAttribute('aria-selected', String(mode === key));
        tabFor(key).tabIndex = mode === key ? 0 : -1;
      }
      get('#de-panel').setAttribute('aria-labelledby', tabFor(mode).id);
      get('.de-heading').textContent = config.heading;
      get('.de-tip').textContent = config.instruction;
      get('.de-count').textContent = length + ' ' + config.unit;
      get('.de-length').hidden = mode === 'tieup';
      get('[data-action="shorten"]').disabled = length <= 4;
      get('[data-action="lengthen"]').disabled = length >= 32;
      let markup = '<caption class="de-sr">' + config.heading + '</caption><thead><tr><th>' + config.column + '</th>';
      for (let col = 0; col < length; col++) markup += '<th scope="col">' + (col + 1) + '</th>';
      markup += '</tr></thead><tbody>';
      for (let row = 3; row >= 0; row--) {
        markup += '<tr><th scope="row">' + config.row + ' ' + (row + 1) + '</th>';
        for (let col = 0; col < length; col++) {
          const label = config.column + ' ' + (col + 1) + '，' + config.row + ' ' + (row + 1);
          markup += `<td><button type="button" data-column="${col}" data-row="${row}" aria-label="${label}"></button></td>`;
        }
        markup += '</tr>';
      }
      table.innerHTML = markup + '</tbody>';
      updateButtons();
    }

    function changeMode(key) {
      mode = key;
      cursor = { column: 0, row: mode === 'tieup' ? 0 : draft[mode][0] };
      scroll.scrollLeft = 0;
      showPanel();
    }

    function resize(delta) {
      const sequence = draft[mode];
      if (mode === 'tieup' || sequence.length + delta < 4 || sequence.length + delta > 32) return;
      if (delta > 0) sequence.push((sequence[sequence.length - 1] + 1) % 4);
      else sequence.pop();
      cursor.column = Math.min(cursor.column, sequence.length - 1);
      showPanel();
      preview();
      if (delta > 0) scroll.scrollLeft = scroll.scrollWidth;
      if (sequence.length === 32) get('[data-action="shorten"]').focus();
      if (sequence.length === 4) get('[data-action="lengthen"]').focus();
    }

    listen('click', event => {
      if (event.target === dialog && backdropPressed && outside(event)) {
        dialog.close();
        return;
      }
      const button = event.target.closest('button');
      if (!button || !dialog.contains(button)) return;
      if (button.dataset.mode) {
        changeMode(button.dataset.mode);
        return;
      }
      if (button.hasAttribute('data-column')) {
        const column = Number(button.dataset.column);
        const row = Number(button.dataset.row);
        cursor = { column, row };
        if (mode === 'tieup') draft.tieup[column][row] = !draft.tieup[column][row];
        else draft[mode][column] = row;
        updateButtons();
        preview();
        return;
      }
      switch (button.dataset.action) {
        case 'shorten': resize(-1); break;
        case 'lengthen': resize(1); break;
        case 'cancel': dialog.close(); break;
        case 'apply':
          dialog.close();
          onApply(engine.clone(draft));
          break;
      }
    });

    listen('keydown', event => {
      const el = event.target;
      if (el.dataset.mode) {
        const keys = Object.keys(modes);
        const index = keys.indexOf(mode);
        const target = { ArrowLeft: (index + 2) % 3, ArrowRight: (index + 1) % 3, Home: 0, End: 2 }[event.key];
        if (target === undefined) return;
        event.preventDefault();
        changeMode(keys[target]);
        tabFor(mode).focus();
        return;
      }
      if (!el.hasAttribute('data-column')) return;
      const last = draft[mode].length - 1;
      let column = Number(el.dataset.column);
      let row = Number(el.dataset.row);
      switch (event.key) {
        case 'ArrowLeft': column = Math.max(0, column - 1); break;
        case 'ArrowRight': column = Math.min(last, column + 1); break;
        case 'ArrowUp': row = Math.min(3, row + 1); break;
        case 'ArrowDown': row = Math.max(0, row - 1); break;
        case 'Home': column = 0; break;
        case 'End': column = last; break;
        default: return;
      }
      event.preventDefault();
      el.tabIndex = -1;
      cursor = { column, row };
      const next = table.querySelector(`[data-column="${column}"][data-row="${row}"]`);
      next.tabIndex = 0;
      next.focus({ preventScroll: true });
      const x = next.getBoundingClientRect();
      const bounds = scroll.getBoundingClientRect();
      const headerWidth = table.tHead.rows[0].cells[0].offsetWidth;
      if (x.right > bounds.right) scroll.scrollLeft += x.right - bounds.right;
      else if (x.left < bounds.left + headerWidth) scroll.scrollLeft -= bounds.left + headerWidth - x.left;
    });

    function outside(event) {
      const bounds = dialog.getBoundingClientRect();
      return event.clientX < bounds.left || event.clientX > bounds.right ||
        event.clientY < bounds.top || event.clientY > bounds.bottom;
    }
    listen('pointerdown', event => { backdropPressed = event.target === dialog && outside(event); });
    listen('close', () => {
      events.abort();
      if (!dialog.open && trigger && trigger.isConnected) trigger.focus({ preventScroll: true });
    });
    changeMode('threading');
    preview();
    dialog.showModal();
    tabFor(mode).focus({ preventScroll: true });
  }

  window.LoomEditor = { open };
})();
