(() => {
  'use strict';

  const windowRows = 12;
  const columnCount = 32;
  const number = value => String(value).padStart(2, '0');
  let active = null;

  function swatch(canvas, draft, row, first, shown, columns) {
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    if (!width || !height) return;
    const ratio = Math.min(window.devicePixelRatio || 1, 3);
    const pixelWidth = Math.round(width * ratio);
    const pixelHeight = Math.round(height * ratio);
    if (canvas.width !== pixelWidth || canvas.height !== pixelHeight) {
      canvas.width = pixelWidth;
      canvas.height = pixelHeight;
    }
    const ctx = canvas.getContext('2d');
    ctx.setTransform(pixelWidth / width, 0, 0, pixelHeight / height, 0, 0);
    ctx.clearRect(0, 0, width, height);

    const left = 8;
    const top = 9;
    const right = 30;
    const bottom = 9;
    const clothWidth = width - left - right;
    const clothHeight = height - top - bottom;
    const dx = clothWidth / columns;
    const dy = clothHeight / shown;
    // Taut, exposed warp runs through the part of the loom the weft has yet to reach.
    ctx.fillStyle = '#e6e0d1';
    ctx.fillRect(left, top, clothWidth, clothHeight);
    for (let x = 0; x < columns; x++) {
      const startX = left + x * dx;
      const yarnIndex = draft.warpOrder[x % draft.warpOrder.length];
      ctx.fillStyle = draft.warpColors[yarnIndex];
      ctx.fillRect(startX + dx * 0.29, top, dx * 0.42, clothHeight);
      ctx.fillStyle = 'rgba(255,255,255,.24)';
      ctx.fillRect(startX + dx * 0.31, top, Math.max(.65, dx * .08), clothHeight);
    }

    // Draw the lower yarn before the upper yarn so the direction at a crossing is visible.
    for (let y = first; y <= row; y++) {
      const startY = top + (y - first) * dy;
      ctx.fillStyle = draft.weftColors[draft.weftOrder[y % draft.weftOrder.length]];
      ctx.fillRect(left, startY + dy * .035, clothWidth, dy * .93);
      for (let x = 0; x < columns; x++) {
        const startX = left + x * dx;
        const up = window.LoomEngine.isWarpUp(draft, x, y);
        ctx.fillStyle = window.LoomEngine.yarnAt(draft, x, y);
        if (up) {
          ctx.fillRect(startX + dx * .04, startY, dx * .92, dy);
          ctx.fillStyle = 'rgba(255,255,255,.22)';
          ctx.fillRect(startX + dx * .15, startY, Math.max(.65, dx * .095), dy);
          ctx.fillStyle = 'rgba(35,25,20,.15)';
          ctx.fillRect(startX + dx * .82, startY, dx * .09, dy);
        } else {
          ctx.fillRect(startX, startY + dy * .06, dx, dy * .88);
          ctx.fillStyle = 'rgba(255,255,255,.24)';
          ctx.fillRect(startX, startY + dy * .15, dx, Math.max(.75, dy * .08));
          ctx.fillStyle = 'rgba(35,25,20,.16)';
          ctx.fillRect(startX, startY + dy * .81, dx, dy * .10);
        }
      }
    }

    // A pointer stays outside the yarn so it cannot mask the selected crossing.
    const edge = left + clothWidth;
    const centerY = top + (row - first + .5) * dy;
    ctx.fillStyle = '#a43d28';
    ctx.beginPath();
    ctx.moveTo(edge + 2, centerY);
    ctx.lineTo(edge + 8, centerY - 4);
    ctx.lineTo(edge + 8, centerY + 4);
    ctx.closePath();
    ctx.fill();
    ctx.font = '10px ui-monospace, monospace';
    ctx.textBaseline = 'middle';
    ctx.fillText(String(row + 1), edge + 10, centerY);
  }

  function open(dialog, draft) {
    if (active) active.dispose(false);
    const engine = window.LoomEngine;
    const total = engine.stats(draft).weftPeriod;
    const shown = Math.min(windowRows, total);
    const columns = columnCount;
    const opener = document.activeElement;
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const events = new AbortController();
    const on = {signal: events.signal};
    let row = 0;
    let timer = null;
    let alive = true;
    let observer = null;
    let lastAnnounced = '';

    dialog.setAttribute('aria-labelledby', 'pb-title');
    dialog.innerHTML = `
      <section class="pb-panel">
        <header class="pb-header">
          <div><p class="pb-kicker" lang="en">PICK BY PICK</p><h2 id="pb-title">逐梭演示</h2></div>
          <button type="button" class="pb-close" data-action="close" aria-label="关闭演示" autofocus>×</button>
        </header>
        <div class="pb-body">
          <div class="pb-meter">
            <span>当前梭数</span><strong data-pb="pick"></strong><span class="pb-total" data-pb="total"></span>
          </div>
          <div class="pb-cloth"><canvas data-pb="cloth" role="img" aria-label="交织布样"></canvas></div>
          <div class="pb-caption"><span>经线 ↓</span><span data-pb="direction"></span><span data-pb="range"></span></div>
          <div class="pb-readouts">
            <div class="pb-pedal"><span>踩下踏板</span><b data-pb="pedal"></b></div>
            <div class="pb-lift"><span>提起的综框</span><div data-pb="shafts" class="pb-shafts" role="group" aria-label="综框状态"></div></div>
          </div>
          <p class="pb-note">提起的综框把经线抬到布面，纬线从下方穿过。其余交点露出本梭的纬线。</p>
        </div>
        <footer class="pb-controls">
          <button type="button" data-action="restart">重来</button>
          <div class="pb-steps">
            <button type="button" data-action="prev">上一梭</button>
            <button type="button" data-action="play" class="pb-play">播放</button>
            <button type="button" data-action="next">下一梭</button>
          </div>
        </footer>
        <p class="pb-sr" data-pb="status" role="status"></p>
      </section>`;

    const get = key => dialog.querySelector('[data-pb="' + key + '"]');
    const button = key => dialog.querySelector('[data-action="' + key + '"]');
    const canvas = get('cloth');
    const indicators = Array.from({length: 4}, (_, shaft) => {
      const marker = document.createElement('span');
      marker.textContent = String(shaft + 1);
      get('shafts').append(marker);
      return marker;
    });
    get('total').textContent = ' / ' + number(total);
    function firstVisible() {
      return Math.max(0, Math.min(row - shown + 3, total - shown));
    }
    function draw() {
      swatch(canvas, draft, row, firstVisible(), shown, columns);
    }
    function stop() {
      window.clearTimeout(timer);
      timer = null;
    }
    function render() {
      const pedal = draft.treadling[row % draft.treadling.length];
      const lifts = draft.tieup[pedal];
      const raised = [];
      get('pick').textContent = number(row + 1);
      get('pedal').textContent = number(pedal + 1);
      get('direction').textContent = row % 2 ? '← 送纬' : '送纬 →';
      get('range').textContent = '第 ' + (firstVisible() + 1) + '–' + (firstVisible() + shown) + ' 梭';
      indicators.forEach((marker, shaft) => {
        marker.classList.toggle('pb-raised', lifts[shaft]);
        marker.setAttribute('role', 'img');
        marker.setAttribute('aria-label', (shaft + 1) + ' 号综框' + (lifts[shaft] ? '提起' : '落下'));
        if (lifts[shaft]) raised.push(shaft + 1);
      });
      const state = '第 ' + (row + 1) + ' 梭，踩下 ' + (pedal + 1) + ' 号踏板，' +
        (raised.length ? '提起 ' + raised.join('、') + ' 号综框' : '所有综框落下') + '。';
      canvas.setAttribute('aria-label', state + '画面展示左起 ' + columns + ' 根经线的交织。');
      // Avoid announcing every changing frame during automatic playback.
      if (timer === null && state !== lastAnnounced) {
        get('status').textContent = state;
        lastAnnounced = state;
      }
      button('restart').disabled = row === 0 && timer === null;
      button('prev').disabled = row === 0;
      button('next').disabled = row === total - 1;
      button('play').disabled = total < 2;
      button('play').textContent = timer === null ? '播放' : '暂停';
      button('play').setAttribute('aria-pressed', String(timer !== null));
      draw();
    }
    function schedule() {
      timer = window.setTimeout(() => {
        timer = null;
        if (!alive || !dialog.open) return;
        row++;
        if (row < total - 1) schedule();
        render();
      }, reducedMotion.matches ? 1000 : 640);
    }
    function change(action) {
      if (action === 'play' && timer === null) {
        if (total < 2) return;
        if (row === total - 1) row = 0;
        schedule();
      } else {
        stop();
        if (action === 'prev') row = Math.max(0, row - 1);
        if (action === 'next') row = Math.min(total - 1, row + 1);
        if (action === 'restart') row = 0;
      }
      render();
    }
    function dispose(restore) {
      if (!alive) return;
      alive = false;
      stop();
      events.abort();
      if (observer) observer.disconnect();
      if (active && active.dispose === dispose) active = null;
      if (restore && opener && opener.isConnected) opener.focus({preventScroll: true});
    }
    function close() {
      if (dialog.open) dialog.close();
      dispose(true);
    }
    dialog.addEventListener('click', event => {
      if (event.target === dialog) {
        const bounds = dialog.getBoundingClientRect();
        if (event.clientX < bounds.left || event.clientX > bounds.right ||
            event.clientY < bounds.top || event.clientY > bounds.bottom) close();
        return;
      }
      const control = event.target.closest('[data-action]');
      if (!control || control.disabled) return;
      if (control.dataset.action === 'close') close();
      else change(control.dataset.action);
    }, on);
    dialog.addEventListener('cancel', event => {
      event.preventDefault();
      close();
    }, on);
    dialog.addEventListener('close', () => {
      if (!dialog.open) dispose(true);
    }, on);
    document.addEventListener('visibilitychange', () => {
      if (document.hidden && timer !== null) {
        stop();
        render();
      }
    }, on);
    active = {dispose};
    if (!dialog.open) dialog.showModal();
    if ('ResizeObserver' in window) {
      observer = new ResizeObserver(draw);
      observer.observe(canvas);
    } else {
      window.addEventListener('resize', draw, on);
    }
    render();
  }

  window.LoomPlayback = {open};
})();
