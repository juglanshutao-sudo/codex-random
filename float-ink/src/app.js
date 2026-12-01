(() => {
  'use strict';
  const $ = selector => document.querySelector(selector);
  const paper = $('#paper');
  const ctx = paper.getContext('2d', { alpha: false });
  const PREVIEW = [900, 600], PRINT = [1800, 1200];
  const draftKey = 'float-ink.draft.v1';
  const extent = 2 / 3;
  const sizes = {
    drop: [0.016, 0.028, 0.045, 0.065, 0.09],
    stylus: [0.012, 0.022, 0.038, 0.056, 0.080],
    comb: [0.016, 0.025, 0.037, 0.050, 0.065]
  };
  const tools = {
    drop: ['墨滴直径', '点按水面滴墨'],
    stylus: ['针迹宽度', '沿色带拖动，松手落针'],
    comb: ['梳齿间距', '横跨色带拖动七齿梳']
  };
  const motions = { drop: '滴墨', stylus: '拖针', comb: '梳纹' };
  const bathNames = { stone: '涡石', feather: '孔雀羽', tide: '赤潮', clear: '清水' };
  let state = FloatState.create();
  let tool = 'drop', color = '#bf492e';
  let sliderValue = 3;
  let gesture = null;
  let keyboardPoint = { x: 0.5, y: 1 / 3 };
  let revision = 0, queue = null, running = false, booted = false;
  let sticky = '', initialNotice = '', exporting = false, unsaved = false;
  let workerURL;
  const status = $('#status');
  const cursor = $('#cursor');

  function message(value, important = false) {
    status.textContent = value;
    status.dataset.warning = important ? 'true' : 'false';
  }
  function errText(reason) { return String(reason?.message || reason); }
  function selection(parent, attr, value) {
    document.querySelectorAll(parent + ' [' + attr + ']').forEach(btn =>
      btn.setAttribute('aria-pressed', String(btn.getAttribute(attr) === value)));
  }
  function recipe() { return FloatState.recipe(state); }
  function radius() { return sizes[tool][sliderValue - 1]; }
  function updateControls() {
    const current = recipe();
    selection('#tool-options', 'data-tool', tool);
    selection('#pigments', 'data-color', color);
    selection('#presets', 'data-bath', current.id);
    $('#pigments').querySelectorAll('button').forEach(button => { button.disabled = tool !== 'drop'; });
    $('#size-label').textContent = tools[tool][0];
    // One dimension is easier to judge against the tray than arbitrary pixels.
    const fraction = radius() * (tool === 'comb' ? 1 : 2);
    $('#size-value').textContent = (fraction * 100).toFixed(1) + '% 槽宽';
    $('#size').value = sliderValue;
    $('#size').setAttribute('aria-valuetext', $('#size-value').textContent);
    $('#size').style.setProperty('--range-fill', (sliderValue - 1) * 25 + '%');
    $('#tool-tip').textContent = tools[tool][1];
    $('#bath-name').textContent = bathNames[current.id];
    $('#step-count').textContent = current.ops.length + ' 笔';
    $('#undo').disabled = state.cursor === 0;
    $('#redo').disabled = state.cursor === state.history.length;
    $('#export').disabled = exporting || !booted;
    paper.dataset.tool = tool;
    cursor.dataset.tool = tool;
  }

  // Workers run from the same embedded source received by the offline page.
  // A browser that blocks blob workers can still finish on the UI thread.
  function executor() {
    let worker, fallback, awaiting;
    try {
      if (!workerURL) {
        const code = ['engine', 'baths', 'painter'].map(name => $('#source-' + name).textContent).join('\n');
        workerURL = URL.createObjectURL(new Blob([code, '\nstartFloatWorker();'], { type: 'text/javascript' }));
      }
      worker = new Worker(workerURL);
      worker.onmessage = ({ data }) => {
        if (!awaiting) return;
        const { resolve, reject } = awaiting;
        awaiting = null;
        if (data.error) reject(new Error(data.error)); else resolve(data.pixels);
      };
      worker.onerror = event => {
        event.preventDefault();
        worker.terminate();
        worker = null;
        if (awaiting) {
          const { resolve, reject, job } = awaiting;
          awaiting = null;
          local(job).then(resolve, reject);
        }
      };
    } catch { worker = null; }
    function local(job) {
      return new Promise((resolve, reject) => setTimeout(() => {
        try {
          fallback ||= makeFloatPainter(FloatEngine, FloatBaths);
          resolve(fallback(job));
        } catch (e) { reject(e); }
      }, 0));
    }
    return {
      run(job) {
        if (!worker) return local(job);
        return new Promise((resolve, reject) => {
          awaiting = { resolve, reject, job };
          worker.postMessage(job);
        });
      },
      close() { worker?.terminate(); fallback = null; }
    };
  }
  const previewRenderer = executor();

  function put(canvasContext, pixels, width, height) {
    canvasContext.putImageData(new ImageData(new Uint8ClampedArray(pixels.buffer, pixels.byteOffset, pixels.byteLength), width, height), 0, 0);
  }
  function render(draft = null) {
    paper.dataset.pending = 'true';
    queue = { version: ++revision, recipe: recipe(), draft, gesture, state };
    if (!running) drain();
  }
  async function drain() {
    running = true;
    while (queue) {
      const request = queue;
      queue = null;
      try {
        const [width, height] = PREVIEW;
        const pixels = await previewRenderer.run({ width, height, recipe: request.recipe, draft: request.draft });
        const current = request.version === revision;
        // Show completed frames during a long drag even if the pointer has
        // moved again. A released or cancelled gesture must never reappear.
        if (!current && !(request.draft && gesture && request.gesture === gesture && request.state === state)) continue;
        put(ctx, pixels, width, height);
        if (!current) continue;
        paper.dataset.ready = 'true';
        paper.dataset.pending = 'false';
        if (!request.draft) paper.dataset.signature = JSON.stringify(request.recipe);
        if (!booted) {
          booted = true;
          updateControls();
          message(sticky || initialNotice, Boolean(sticky));
        }
      } catch (error) {
        if (request.version !== revision) continue;
        paper.dataset.pending = 'false';
        message('水面绘制失败，可重选底纹重试。' + errText(error), true);
      }
    }
    running = false;
  }
  function persist() {
    try {
      localStorage.setItem(draftKey, FloatState.serialize(state));
      unsaved = false;
      sticky = '';
      return true;
    } catch {
      unsaved = true;
      sticky = '此浏览器无法保存草稿，请在离开前揭纸导出。';
      return false;
    }
  }
  function commit(next, note) {
    state = next;
    const saved = persist();
    updateControls();
    render();
    message(saved ? note + ' · 已存草稿' : sticky, !saved);
  }
  function act(op, note) {
    try { commit(FloatState.append(state, op), note); }
    catch (error) {
      render();
      message(state.cursor >= FloatState.maxHistory ? '本槽已有 128 步。可撤销，或先导出再点底纹新开一槽。' : '未记录这一步。' + errText(error), true);
    }
  }
  function history(action) {
    abortGesture();
    const next = action === 'undo' ? FloatState.undo(state) : FloatState.redo(state);
    if (next !== state) commit(next, action === 'undo' ? '已撤销' : '已重做');
  }
  function clamp(value, max) { return Math.max(0, Math.min(max, value)); }
  function fromPointer(e) {
    const rect = paper.getBoundingClientRect();
    return { x: clamp((e.clientX - rect.left) / rect.width, 1),
      y: extent * clamp((e.clientY - rect.top) / rect.height, 1) };
  }
  function showCursor(point) {
    const diameter = radius() * 2 * paper.getBoundingClientRect().width;
    cursor.style.left = (point.x * 100) + '%';
    cursor.style.top = (point.y / extent * 100) + '%';
    cursor.style.width = cursor.style.height = Math.max(12, diameter) + 'px';
    cursor.hidden = false;
  }
  function abortGesture() {
    const old = gesture;
    gesture = null;
    if (old?.id !== undefined && paper.hasPointerCapture(old.id)) paper.releasePointerCapture(old.id);
    cursor.hidden = true;
    if (old) render();
  }
  function operation(start, end) {
    const params = { type: tool, x: start.x, y: start.y, r: radius() };
    if (tool === 'drop') return { ...params, color };
    const dx = end.x - start.x, dy = end.y - start.y;
    if (Math.hypot(dx, dy) < 0.004) return null;
    return { ...params, dx, dy };
  }
  function finish(start, end) {
    const op = operation(start, end);
    if (op) act(op, '已' + motions[tool]);
    else { render(); message('请拖出一段距离，再松开。'); }
  }
  paper.addEventListener('pointerdown', e => {
    if (!booted || !e.isPrimary || e.button !== 0 || gesture) return;
    e.preventDefault();
    paper.focus({ preventScroll: true });
    keyboardPoint = fromPointer(e);
    gesture = { start: keyboardPoint, id: e.pointerId };
    paper.setPointerCapture(e.pointerId);
    showCursor(keyboardPoint);
    if (tool === 'drop') render(operation(keyboardPoint, keyboardPoint));
  });
  paper.addEventListener('pointermove', e => {
    if (!e.isPrimary || (gesture && gesture.id !== e.pointerId)) return;
    keyboardPoint = fromPointer(e);
    showCursor(keyboardPoint);
    if (gesture && tool !== 'drop') render(operation(gesture.start, keyboardPoint));
  });
  paper.addEventListener('pointerup', e => {
    if (!gesture || gesture.id !== e.pointerId) return;
    const start = gesture.start;
    gesture = null;
    paper.releasePointerCapture(e.pointerId);
    keyboardPoint = fromPointer(e);
    finish(start, keyboardPoint);
    if (e.pointerType !== 'mouse') cursor.hidden = true;
  });
  paper.addEventListener('pointercancel', e => { if (gesture?.id === e.pointerId) abortGesture(); });
  paper.addEventListener('lostpointercapture', e => { if (gesture?.id === e.pointerId) abortGesture(); });
  paper.addEventListener('pointerleave', () => { if (!gesture) cursor.hidden = true; });
  function announcePosition() {
    $('#keyboard-position').textContent = '光标在槽宽 ' + Math.round(keyboardPoint.x * 100) +
      '%、槽高 ' + Math.round(keyboardPoint.y / extent * 100) + '% 处。';
  }
  paper.addEventListener('focus', () => {
    if (paper.matches(':focus-visible')) {
      showCursor(keyboardPoint);
      announcePosition();
    }
  });
  paper.addEventListener('blur', abortGesture);
  paper.addEventListener('keydown', e => {
    if (!booted || e.altKey || e.ctrlKey || e.metaKey || gesture?.id !== undefined) return;
    const step = e.shiftKey ? 0.05 : 0.01;
    const directions = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] };
    if (e.key in directions) {
      e.preventDefault();
      const [dx, dy] = directions[e.key];
      keyboardPoint = { x: clamp(keyboardPoint.x + dx, 1), y: clamp(keyboardPoint.y + dy, extent) };
      showCursor(keyboardPoint);
      announcePosition();
      if (gesture) render(operation(gesture.start, keyboardPoint));
    } else if (e.code === 'Space' || e.key === 'Enter') {
      e.preventDefault();
      if (e.repeat) return;
      showCursor(keyboardPoint);
      if (tool === 'drop') finish(keyboardPoint, keyboardPoint);
      else if (gesture) {
        const start = gesture.start;
        gesture = null;
        finish(start, keyboardPoint);
      } else {
        gesture = { start: keyboardPoint };
        message('已设起点，方向键移动后按空格落笔。');
      }
    }
  });
  window.addEventListener('keydown', e => {
    if ($('#manual').open) return;
    if (e.key === 'Escape' && gesture) { abortGesture(); message('已取消这一笔'); }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
      e.preventDefault();
      history(e.shiftKey ? 'redo' : 'undo');
    }
  });

  function bindGroup(id, handler) {
    $(id).addEventListener('click', e => {
      const button = e.target.closest('button');
      if (button && !button.disabled) handler(button);
    });
  }
  bindGroup('#tool-options', btn => { abortGesture(); tool = btn.dataset.tool; updateControls(); });
  bindGroup('#pigments', btn => { color = btn.dataset.color; updateControls(); });
  bindGroup('#presets', btn => {
    const id = btn.dataset.bath;
    const current = recipe();
    if (state.cursor >= FloatState.maxHistory) {
      const ok = window.confirm('已达 128 步。新开「' + bathNames[id] + '」会替换当前草稿和历史。要保留这张纸，请先取消并揭纸导出。现在新开一槽？');
      if (ok) {
        abortGesture();
        commit(FloatState.create({ id, seed: 1847 }), '已新开' + bathNames[id]);
      }
      return;
    }
    if (id === current.id && !current.ops.length && booted) return;
    abortGesture();
    act({ type: 'bath', id, seed: 1847 }, '已换至' + bathNames[id]);
  });
  $('#size').addEventListener('input', e => { sliderValue = Number(e.target.value); updateControls(); });
  $('#undo').addEventListener('click', () => history('undo'));
  $('#redo').addEventListener('click', () => history('redo'));
  $('#guide').addEventListener('click', () => $('#manual').showModal());
  $('#close-guide').addEventListener('click', () => $('#manual').close());
  $('#manual').addEventListener('click', e => {
    if (e.target !== e.currentTarget) return;
    const box = e.currentTarget.getBoundingClientRect();
    if (e.clientX < box.left || e.clientX > box.right || e.clientY < box.top || e.clientY > box.bottom) e.currentTarget.close();
  });

  $('#export').addEventListener('click', async () => {
    if (exporting || !booted) return;
    const snapshot = recipe(), printer = executor();
    exporting = true;
    updateControls();
    message('正在揭纸，按原配方重新绘制…');
    try {
      const [width, height] = PRINT;
      const pixels = await printer.run({ width, height, recipe: snapshot, cache: false });
      const print = document.createElement('canvas');
      print.width = width; print.height = height;
      put(print.getContext('2d'), pixels, width, height);
      const blob = await new Promise((resolve, reject) => print.toBlob(value =>
        value ? resolve(value) : reject(new Error('PNG 编码失败')), 'image/png'));
      const link = document.createElement('a');
      const url = URL.createObjectURL(blob);
      link.href = url;
      link.download = '浮墨-' + bathNames[snapshot.id] + '-' + snapshot.ops.length + '笔.png';
      document.body.append(link); link.click(); link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 30000);
      message('已生成 1800 × 1200 PNG' + (sticky ? ' · ' + sticky : ''));
    } catch (error) { message('揭纸失败，可再次导出。' + errText(error), true); }
    finally { printer.close(); exporting = false; updateControls(); }
  });
  window.addEventListener('storage', e => {
    if (e.key !== draftKey || !e.newValue || unsaved) return;
    try {
      // A delayed storage event can describe a draft already superseded by a
      // local edit. Only display the current durable recipe.
      if (localStorage.getItem(draftKey) !== e.newValue) return;
      const updated = FloatState.restore(e.newValue);
      abortGesture(); state = updated; updateControls(); render(); message('已载入另一标签页的草稿');
    } catch { message('另一标签页的草稿无法读取，当前水面已保留。', true); }
  });

  try {
    const raw = localStorage.getItem(draftKey);
    if (raw) { state = FloatState.restore(raw); initialNotice = '已恢复上次的水面'; }
  } catch { sticky = '草稿无法读取，已打开初始水面。'; }
  [paper.width, paper.height] = PREVIEW;
  updateControls();
  message('正在调制水面…');
  render();
  for (const btn of document.querySelectorAll('#presets [data-bath]')) {
    const thumb = btn.querySelector('canvas');
    thumb.width = 126; thumb.height = 84;
    put(thumb.getContext('2d'), FloatBaths.render(btn.dataset.bath, 1847, 126, 84), 126, 84);
  }
})();
