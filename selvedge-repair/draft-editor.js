(function () {
  'use strict';

  const modes = {
    threading: {
      name: '穿综', column: '经线', row: '综框', columns: 8,
      hint: '每列是一根经线。点格选择它穿过的综框。'
    },
    tieup: {
      name: '系结', column: '踏板', row: '综框', columns: 4,
      hint: '每列是一块踏板。点格系上或解开对应的综框。'
    },
    treadling: {
      name: '踩踏', column: '纬序', row: '踏板', columns: 8,
      hint: '从左到右逐纬织入。点格选择这一纬踩下的踏板。'
    }
  };
  const names = Object.keys(modes);
  let instances = 0;

  function make(tag, className, text) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text !== undefined) el.textContent = text;
    return el;
  }

  function mount(node, { onChange, onModeChange } = {}) {
    const id = 'loom-editor-' + (++instances);
    const tabs = make('div', 'loom-editor-tabs');
    tabs.setAttribute('role', 'tablist');
    tabs.setAttribute('aria-label', '组织草图视图');
    const panel = make('div', 'loom-editor-panel');
    panel.id = id + '-panel';
    panel.setAttribute('role', 'tabpanel');
    const axis = make('div', 'loom-editor-axis');
    const table = make('table', 'loom-editor-table');
    table.setAttribute('role', 'grid');
    const hint = make('p', 'loom-editor-hint');
    hint.id = id + '-hint';
    table.setAttribute('aria-describedby', hint.id);
    panel.append(axis, table, hint);
    node.classList.add('loom-editor');
    node.replaceChildren(tabs, panel);

    let draft = null;
    let mode = 'threading';
    let allowed = names;
    let clue = null;
    let cells = [];
    const positions = Object.fromEntries(names.map(key => [key, { row: 0, col: 0 }]));

    const tabButtons = names.map((key, index) => {
      const button = make('button', 'loom-editor-tab', modes[key].name);
      button.type = 'button';
      button.id = id + '-' + key;
      button.setAttribute('role', 'tab');
      button.setAttribute('aria-controls', panel.id);
      button.addEventListener('click', () => setMode(key));
      button.addEventListener('keydown', event => {
        const current = allowed.indexOf(key);
        const next = {
          ArrowLeft: (current + allowed.length - 1) % allowed.length,
          ArrowRight: (current + 1) % allowed.length,
          Home: 0, End: allowed.length - 1
        }[event.key];
        if (next === undefined) return;
        event.preventDefault();
        setMode(allowed[next]);
        tabButtons[names.indexOf(allowed[next])].focus();
      });
      tabs.append(button);
      return button;
    });

    // Point paper numbers the bottom shaft as 1. The visual row starts at the top.
    function active(row, col) {
      if (!draft) return false;
      const shaftOrTreadle = 3 - row;
      if (mode === 'tieup') return draft.tieup[col][shaftOrTreadle];
      return draft[mode][col] === shaftOrTreadle;
    }

    function refresh() {
      cells.forEach((line, row) => line.forEach((button, col) => {
        button.disabled = !draft;
        button.classList.toggle('is-clue', !!clue && clue.mode === mode && clue.column === col && clue.row === 3 - row);
        button.setAttribute('aria-pressed', String(active(row, col)));
      }));
    }

    function edit(row, col) {
      if (!draft) return;
      if (mode !== 'tieup' && active(row, col)) return;
      const next = window.Weave.cloneDraft(draft);
      const index = 3 - row;
      if (mode === 'tieup') next.tieup[col][index] = !next.tieup[col][index];
      else next[mode][col] = index;
      draft = next;
      refresh();
      if (onChange) onChange(next);
    }

    function selectCell(row, col) {
      const old = positions[mode];
      cells[old.row][old.col].tabIndex = -1;
      cells[row][col].tabIndex = 0;
      positions[mode] = { row, col };
    }

    function navigate(event, row, col) {
      const last = modes[mode].columns - 1;
      const next = {
        ArrowLeft: [row, Math.max(0, col - 1)],
        ArrowRight: [row, Math.min(last, col + 1)],
        ArrowUp: [Math.max(0, row - 1), col],
        ArrowDown: [Math.min(3, row + 1), col],
        Home: [event.ctrlKey ? 0 : row, 0],
        End: [event.ctrlKey ? 3 : row, last]
      }[event.key];
      if (!next) return;
      event.preventDefault();
      cells[next[0]][next[1]].focus();
    }

    function renderGrid() {
      const spec = modes[mode];
      const position = positions[mode];
      axis.textContent = spec.row + ' ↑　／　' + spec.column + ' →';
      hint.textContent = spec.hint;
      table.setAttribute('aria-label', spec.name + '图');
      table.style.setProperty('--loom-columns', String(spec.columns));
      const head = make('thead');
      const headings = make('tr');
      const corner = make('td', 'loom-editor-corner');
      headings.append(corner);
      for (let col = 0; col < spec.columns; col++) {
        const label = make('th', 'loom-editor-column', col + 1);
        label.scope = 'col';
        headings.append(label);
      }
      head.append(headings);
      const body = make('tbody');
      cells = [];
      for (let row = 0; row < 4; row++) {
        const tr = make('tr');
        const label = make('th', 'loom-editor-row', 4 - row);
        label.scope = 'row';
        tr.append(label);
        const line = [];
        for (let col = 0; col < spec.columns; col++) {
          const td = make('td', 'loom-editor-cell');
          const button = make('button', 'loom-editor-point');
          button.type = 'button';
          button.tabIndex = row === position.row && col === position.col ? 0 : -1;
          button.setAttribute('aria-label', spec.column + ' ' + (col + 1) + '，' + spec.row + ' ' + (4 - row));
          button.addEventListener('click', () => { selectCell(row, col); edit(row, col); });
          button.addEventListener('focus', () => selectCell(row, col));
          button.addEventListener('keydown', event => navigate(event, row, col));
          line.push(button);
          td.append(button);
          tr.append(td);
        }
        cells.push(line);
        body.append(tr);
      }
      table.replaceChildren(head, body);
      refresh();
    }

    function showMode() {
      const current = names.indexOf(mode);
      panel.setAttribute('aria-labelledby', tabButtons[current].id);
      tabButtons.forEach((button, index) => {
        button.disabled = !allowed.includes(names[index]);
        button.title = button.disabled ? '此工序已核对，保留原样' : '';
        button.setAttribute('aria-selected', String(index === current));
        button.tabIndex = index === current ? 0 : -1;
      });
      renderGrid();
    }

    function setMode(nextMode) {
      if (mode === nextMode || !allowed.includes(nextMode)) return;
      mode = nextMode;
      showMode();
      if (onModeChange) onModeChange(mode);
    }

    showMode();
    return {
      update(value) { draft = value; refresh(); },
      setAllowed(keys) {
        if (allowed.join() === keys.join()) return;
        allowed = [...keys];
        if (!allowed.includes(mode)) mode = allowed[0];
        showMode();
      },
      markHint(next) {
        clue = next;
        if (clue) setMode(clue.mode);
        refresh();
      },
      focusCell(column, row) {
        const point = cells[3 - row]?.[column];
        if (!point) return;
        point.focus({preventScroll:true});
        point.scrollIntoView({block:'nearest', inline:'nearest'});
      },
      setMode,
      getMode() { return mode; }
    };
  }

  window.DraftEditor = { mount };
})();
