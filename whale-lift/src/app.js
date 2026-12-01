(() => {
  'use strict';

  const M = globalThis.WhaleMechanism;
  const presets = [
    [2, 5, 10, 15, 18, 15, 10, 5],
    [2, 6, 14, 6, 2, 5, 12, 5],
    [1, 2, 3, 20, 3, 2, 2, 1]
  ];
  const key = 'whale-lift:draft:v1';
  const $ = id => document.getElementById(id);
  const matches = (a, b) => a.length === b.length && a.every((value, i) => value === b[i]);
  const motionQuery = matchMedia('(prefers-reduced-motion: reduce)');
  const data = { version: 1, knots: presets[0].slice(), angle:135, selected:3, stepMode:null };
  const validLift = value => Number.isInteger(value) && value >= 0 && value <= M.MAX_LIFT;
  let saveMessage = '本机草稿 · 待编辑';
  let saveWarning = false;

  function readDraft() {
    let raw;
    try {
      raw = localStorage.getItem(key);
    } catch {
      saveWarning = true;
      saveMessage = '本机存储不可用 · 可导出纸样';
      return;
    }
    if (raw === null) return;
    try {
      const saved = JSON.parse(raw);
      if (saved?.version !== 1 || !Array.isArray(saved.knots) || saved.knots.length !== 8 ||
          !saved.knots.every(validLift) || !Number.isFinite(saved.angle) || saved.angle < 0 ||
          saved.angle >= 360 || !Number.isInteger(saved.selected) || saved.selected < 0 || saved.selected > 7) {
        throw new Error('invalid draft');
      }
      Object.assign(data, { knots:saved.knots, angle:saved.angle, selected:saved.selected,
        stepMode:typeof saved.stepMode === 'boolean' ? saved.stepMode : null });
      saveMessage = '已恢复本机草稿';
    } catch {
      saveWarning = true;
      saveMessage = '草稿无法读取 · 已打开长涌样谱';
    }
  }

  function storageStatus() {
    $('storage-status').textContent = saveMessage;
    $('save-light').classList.toggle('warning',saveWarning);
  }

  function save() {
    try {
      localStorage.setItem(key,JSON.stringify(data));
      saveMessage = '草稿已存至本机';
      saveWarning = false;
    } catch {
      saveMessage = '本机存储不可用 · 可导出纸样';
      saveWarning = true;
    }
    storageStatus();
  }

  readDraft();
  const undo = [];
  let before = null;
  let frame = null;
  let startTime = null;
  let startAngle = data.angle;
  let solution = M.solve(data.knots);
  const stage = WhaleStage.mount($('stage'));
  const chart = WhaleChart.mount($('chart'), {
    onSelect: select, onEdit: edit, onBegin: begin, onEnd: end
  });

  function manualMode() { return data.stepMode ?? motionQuery.matches; }

  function paintPhase() {
    const degrees = data.angle;
    const lift = M.actual(solution, degrees);
    const display = Math.floor(degrees);
    chart.phase(degrees);
    stage.pose(degrees, lift);
    $('phase').value = display;
    $('phase').style.setProperty('--pos',(display / 359 * 100) + '%');
    $('phase').setAttribute('aria-valuetext', display + ' 度');
    $('angle-value').textContent = display + '°';
    $('lift-value').textContent = lift.toFixed(1);
    $('target-value').textContent = M.desired(data.knots,degrees).toFixed(1);
  }

  function paintSelection() {
    chart.update(data.knots,solution,data.selected);
    $('point-label').textContent = '节点 ' + String(data.selected + 1).padStart(2,'0');
    $('point-angle').textContent = data.selected * 45 + '°';
    const value = data.knots[data.selected];
    $('point-value').textContent = value + ' mm';
    $('lower').disabled = value === 0;
    $('raise').disabled = value === M.MAX_LIFT;
  }

  function paintProfile() {
    stage.setProfile(solution);
    paintSelection();
    paintPhase();
    document.querySelectorAll('[data-preset]').forEach(button => {
      button.setAttribute('aria-pressed', matches(presets[Number(button.dataset.preset)],data.knots));
    });
    const lost = solution.maxLoss >= .05;
    $('fit-mark').closest('.result').dataset.loss = String(lost);
    $('fit-title').textContent = lost ? '最大升程差 ' + solution.maxLoss.toFixed(1) + ' mm' : '轮廓贴合目标';
    $('fit-description').textContent = lost
      ? '最大差值出现在 ' + solution.worstAngle + '°。降低尖峰或抬高相邻节点，再试转一次。'
      : '实际行程 ' + solution.travel.toFixed(1) + ' mm，各采样角的升程差小于 0.05 mm。';
  }

  function transport() {
    const playing = frame !== null;
    $('run').setAttribute('aria-pressed',String(playing));
    $('run-text').textContent = playing ? '暂停' : manualMode() ? '步进' : '试转一圈';
    $('run').title = manualMode() ? '向前转动 15°' : playing ? '暂停转轴' : '六秒试转一圈，转完自动停止';
    $('run-icon').setAttribute('href',playing ? '#pause' : '#play');
  }

  function stop(remember = false) {
    if (frame === null) return;
    cancelAnimationFrame(frame);
    frame = null;
    startTime = null;
    transport();
    if (remember) save();
  }

  function tick(now) {
    if (startTime === null) startTime = now;
    const travelled = (now - startTime) * 0.06;
    data.angle = travelled >= 360 ? startAngle : (startAngle + travelled) % 360;
    paintPhase();
    if (travelled >= 360) stop(true);
    else frame = requestAnimationFrame(tick);
  }

  function select(index) {
    stop();
    data.selected = index;
    data.angle = index * 45;
    paintSelection();
    paintPhase();
    save();
  }
  function begin() {
    stop();
    before = { knots:data.knots.slice(), selected:data.selected, angle:data.angle };
  }
  function end() {
    if (before && !matches(before.knots,data.knots)) {
      undo.push(before);
      if (undo.length > 48) undo.shift();
      $('undo-button').disabled = false;
      save();
    }
    before = null;
  }
  function edit(index,value) {
    if (!validLift(value) || value === data.knots[index]) return;
    data.knots[index] = value;
    data.selected = index;
    data.angle = index * 45;
    solution = M.solve(data.knots);
    paintProfile();
  }
  function nudge(delta) {
    begin();
    edit(data.selected, data.knots[data.selected] + delta);
    end();
  }
  function undoEdit() {
    if (before || !undo.length) return;
    stop();
    Object.assign(data,undo.pop());
    solution = M.solve(data.knots);
    paintProfile();
    $('undo-button').disabled = undo.length === 0;
    save();
  }

  $('presets').addEventListener('click', event => {
    const button = event.target.closest('[data-preset]');
    if (!button) return;
    const index = Number(button.dataset.preset);
    begin();
    data.knots = presets[index].slice();
    data.selected = [3,2,3][index];
    data.angle = data.selected * 45;
    solution = M.solve(data.knots);
    paintProfile();
    end();
    save();
  });
  $('lower').onclick = () => nudge(-1);
  $('raise').onclick = () => nudge(1);
  $('undo-button').onclick = undoEdit;
  $('phase').addEventListener('input', () => {
    stop();
    data.angle = Number($('phase').value);
    paintPhase();
  });
  $('phase').addEventListener('change',save);
  $('run').onclick = () => {
    if (frame !== null) return stop(true);
    if (manualMode()) {
      data.angle = (data.angle + 15) % 360;
      paintPhase();
      save();
    } else {
      startAngle = data.angle;
      startTime = null;
      frame = requestAnimationFrame(tick);
      transport();
    }
  };

  $('guide-open').onclick = () => {
    stop(true);
    $('step-mode').checked = manualMode();
    $('guide').showModal();
  };
  $('guide-close').onclick = () => $('guide').close();
  $('step-mode').onchange = () => {
    data.stepMode = $('step-mode').checked;
    transport();
    save();
  };
  motionQuery.addEventListener('change', () => {
    if (data.stepMode !== null) return;
    stop(true);
    $('step-mode').checked = manualMode();
    transport();
  });
  window.addEventListener('keydown', event => {
    if (!$('guide').open && (event.ctrlKey || event.metaKey) && !event.shiftKey && event.key.toLowerCase() === 'z') {
      event.preventDefault();
      undoEdit();
    }
  });
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(true); });
  window.addEventListener('pagehide', () => {
    if (frame !== null || before) save();
  });

  let noticeTimer;
  function notify(message) {
    $('notice').textContent = message;
    clearTimeout(noticeTimer);
    noticeTimer = setTimeout(() => { $('notice').textContent = ''; }, 3800);
  }
  function exportSheet() {
    stop(true);
    try {
      const blob = new Blob([WhalePrint.sheet(data.knots,solution)], {type:'image/svg+xml;charset=utf-8'});
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'whale-lift-' + data.knots.join('-') + '.svg';
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 5000);
      notify('纸样已生成，请按 100% 打印。');
    } catch {
      notify('纸样生成失败，草稿仍可继续编辑。');
    }
  }
  $('export').onclick = exportSheet;
  $('export-mobile').onclick = exportSheet;

  storageStatus();
  transport();
  paintProfile();
})();
