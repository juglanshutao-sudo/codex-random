(() => {
  'use strict';

  const byId = id => document.getElementById(id);
  const buttons = name => Array.from(document.querySelectorAll('[data-' + name + ']'));
  const stationButtons = buttons('station');
  const peakButtons = buttons('peak');
  const wallSelects = buttons('wall');
  const caseSelect = byId('case');
  const canvas = byId('trace');
  const listen = byId('listen');
  const listenLabel = byId('listen-label');
  const idleListenLabel = listenLabel.textContent;
  const feedback = byId('survey-feedback');
  const solution = byId('solution');
  const blueprint = byId('blueprint');
  const saveButtons = [byId('save'), byId('solution-save')];
  const cases = new Map();
  let activeCase;
  let progress;
  let playing = false;
  let playbackVersion = 0;

  function newProgress(id) {
    return {
      observations: { origin: Survey.observe(id, 'origin'), east: Survey.observe(id, 'east') },
      station: 'east',
      peak: 0,
      assignment: { north: null, east: null, south: null, west: null },
      report: null,
      hintOpen: false,
      message: '',
    };
  }

  function notify(message) {
    progress.message = message;
    feedback.textContent = message;
  }

  function drawTrace() {
    const { observations, station, peak } = progress;
    SurveyTraces.draw(canvas, observations.origin, observations[station], {
      selected: peak, station,
    });
  }

  function milliseconds(echo) {
    return (echo.sample * 1000 / Survey.rate).toFixed(2);
  }

  function showPeak() {
    const { peak, observations } = progress;
    peakButtons.forEach(button => {
      const index = Number(button.dataset.peak);
      button.setAttribute('aria-pressed', String(index === peak));
      button.querySelector('[data-time]').textContent = milliseconds(observations.origin[index]) + ' ms';
    });
    const echo = observations.origin[peak];
    const distance = echo.sample * 343 / (2 * Survey.rate);
    byId('peak-readout').textContent = 'P' + (peak + 1) + ' · 往返 ' + milliseconds(echo) +
      ' ms · 距墙 ' + distance.toFixed(2) + ' m';
  }

  function showStations() {
    const { observations, station } = progress;
    for (const button of stationButtons) {
      const id = button.dataset.station;
      button.setAttribute('aria-pressed', String(id === station));
      byId(id + '-state').textContent = observations[id] ? '已采样' : '点击采样';
    }
    byId('station-label').textContent = Survey.stations[station].label;
    byId('origin-times').textContent = observations.origin.map(milliseconds).join('、') + ' ms';
    byId('station-times').textContent = observations[station].map(milliseconds).join('、') + ' ms';
    byId('record-count').textContent = Object.keys(observations).length + ' / 3';
    byId('compatible').textContent = String(Survey.candidates(observations).length);
  }

  function showReport() {
    const report = progress.report;
    solution.hidden = !report;
    if (report) {
      blueprint.innerHTML = report.svg;
      byId('dimensions').textContent = '宽 ' + report.width.toFixed(2) + ' m × 深 ' +
        report.height.toFixed(2) + ' m';
    } else {
      blueprint.replaceChildren();
      byId('dimensions').textContent = '';
    }
    for (const button of saveButtons) {
      button.disabled = !report;
      button.title = report ? '保存当前案卷的 SVG 图纸' : '校验通过后可保存图纸';
    }
  }

  function showHint() {
    byId('hint').setAttribute('aria-expanded', String(progress.hintOpen));
    byId('hint-body').hidden = !progress.hintOpen;
  }

  function setPlaying(active) {
    playing = active;
    listen.classList.toggle('playing', active);
    listen.setAttribute('aria-pressed', String(active));
    listenLabel.textContent = active ? '停止回放' : idleListenLabel;
  }

  function stopPlayback() {
    playbackVersion++;
    SurveyPlayer.stop();
    setPlaying(false);
  }

  function openCase(id) {
    stopPlayback();
    activeCase = Survey.cases.find(entry => entry.id === id);
    if (!cases.has(id)) cases.set(id, newProgress(id));
    progress = cases.get(id);
    caseSelect.value = id;
    const number = Survey.cases.indexOf(activeCase) + 1;
    byId('case-no').textContent = String(number).padStart(2, '0') + ' / ' +
      String(Survey.cases.length).padStart(2, '0');
    byId('case-title').textContent = activeCase.title;
    byId('case-subtitle').textContent = activeCase.subtitle;
    for (const select of wallSelects) {
      const peak = progress.assignment[select.dataset.wall];
      select.value = peak === null ? '' : String(peak);
    }
    feedback.textContent = progress.message;
    showStations();
    showPeak();
    showHint();
    showReport();
    drawTrace();
  }

  for (const select of wallSelects) {
    select.add(new Option('选峰', ''));
    for (let index = 0; index < 4; index++) select.add(new Option('P' + (index + 1), String(index)));
    select.addEventListener('change', () => {
      progress.assignment[select.dataset.wall] = select.value === '' ? null : Number(select.value);
      if (progress.report) {
        progress.report = null;
        showReport();
        notify('归档已更改，请重新校验图纸。');
      } else if (progress.message) {
        notify('');
      }
    });
  }

  for (const button of stationButtons) button.addEventListener('click', () => {
    const station = button.dataset.station;
    if (station === progress.station) return;
    stopPlayback();
    const recorded = Boolean(progress.observations[station]);
    if (!recorded) progress.observations[station] = Survey.observe(activeCase.id, station);
    progress.station = station;
    showStations();
    drawTrace();
    notify((recorded ? '已切换至' : '已采集') + Survey.stations[station].label + '的回声记录。');
  });
  for (const button of peakButtons) button.addEventListener('click', () => {
    progress.peak = Number(button.dataset.peak);
    showPeak();
    drawTrace();
  });
  caseSelect.addEventListener('change', () => openCase(caseSelect.value));
  byId('reset').addEventListener('click', () => {
    cases.delete(activeCase.id);
    openCase(activeCase.id);
    notify('本案已重置，原点和东移记录可供比对。');
  });
  byId('hint').addEventListener('click', () => {
    progress.hintOpen = !progress.hintOpen;
    showHint();
  });

  byId('check').addEventListener('click', () => {
    const { observations, assignment } = progress;
    const assigned = Object.values(assignment).filter(peak => peak !== null);
    if (new Set(assigned).size !== assigned.length) {
      notify('有重复的原点峰。每个峰只能分配给一面墙。');
      return;
    }
    const missing = stationButtons.find(button => !observations[button.dataset.station]);
    if (missing) {
      notify('请先采集' + Survey.stations[missing.dataset.station].label +
        '的记录，再用三个测点校验墙面归属。');
      return;
    }
    if (assigned.length !== 4) {
      notify('还有 ' + (4 - assigned.length) + ' 面墙未选峰，请补全归档。');
      return;
    }
    if (Survey.candidates(observations).length !== 1) {
      notify('现有观测仍有多种解释，无法唯一复原。');
      return;
    }
    if (Survey.candidates(observations, assignment).length !== 1) {
      const mismatched = stationButtons.map(button => button.dataset.station).find(station =>
        Survey.candidates({ origin: observations.origin, [station]: observations[station] }, assignment).length === 0);
      const clue = mismatched ? Survey.stations[mismatched].label + '的记录' : '测点记录';
      notify('归档与' + clue + '不符。请再比较哪些回声提前、哪些推迟。');
      return;
    }
    const plan = Survey.plan(observations.origin, assignment);
    progress.report = {
      width: plan.width, height: plan.height,
      svg: SurveyReport.svg(plan, activeCase.title, assignment, observations),
    };
    showReport();
    notify('校验通过。四面墙均与观测吻合，图纸已复原。');
    byId('solution-title').focus({ preventScroll: true });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    solution.scrollIntoView({ block: 'start', behavior: reduced ? 'instant' : 'smooth' });
  });

  listen.addEventListener('click', async () => {
    if (playing) {
      stopPlayback();
      return;
    }
    const version = ++playbackVersion;
    setPlaying(true);
    try {
      const reading = progress.observations[progress.station];
      await SurveyPlayer.play(Survey.trace(reading), () => {
        if (version === playbackVersion) setPlaying(false);
      });
    } catch {
      if (version === playbackVersion) {
        stopPlayback();
        notify('当前无法回放音频，可展开测点读数继续比对。');
      }
    }
  });

  function saveReport() {
    if (!progress.report) return;
    const link = document.createElement('a');
    let url;
    try {
      url = URL.createObjectURL(new Blob([progress.report.svg], { type: 'image/svg+xml;charset=utf-8' }));
      link.href = url;
      link.download = 'echo-survey-' + activeCase.id + '.svg';
      document.body.appendChild(link);
      link.click();
      notify('已导出' + activeCase.title + '的 SVG 图纸。');
    } catch {
      notify('图纸保存失败，请重试。');
    } finally {
      link.remove();
      if (url) setTimeout(() => URL.revokeObjectURL(url), 30000);
    }
  }
  for (const button of saveButtons) button.addEventListener('click', saveReport);

  openCase('folio');
  if (window.ResizeObserver) new ResizeObserver(drawTrace).observe(canvas);
  window.addEventListener('resize', drawTrace);
  window.addEventListener('pagehide', stopPlayback);
})();
