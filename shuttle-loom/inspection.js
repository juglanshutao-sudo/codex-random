/* An inspection is one proposed change to the original loom setup. */
(() => {
  'use strict';

  const storageKey = 'shuttle-loom.inspection.v1';
  const axes = {
    threading: {name:'穿综', position:'经线位置', unit:'根', target:'穿入综框', value:'号综框'},
    treadling: {name:'踏序', position:'纬线位置', unit:'梭', target:'踩下踏板', value:'号踏板'},
    tieup: {name:'绑综', position:'踏板位置', unit:'号踏板', target:'综框动作'},
    warpOrder: {name:'经纱色序', position:'经线位置', unit:'根', target:'换入经纱', value:'号色'},
    weftOrder: {name:'纬纱色序', position:'纬线位置', unit:'梭', target:'换入纬纱', value:'号色'},
  };
  const pad = n => String(n).padStart(2, '0');
  let memory = {current:null, files:{}};
  let view = null;
  let storageAvailable = true;
  const solvedKey = id => storageKey + '.solved.' + id;

  function load() {
    if (!storageAvailable) return memory;
    try {
      const saved = JSON.parse(localStorage.getItem(storageKey));
      if (saved && typeof saved.files === 'object' && saved.files !== null && !Array.isArray(saved.files)) memory = saved;
      // A successful repair is a separate write-once record; a stale tab cannot undo it.
      for (const {id} of window.LoomCases.cases) {
        const solved = JSON.parse(localStorage.getItem(solvedKey(id)));
        if (solved?.solved && solved.last) memory.files[id] = solved;
      }
    } catch { /* A private or file-origin browser can still play this session. */ }
    return memory;
  }
  function persist(id, record, newAttempt = false) {
    const state = load();
    const saved = state.files[id];
    if (saved?.solved) record = saved;
    else if (newAttempt) record.attempts = Math.max(record.attempts, (Number(saved?.attempts) || 0) + 1);
    state.current = id;
    state.files[id] = record;
    if (storageAvailable) {
      try {
        if (record.solved && !localStorage.getItem(solvedKey(id))) localStorage.setItem(solvedKey(id), JSON.stringify(record));
        localStorage.setItem(storageKey, JSON.stringify(state));
      } catch { storageAvailable = false; }
    }
    return record;
  }
  function fillSelect(select, entries, chosen) {
    select.replaceChildren(...entries.map(([id, name]) => new Option(name, String(id))));
    select.value = String(chosen);
  }
  function choiceValid(candidate, draft) {
    if (!candidate || !Object.hasOwn(axes, candidate.kind)) return false;
    const {kind, pos, shaft, value} = candidate;
    return Number.isInteger(pos) && pos >= 0 && pos < draft[kind].length &&
      Number.isInteger(value) && value >= 0 && value < (kind === 'tieup' ? 2 : 4) &&
      (kind !== 'tieup' || (Number.isInteger(shaft) && shaft >= 0 && shaft < 4));
  }
  function withChange(draft, candidate) {
    const copy = window.LoomEngine.clone(draft);
    if (candidate.kind === 'tieup') copy.tieup[candidate.pos][candidate.shaft] = Boolean(candidate.value);
    else copy[candidate.kind][candidate.pos] = candidate.value;
    return copy;
  }
  function specimen(letter, key, title, english) {
    return `<figure class="in-spec in-spec-${key}">
      <div class="in-fabric-holder"><div class="in-fabric"><canvas id="in-${key}" role="img" aria-label="${title}布面"></canvas></div></div>
      <figcaption><b class="in-letter" aria-hidden="true">${letter}</b><span><strong id="in-${key}-title">${title}</strong><small lang="en">${english}</small></span></figcaption>
    </figure>`;
  }

  function setup(root) {
    const {cases, createCase, compare} = window.LoomCases;
    const get = id => root.querySelector('#in-' + id);
    const events = new AbortController();
    const on = {signal:events.signal};
    const initial = load().current;
    let entry, order, reference, faulty, candidateDraft, comparison, baseline, record;
    let diffVisible = false, hintVisible = false, zoom = 1;
    let pointX = 0, pointY = 0, frame = 0, imageRevision = 0;
    const cache = new WeakMap();

    root.innerHTML = `
      <header class="in-pagehead">
        <div><h1 tabindex="-1">验布室 <i lang="en">Inspection Room</i></h1><p>比对签样和待验样，找出织造图纸里的一处差错。</p></div>
        <div class="in-register"><label for="in-case">案卷索引</label><div><select id="in-case"></select><span class="in-progress-label">已破案 <b id="in-progress"></b></span></div></div>
      </header>
      <div class="in-layout">
        <section class="in-evidence" aria-label="样布比对">
          <div class="in-board-top"><div class="in-board-label"><span class="in-cross" aria-hidden="true"></span><strong id="in-board-mode">比对样布</strong></div>
            <div class="in-zoom" id="in-zoom" role="group" aria-label="两块样布的查看倍率"><button type="button" data-in-zoom="1" aria-pressed="true" aria-label="一倍查看">1×</button><button type="button" data-in-zoom="2" aria-pressed="false" aria-label="两倍查看">2×</button></div>
          </div>
          <div class="in-pair" id="in-pair">
            ${specimen('A','reference','签样','REFERENCE')}${specimen('B','sample','待验样','TEST SWATCH')}
          </div>
          <div class="in-map" id="in-map" hidden>
            <div class="in-map-plot"><div class="in-axis-x">经线 →</div><div class="in-axis-y">纬线 ↓</div><canvas id="in-matrix" role="img" tabindex="0" aria-label="偏差图，可用方向键查看交点"></canvas></div>
            <div class="in-map-note"><span><i></i>偏差交点</span><output id="in-point"></output></div>
            <button id="in-locate" type="button">定位到修复单 <span aria-hidden="true">→</span></button>
          </div>
          <div class="in-board-foot"><span id="in-diff-count"></span><button type="button" id="in-diff" aria-controls="in-map" aria-pressed="false"><span class="in-grid-icon" aria-hidden="true"></span><span id="in-diff-text">查看偏差</span></button></div>
        </section>
        <aside class="in-file" aria-label="案件与修复单">
          <div class="in-filehead"><span class="in-file-index"><i aria-hidden="true"></i> 案卷 <b id="in-index"></b></span>
            <h2 id="in-name"></h2><p id="in-brief"></p>
            <button id="in-hint" type="button" aria-expanded="false" aria-controls="in-hint-copy">查看线索 <span aria-hidden="true">＋</span></button><p id="in-hint-copy" hidden></p>
          </div>
          <form id="in-form">
            <div class="in-form-head"><h3>修复单</h3><span id="in-attempts"></span></div>
            <div class="in-fields">
              <label><span>修复项目</span><select id="in-kind"></select></label><label><span id="in-pos-label"></span><select id="in-pos"></select></label>
              <label id="in-shaft-wrap" hidden><span>综框</span><select id="in-shaft"></select></label>
              <label class="in-value-wrap"><span id="in-value-label"></span><select id="in-value"></select></label>
            </div>
            <div id="in-original" class="in-original"></div>
            <button class="in-submit" id="in-submit" type="submit">验证修复 <span aria-hidden="true">→</span></button>
          </form>
          <div id="in-result" role="status" data-state="idle"></div>
          <div class="in-result-actions"><button id="in-undo" type="button" hidden>撤回试修</button><button id="in-next" type="button" hidden>下一案 <span aria-hidden="true">→</span></button></div>
        </aside>
      </div>`;
    fillSelect(get('kind'), Object.entries(axes).map(([key, axis]) => [key, axis.name]), 'threading');
    fillSelect(get('shaft'), Array.from({length:4}, (_, i) => [i, (i + 1) + ' 号综框']), 0);

    function currentChoice() {
      return {kind:get('kind').value, pos:Number(get('pos').value), shaft:Number(get('shaft').value), value:Number(get('value').value)};
    }
    function currentSetting(kind, pos, shaft) {
      return kind === 'tieup' ? Number(faulty.tieup[pos][shaft]) : faulty[kind][pos];
    }
    function formatValue(kind, value) {
      return kind === 'tieup' ? (value ? '提起' : '落下') : (value + 1) + ' ' + axes[kind].value;
    }
    function fields(choice) {
      const {kind, pos = 0, shaft = 0} = choice;
      const axis = axes[kind];
      get('kind').value = kind;
      get('shaft-wrap').hidden = kind !== 'tieup';
      get('shaft').value = String(shaft);
      get('pos-label').textContent = axis.position;
      get('value-label').textContent = axis.target;
      fillSelect(get('pos'), faulty[kind].map((_, i) => [i, '第 ' + (i + 1) + ' ' + axis.unit]), pos);
      const current = currentSetting(kind, pos, shaft);
      const entries = Array.from({length:kind === 'tieup' ? 2 : 4}, (_, i) => [i, formatValue(kind, i)]);
      fillSelect(get('value'), entries, choice.value ?? current);
      const values = faulty[kind];
      get('original').replaceChildren();
      const label = document.createElement('span');
      label.className = 'in-strip-label';
      label.textContent = kind === 'tieup' ? '原绑综' : '原' + axis.name;
      get('original').append(label);
      const strip = document.createElement('div');
      strip.className = 'in-strip';
      const isColor = kind === 'warpOrder' || kind === 'weftOrder';
      const palette = kind === 'warpOrder' ? faulty.warpColors : faulty.weftColors;
      const sequence = kind === 'tieup' ? values[pos] : values;
      sequence.forEach((value, i) => {
        const cell = document.createElement('button');
        cell.type = 'button';
        cell.dataset.inIndex = i;
        cell.setAttribute('aria-pressed', String(i === (kind === 'tieup' ? shaft : pos)));
        cell.setAttribute('aria-label', kind === 'tieup' ? (i + 1) + ' 号综框，' + formatValue(kind, Number(value)) :
          '第 ' + (i + 1) + ' ' + axis.unit + '，原为 ' + formatValue(kind, value));
        cell.textContent = kind === 'tieup' ? (value ? '↑' : '↓') : String(value + 1);
        if (isColor) cell.style.setProperty('--in-yarn', palette[value]);
        cell.disabled = record.solved;
        strip.append(cell);
      });
      get('original').append(strip);
      if (diffVisible) updateLocationLabel();
    }
    function location() {
      const kind = get('kind').value;
      if (kind === 'tieup') {
        return {kind, pos:faulty.treadling[pointY % faulty.treadling.length], shaft:faulty.threading[pointX % faulty.threading.length]};
      }
      const warp = kind === 'threading' || kind === 'warpOrder';
      return {kind, pos:(warp ? pointX : pointY) % faulty[kind].length, shaft:0};
    }
    function updateLocationLabel() {
      const {kind,pos,shaft} = location();
      const axis = axes[kind];
      const destination = kind === 'tieup' ? '踏板 ' + (pos + 1) + ' · 综框 ' + (shaft + 1) :
        axis.name + ' · 第 ' + (pos + 1) + ' ' + axis.unit;
      get('locate').textContent = '定位到修复单 → ' + destination;
      get('locate').disabled = record.solved;
    }
    function redraw() {
      if (!root.isConnected || root.hidden) return;
      if (diffVisible) { drawMap(); return; }
      for (const [key, draft] of [['reference', reference], ['sample', candidateDraft]]) {
        const canvas = get(key);
        const width = canvas.clientWidth, height = canvas.clientHeight;
        if (!width || !height) continue;
        const scale = Math.min(2, window.devicePixelRatio || 1, 750 / width);
        const stamp = [width, height, scale, zoom, imageRevision].join('-');
        if (cache.get(canvas) === stamp) continue;
        canvas.width = Math.round(width * scale);
        canvas.height = Math.round(height * scale);
        window.LoomCloth.render(canvas, draft, {zoom, referenceWidth:width});
        cache.set(canvas, stamp);
      }
    }
    function queueDraw() {
      if (frame) return;
      frame = requestAnimationFrame(() => { frame = 0; redraw(); });
    }
    function drawMap() {
      const canvas = get('matrix');
      const cells = comparison.cells;
      const ny = cells.length, nx = cells[0].length;
      canvas.style.aspectRatio = nx + '/' + ny;
      const w = canvas.clientWidth, h = canvas.clientHeight;
      if (!w || !h) return;
      const ratio = Math.min(2, window.devicePixelRatio || 1);
      canvas.width = Math.round(w * ratio); canvas.height = Math.round(h * ratio);
      const ctx = canvas.getContext('2d');
      ctx.setTransform(canvas.width / w, 0, 0, canvas.height / h, 0, 0);
      const dx = w / nx, dy = h / ny;
      ctx.fillStyle = '#c7c4b6'; ctx.fillRect(0,0,w,h);
      for (let y=0; y<ny; y++) for (let x=0; x<nx; x++) {
        ctx.fillStyle = cells[y][x] ? '#a43c2e' : '#f2efe4';
        ctx.fillRect(x*dx,y*dy,Math.max(1,dx-.7),Math.max(1,dy-.7));
      }
      ctx.strokeStyle = '#202b27'; ctx.lineWidth = 2;
      ctx.strokeRect(pointX*dx+1,pointY*dy+1,Math.max(1,dx-2),Math.max(1,dy-2));
      const point = '经 ' + (pointX + 1) + ' / 纬 ' + (pointY + 1) + ' · ' + (cells[pointY][pointX] ? '偏差' : '吻合');
      get('point').textContent = point;
      updateLocationLabel();
      canvas.setAttribute('aria-label', '完整循环，' + nx + ' 根经线、' + ny + ' 梭纬线。方向键查看交点。' + point);
    }
    function updateResult() {
      const hasTry = Boolean(record.last);
      get('attempts').textContent = '已试修 ' + record.attempts + ' 次';
      get('sample-title').textContent = record.solved ? '复验样' : hasTry ? '试修样' : '待验样';
      get('sample').setAttribute('aria-label', get('sample-title').textContent + '布面');
      get('diff-count').textContent = '偏差 ' + comparison.wrong + ' / ' + comparison.total + ' 个交点';
      get('result').dataset.state = record.solved ? 'solved' : hasTry ? 'wrong' : 'idle';
      get('result').replaceChildren();
      if (record.solved || hasTry) {
        const title = document.createElement('strong');
        const body = document.createElement('p');
        title.textContent = record.solved ? '复验通过，已归档。' : '复验未通过';
        body.textContent = record.solved ? entry.explanation :
          '本次循环的 ' + comparison.total + ' 个交点中仍有 ' + comparison.wrong + ' 个偏差。下次将从原待验样试修。';
        get('result').append(title,body);
      }
      get('undo').hidden = record.solved || !hasTry;
      for (const control of get('form').elements) control.disabled = record.solved;
      const saved = load().files;
      const solved = cases.filter(c => c.id === entry.id ? record.solved : saved[c.id]?.solved).length;
      get('progress').textContent = solved + ' / ' + cases.length;
      get('next').hidden = !record.solved || solved === cases.length;
      if (record.solved && solved === cases.length) {
        const all = document.createElement('p');
        all.textContent = '全部 ' + cases.length + ' 份案卷已复验归档。';
        get('result').append(all);
      }
      fillSelect(get('case'), cases.map((c,i) => [c.id, pad(i+1) + '　' + c.name + ((c.id === entry.id ? record.solved : saved[c.id]?.solved) ? '　✓' : '')]), entry.id);
      imageRevision++;
      queueDraw();
    }
    function toggleMap(show) {
      diffVisible = show;
      get('map').hidden = !show;
      get('pair').hidden = show;
      get('zoom').hidden = show;
      get('board-mode').textContent = show ? '交点偏差图' : '比对样布';
      get('diff').setAttribute('aria-pressed', String(show));
      get('diff-text').textContent = show ? '返回样布' : '查看偏差';
      queueDraw();
    }
    function toggleHint(show) {
      hintVisible = show;
      get('hint-copy').hidden = !show;
      get('hint').setAttribute('aria-expanded', String(show));
      get('hint').firstChild.textContent = show ? '收起线索 ' : '查看线索 ';
      get('hint').lastChild.textContent = show ? '−' : '＋';
    }
    function select(id) {
      order = cases.findIndex(c => c.id === id);
      if (order < 0) order = 0;
      entry = cases[order];
      ({reference, faulty} = createCase(entry.id));
      baseline = compare(reference, faulty);
      const saved = load().files[entry.id] || {};
      const last = choiceValid(saved.last, faulty) ? saved.last : null;
      candidateDraft = last ? withChange(faulty, last) : faulty;
      comparison = last ? compare(reference, candidateDraft) : baseline;
      record = {attempts:Number.isSafeInteger(saved.attempts) && saved.attempts >= 0 ? saved.attempts : 0, last, solved:Boolean(last && comparison.matches)};
      persist(entry.id, record);
      get('index').textContent = pad(order + 1) + ' / ' + pad(cases.length);
      get('name').textContent = entry.name;
      get('brief').textContent = entry.brief;
      get('hint-copy').textContent = entry.hint;
      pointX = 0; pointY = 0;
      toggleMap(false); toggleHint(false);
      fields(last || {kind:'threading', pos:0, shaft:0});
      updateResult();
    }
    get('case').addEventListener('change', e => select(e.target.value), on);
    get('kind').addEventListener('change', e => fields({kind:e.target.value}), on);
    function changePosition() {
      const {kind,pos,shaft} = currentChoice();
      fields({kind,pos,shaft});
    }
    get('pos').addEventListener('change', changePosition, on);
    get('shaft').addEventListener('change', changePosition, on);
    get('original').addEventListener('click', e => {
      const cell = e.target.closest('[data-in-index]');
      if (!cell) return;
      const {kind,pos,shaft} = currentChoice(), i = Number(cell.dataset.inIndex);
      fields({kind, pos:kind === 'tieup' ? pos : i, shaft:kind === 'tieup' ? i : shaft});
      get('original').querySelector('[data-in-index="'+i+'"]').focus();
    }, on);
    get('form').addEventListener('submit', e => {
      e.preventDefault();
      if (record.solved) return;
      const candidate = currentChoice();
      candidateDraft = withChange(faulty, candidate);
      comparison = compare(reference, candidateDraft);
      record = {attempts:record.attempts + 1, last:candidate, solved:comparison.matches};
      const accepted = persist(entry.id, record, true);
      if (accepted !== record) { select(entry.id); return; }
      updateResult();
      if (record.solved) (get('next').hidden ? get('case') : get('next')).focus({preventScroll:true});
    }, on);
    get('undo').addEventListener('click', () => {
      record.last = null;
      comparison = baseline; candidateDraft = faulty;
      const accepted = persist(entry.id, record);
      if (accepted !== record) { select(entry.id); return; }
      updateResult();
      get('submit').focus({preventScroll:true});
    }, on);
    get('next').addEventListener('click', () => {
      const files = load().files;
      for (let step=1; step<cases.length; step++) {
        const next = cases[(order + step) % cases.length];
        if (!files[next.id]?.solved) { select(next.id); get('case').focus(); break; }
      }
    }, on);
    get('locate').addEventListener('click', () => {
      if (record.solved) return;
      fields(location());
      get('value').focus();
    }, on);
    get('diff').addEventListener('click', () => toggleMap(!diffVisible), on);
    get('hint').addEventListener('click', () => toggleHint(!hintVisible), on);
    get('zoom').addEventListener('click', e => {
      const target = e.target.closest('[data-in-zoom]');
      if (!target) return;
      zoom = Number(target.dataset.inZoom);
      for (const button of get('zoom').children) button.setAttribute('aria-pressed', String(button === target));
      queueDraw();
    }, on);
    function point(x, y) {
      pointX = Math.max(0, Math.min(comparison.cells[0].length - 1, x));
      pointY = Math.max(0, Math.min(comparison.cells.length - 1, y));
      drawMap();
    }
    get('matrix').addEventListener('click', e => {
      const rect = e.target.getBoundingClientRect();
      point(Math.floor((e.clientX-rect.left)/rect.width*comparison.cells[0].length),
        Math.floor((e.clientY-rect.top)/rect.height*comparison.cells.length));
    }, on);
    get('matrix').addEventListener('keydown', e => {
      const delta = {ArrowUp:[0,-1], ArrowDown:[0,1], ArrowLeft:[-1,0], ArrowRight:[1,0]}[e.key];
      if (delta) { e.preventDefault(); point(pointX+delta[0], pointY+delta[1]); }
    }, on);
    window.addEventListener('storage', e => {
      if (!e.key?.startsWith(storageKey + '.solved.')) return;
      if (e.key === solvedKey(entry.id) && !record.solved) select(entry.id);
      else updateResult();
    }, on);
    let observer;
    if ('ResizeObserver' in window) {
      observer = new ResizeObserver(queueDraw);
      observer.observe(root);
    } else window.addEventListener('resize', queueDraw, on);
    select(initial);
    return {root, redraw:queueDraw, dispose() {
      events.abort();
      if (observer) observer.disconnect();
      cancelAnimationFrame(frame);
    }};
  }

  window.LoomInspection = {show(root) {
    if (!root) return;
    if (view?.root === root) { view.redraw(); return; }
    if (view) view.dispose();
    view = setup(root);
  }};
})();
