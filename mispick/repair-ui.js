(function (root) {
  'use strict';

  const key = 'mispick.repair.v1';
  const number = (n) => String(n + 1).padStart(2, '0');
  const fields = {
    threading: ['经线编号', '改穿综框', '经线', '综框', '修正穿综'],
    treadling: ['纬线编号', '改踩踏板', '纬线', '踏板', '修正踏序'],
    warp: ['经线编号', '换用色纱', '经线', '色纱', '更换经纱'],
    weft: ['纬线编号', '换用色纱', '纬线', '色纱', '更换纬纱'],
    tieup: ['踏板编号', '综框系绳', '踏板', '综框', '调整系绳'],
  };

  let active;
  let redraw = () => {};

  function load() {
    try {
      const data = JSON.parse(root.localStorage.getItem(key));
      return data && typeof data === 'object' ? data : {};
    } catch {
      return {};
    }
  }

  function start() {
    if (active) return;
    const engine = root.LoomRepair;
    const catalog = engine.cases;
    const saved = load();
    const records = new Map();
    const ids = [
      'case-select',
      'case-number',
      'case-title',
      'case-en',
      'case-brief',
      'case-hint',
      'damage-count',
      'fault-grid',
      'field-index',
      'field-value',
      'index-label',
      'value-label',
      'mend',
      'rewind',
      'next-case',
      'case-feedback',
      'before-cloth',
      'after-cloth',
      'split',
      'compare-stage',
      'case-progress',
      'restart-case',
      'case-sequence',
      'sequence-label',
    ];
    const el = Object.fromEntries(ids.map((id) => [id, document.getElementById(id)]));
    const indexSelect = el['field-index'];
    const valueSelect = el['field-value'];

    // Each case edits just one field. Keep snapshots of that field so a long
    // session can still be restored after its oldest undo steps have expired.
    function copy(value) {
      return value.map((item) => (Array.isArray(item) ? [...item] : item));
    }

    function validField(kind, value) {
      if (!Array.isArray(value)) return false;
      if (kind === 'tieup') {
        return (
          value.length === 4 &&
          value.every(
            (row) => Array.isArray(row) && row.length === 4 && row.every((bit) => typeof bit === 'boolean'),
          )
        );
      }
      const max = kind === 'warp' || kind === 'weft' ? 2 : 3;
      return value.length === 16 && value.every((n) => Number.isInteger(n) && n >= 0 && n <= max);
    }

    for (const info of catalog) {
      const work = engine.setup(info.id);
      const prior = saved.cases?.[info.id];
      let history = [];
      if (validField(info.kind, prior?.field)) {
        work.draft[info.kind] = copy(prior.field);
        if (Array.isArray(prior.history))
          history = prior.history.slice(-40).filter((v) => validField(info.kind, v));
      }
      records.set(info.id, {
        info,
        ...work,
        history,
        match: engine.compare(work.target, work.draft, work.palette),
      });
    }

    function persist() {
      const cases = {};
      for (const [id, work] of records) {
        cases[id] = { field: work.draft[work.info.kind], history: work.history };
      }
      try {
        root.localStorage.setItem(
          key,
          JSON.stringify({ id: active.info.id, split: Number(el.split.value), cases }),
        );
      } catch {
        // Storage can be disabled for local files. Editing still works in memory.
      }
    }

    function option(value, label) {
      return new Option(label, String(value));
    }

    function syncProgress() {
      const solved = [...records.values()].filter((work) => work.match.count === 0).length;
      el['case-progress'].textContent = '已修复 ' + solved + ' / ' + catalog.length;
      const options = catalog.map((info, i) =>
        option(
          info.id,
          number(i) + '　' + info.title + (records.get(info.id).match.count === 0 ? '　✓' : ''),
        ),
      );
      el['case-select'].replaceChildren(...options);
      el['case-select'].value = active.info.id;
    }

    function labelForColor(i) {
      return String.fromCharCode(65 + i) + ' · ' + active.palette[i].toUpperCase();
    }

    const sequenceLabels = {
      threading: '穿综顺序 · 每根经线的综框',
      treadling: '踏板顺序 · 每根纬线的踏板',
      warp: '经纱配色 · 从左向右',
      weft: '纬纱配色 · 从上向下',
      tieup: '脚踏系综 · 每块踏板提起的综框',
    };

    function selectIndex(index) {
      if (!active.match.count) return;
      const kind = active.info.kind;
      indexSelect.value = String(index);
      valueSelect.value = String(kind === 'tieup' ? 0 : active.draft[kind][index]);
      controls();
    }

    function sequence(kind, selected, solved) {
      const row = el['case-sequence'];
      const data = active.draft[kind];
      const tie = kind === 'tieup';
      const yarn = kind === 'warp' || kind === 'weft';
      el['sequence-label'].textContent = sequenceLabels[kind];
      row.dataset.kind = kind;
      if (row.children.length !== data.length) {
        row.replaceChildren(
          ...data.map((_, index) => {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.dataset.index = index;
            const no = document.createElement('small');
            no.textContent = number(index);
            btn.append(no, document.createElement('b'));
            btn.addEventListener('click', () => selectIndex(index));
            return btn;
          }),
        );
      }
      data.forEach((entry, index) => {
        const btn = row.children[index];
        let value, description;
        if (tie) {
          value = entry.flatMap((up, shaft) => (up ? [shaft + 1] : [])).join('·') || '—';
          description = value === '—' ? '未连接综框' : '连接综框 ' + value;
        } else if (yarn) {
          value = String.fromCharCode(65 + entry);
          description = '色纱 ' + labelForColor(entry);
        } else {
          value = String(entry + 1);
          description = fields[kind][3] + ' ' + value;
        }
        btn.style.setProperty('--yarn', yarn ? active.palette[entry] : 'transparent');
        btn.classList.toggle('is-yarn', yarn);
        btn.classList.toggle('is-tie', tie);
        btn.lastElementChild.textContent = value;
        btn.disabled = solved;
        btn.setAttribute('aria-pressed', String(index === selected));
        btn.setAttribute('aria-label', fields[kind][2] + ' ' + number(index) + '，' + description);
      });
      const mask = el['fault-grid'];
      const canSelect = !tie && !solved;
      mask.style.cursor = canSelect ? 'crosshair' : 'default';
      mask.title = canSelect ? '点击差异图以选择' + fields[kind][2] : '';
    }

    function controls(reset = false) {
      const kind = active.info.kind;
      const [indexLabel, valueLabel, unit, target, action] = fields[kind];
      el['index-label'].textContent = indexLabel;
      el['value-label'].textContent = valueLabel;
      const tie = kind === 'tieup';
      const yarn = kind === 'warp' || kind === 'weft';
      if (reset) {
        indexSelect.replaceChildren(
          ...Array.from({ length: tie ? 4 : 16 }, (_, i) => option(i, unit + ' ' + number(i))),
        );
      }
      const i = Number(indexSelect.value);
      const current = active.draft[kind][i];
      const last = Number(valueSelect.value);
      const options = Array.from({ length: yarn ? active.palette.length : 4 }, (_, j) => {
        const title = yarn ? labelForColor(j) : target + ' ' + (j + 1);
        const state = tie ? (current[j] ? ' · 已系' : ' · 未系') : current === j ? ' · 现用' : '';
        return option(j, title + state);
      });
      valueSelect.replaceChildren(...options);
      valueSelect.value = String(reset ? (tie ? 0 : current) : last);
      const j = Number(valueSelect.value);
      const solved = active.match.count === 0;
      el.mend.textContent = tie ? (current[j] ? '解开系绳' : '系上绳结') : action;
      el.mend.disabled = solved || (!tie && current === j);
      indexSelect.disabled = solved;
      valueSelect.disabled = solved;
      el.rewind.disabled = !active.history.length;
      el['restart-case'].disabled = !active.history.length && !solved;
      const other = catalog.some((c) => records.get(c.id).match.count > 0);
      el['next-case'].hidden = !solved || !other;
      sequence(kind, i, solved);
    }

    function dimensions(canvas, width, height) {
      if (canvas.width !== width) canvas.width = width;
      if (canvas.height !== height) canvas.height = height;
    }

    function drawMask() {
      const canvas = el['fault-grid'];
      const size = Math.round(canvas.getBoundingClientRect().width);
      if (!size) return;
      const cell = Math.max(2, Math.round((size * Math.min(root.devicePixelRatio || 1, 2)) / 16));
      dimensions(canvas, cell * 16, cell * 16);
      const ctx = canvas.getContext('2d');
      ctx.fillStyle = '#e2dfd5';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      active.match.mask.forEach((damaged, i) => {
        const x = i % 16,
          y = Math.floor(i / 16);
        ctx.fillStyle = damaged ? '#a44530' : '#f7f4eb';
        ctx.fillRect(x * cell + 1, y * cell + 1, cell - 1, cell - 1);
      });
      canvas.setAttribute(
        'aria-label',
        '经向自左至右、纬向自上而下的差异图，共 ' + active.match.count + ' 处',
      );
    }

    let queued = false;
    let beforeKey = '';
    redraw = function () {
      if (queued) return;
      queued = true;
      root.requestAnimationFrame(() => {
        queued = false;
        drawMask();
        const rect = el['before-cloth'].getBoundingClientRect();
        if (rect.width < 2 || rect.height < 2) return;
        const scale = Math.min(root.devicePixelRatio || 1, 1.5, 1080 / rect.width);
        const w = Math.max(1, Math.round(rect.width * scale));
        const h = Math.max(1, Math.round(rect.height * scale));
        const threads = rect.width < 500 ? 32 : 48;
        const refKey = [active.info.id, w, h, threads].join('/');
        const before = el['before-cloth'],
          after = el['after-cloth'];
        if (refKey !== beforeKey) {
          dimensions(before, w, h);
          root.LoomTextile.draw(before, active.target, active.palette, { threads });
          beforeKey = refKey;
        }
        dimensions(after, w, h);
        root.LoomTextile.draw(after, active.draft, active.palette, { threads });
      });
    };

    function update(message, resetMenus = false) {
      active.match = engine.compare(active.target, active.draft, active.palette);
      const count = active.match.count;
      el['damage-count'].textContent = String(count);
      el['compare-stage'].classList.toggle('is-mended', count === 0);
      el['case-feedback'].textContent = count === 0 ? '修复完成。' + active.info.lesson : message;
      controls(resetMenus);
      syncProgress();
      redraw();
      persist();
    }

    function open(id) {
      active = records.get(id) || records.get(catalog[0].id);
      const info = active.info;
      el['case-number'].textContent =
        '修复档案 ' + number(catalog.indexOf(info)) + ' / ' + String(catalog.length).padStart(2, '0');
      el['case-title'].textContent = info.title;
      el['case-en'].textContent = info.en;
      el['case-brief'].textContent = info.brief;
      el['case-hint'].open = false;
      el['case-hint'].querySelector('p').textContent = info.hint;
      update(active.history.length ? '已恢复上次的修补记录。' : '', true);
    }

    function setSplit(save) {
      const value = Number(el.split.value);
      el['compare-stage'].style.setProperty('--split', value + '%');
      el['compare-stage'].querySelector('.tag-before').hidden = value < 16;
      el['compare-stage'].querySelector('.tag-after').hidden = value > 84;
      el.split.setAttribute('aria-valuetext', '原样占 ' + value + '%');
      if (save) persist();
    }

    el.split.value = String(Number.isFinite(saved.split) ? Math.max(0, Math.min(100, saved.split)) : 50);
    setSplit(false);
    el.split.addEventListener('input', () => setSplit(false));
    el.split.addEventListener('change', () => setSplit(true));
    const stage = el['compare-stage'];
    stage.style.touchAction = 'pan-y';
    let pointer = null;
    function moveDivider(event) {
      const bounds = el['before-cloth'].getBoundingClientRect();
      if (!bounds.width) return;
      const ratio = Math.min(1, Math.max(0, (event.clientX - bounds.left) / bounds.width));
      el.split.value = String(Math.round(ratio * 100));
      setSplit(false);
    }
    stage.addEventListener('pointerdown', (event) => {
      if (!event.isPrimary || event.button !== 0 || event.target === el.split) return;
      pointer = event.pointerId;
      stage.setPointerCapture(pointer);
      moveDivider(event);
    });
    stage.addEventListener('pointermove', (event) => {
      if (event.pointerId === pointer) moveDivider(event);
    });
    stage.addEventListener('lostpointercapture', () => {
      if (pointer === null) return;
      pointer = null;
      persist();
    });
    el['case-select'].addEventListener('change', (e) => open(e.target.value));
    el['fault-grid'].addEventListener('click', (event) => {
      if (!active.match.count || active.info.kind === 'tieup') return;
      const bounds = el['fault-grid'].getBoundingClientRect();
      if (!bounds.width || !bounds.height) return;
      const verticalThread = ['warp', 'threading'].includes(active.info.kind);
      const t = verticalThread
        ? (event.clientX - bounds.left) / bounds.width
        : (event.clientY - bounds.top) / bounds.height;
      selectIndex(Math.max(0, Math.min(15, Math.floor(t * 16))));
    });
    indexSelect.addEventListener('change', () => selectIndex(Number(indexSelect.value)));
    valueSelect.addEventListener('change', () => controls());
    el.mend.addEventListener('click', () => {
      const { kind } = active.info;
      const i = Number(indexSelect.value),
        j = Number(valueSelect.value);
      if (active.match.count === 0 || (kind !== 'tieup' && active.draft[kind][i] === j)) return;
      const oldCount = active.match.count;
      active.history.push(copy(active.draft[kind]));
      if (active.history.length > 40) active.history.shift();
      engine.apply(active.draft, kind, i, j);
      const now = engine.compare(active.target, active.draft, active.palette).count;
      const delta = Math.abs(now - oldCount);
      const message =
        now === oldCount
          ? '本次调整后，差异数量相同。'
          : '差异' + (now < oldCount ? '减少' : '增加') + '了 ' + delta + ' 处。';
      update(message);
    });
    el.rewind.addEventListener('click', () => {
      if (!active.history.length) return;
      active.draft[active.info.kind] = active.history.pop();
      update('已撤销上一次调整。');
    });
    el['restart-case'].addEventListener('click', () => {
      active.draft = engine.setup(active.info.id).draft;
      active.history = [];
      update('已恢复受损布样。', true);
    });
    el['next-case'].addEventListener('click', () => {
      const index = catalog.indexOf(active.info);
      for (let offset = 1; offset < catalog.length; offset++) {
        const item = catalog[(index + offset) % catalog.length];
        if (records.get(item.id).match.count > 0) {
          open(item.id);
          break;
        }
      }
    });
    if (root.ResizeObserver) {
      const observer = new ResizeObserver(redraw);
      observer.observe(el['compare-stage']);
      observer.observe(el['fault-grid']);
    } else {
      root.addEventListener('resize', redraw);
    }
    open(saved.id);
  }

  root.LoomRepairUI = {
    start,
    refresh() {
      redraw();
    },
    current() {
      return active && { draft: active.draft, palette: active.palette, zh: active.info.title };
    },
  };
})(globalThis);
