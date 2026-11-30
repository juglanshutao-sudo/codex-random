/* Editable, diatonic, fifteen-lane paper tape. All note changes belong to the caller. */
(() => {
  'use strict';

  const tones = ['C4', 'D4', 'E4', 'F4', 'G4', 'A4', 'B4', 'C5', 'D5', 'E5', 'F5', 'G5', 'A5', 'B5', 'C6'];
  const pitchCount = tones.length;
  const stepsPerBar = 8;
  let instance = 0;

  function element(tag, name, value) {
    const item = document.createElement(tag);
    item.className = 'pt-strip__' + name;
    if (value !== undefined) item.textContent = value;
    return item;
  }

  function locationText(step) {
    const bar = Math.floor(step / stepsPerBar) + 1;
    const beat = Math.floor(step % stepsPerBar / 2) + 1;
    return '第 ' + bar + ' 小节，第 ' + beat + ' 拍' + (step % 2 ? '后半拍' : '');
  }

  function mount(container, { onToggle, onSeek, onAudition } = {}) {
    const uid = ++instance;
    const viewport = element('div', 'viewport');
    viewport.tabIndex = -1;
    const paper = element('div', 'paper');
    const ruler = element('div', 'ruler');
    const grid = element('div', 'grid');
    const help = element('span', 'sr', '方向键移动，空格或回车打孔或补孔。Home 和 End 跳到纸带两端。');
    const tracking = element('div', 'tracking');
    const head = element('div', 'head');
    const topFeed = element('div', 'feed');
    const bottomFeed = element('div', 'feed');
    const cellRows = [];
    const tineButtons = [];
    const rulerButtons = [];
    let steps = 0;
    let position = null;
    let isPlaying = false;
    let selectedStep = 0;
    let selectedPitch = 7;
    let keyPitch = 7;
    let rulerStep = 0;
    let holes = new Set();

    container.classList.add('pt-strip');
    container.replaceChildren(help, viewport);
    help.id = 'pt-strip-help-' + uid;
    grid.setAttribute('role', 'grid');
    grid.setAttribute('aria-describedby', help.id);
    grid.setAttribute('aria-rowcount', pitchCount);
    ruler.setAttribute('role', 'group');
    ruler.setAttribute('aria-label', '播放起点，左右方向键移动');
    tracking.setAttribute('aria-hidden', 'true');
    topFeed.setAttribute('aria-hidden', 'true');
    bottomFeed.setAttribute('aria-hidden', 'true');
    head.hidden = true;
    tracking.append(head);
    paper.append(topFeed, ruler, grid, bottomFeed, tracking);
    viewport.append(paper);

    function scrollToStep(step) {
      const marker = rulerButtons[step];
      if (!marker || viewport.scrollWidth <= viewport.clientWidth + 1) return;
      const visible = viewport.getBoundingClientRect();
      const target = marker.getBoundingClientRect();
      const labelWidth = tineButtons[0].getBoundingClientRect().width;
      const overLeft = target.left - visible.left - labelWidth;
      const overRight = target.right - visible.right;
      if (overLeft < -1) viewport.scrollLeft += overLeft;
      else if (overRight > 1) viewport.scrollLeft += overRight;
    }

    function focusCell(step, pitch) {
      if (!steps || !Number.isInteger(step) || !Number.isInteger(pitch)) return;
      step = Math.max(0, Math.min(steps - 1, step));
      pitch = Math.max(0, Math.min(pitchCount - 1, pitch));
      cellRows[selectedPitch][selectedStep].tabIndex = -1;
      rulerButtons[selectedStep].removeAttribute('data-edit');
      selectedStep = step;
      rulerButtons[step].setAttribute('data-edit', '');
      selectedPitch = pitch;
      const cell = cellRows[pitch][step];
      cell.tabIndex = 0;
      cell.focus({ preventScroll: true });
      scrollToStep(step);
    }

    function paintPosition(step, current) {
      if (step === null || step >= steps) return;
      rulerButtons[step].toggleAttribute('data-now', current);
      for (const row of cellRows) row[step].toggleAttribute('data-now', current);
    }

    function setPosition(step, follow = false) {
      const next = Number.isInteger(step) && step >= 0 && step < steps ? step : null;
      paintPosition(position, false);
      position = next;
      head.hidden = next === null;
      if (next === null) return;
      paper.style.setProperty('--pt-now', next);
      paintPosition(next, true);
      if (isPlaying || follow) scrollToStep(next);
    }

    function makeFeed(feed) {
      feed.replaceChildren();
      feed.append(element('span', 'feed-edge'));
      for (let step = 0; step < steps; step += 2) {
        feed.append(element('i', 'sprocket'));
      }
    }

    function buildTape(length) {
      const hadCellFocus = grid.contains(document.activeElement) && document.activeElement?.classList.contains('pt-strip__cell');
      const hadRulerFocus = ruler.contains(document.activeElement);
      const hadKeyFocus = tineButtons.includes(document.activeElement);
      steps = length;
      selectedStep = Math.min(selectedStep, steps - 1);
      rulerStep = Math.min(rulerStep, steps - 1);
      position = position !== null && position < steps ? position : null;
      paper.style.setProperty('--pt-steps', steps);
      grid.setAttribute('aria-colcount', steps + 1);
      ruler.replaceChildren();
      grid.replaceChildren();
      holes = new Set();
      cellRows.length = 0;
      tineButtons.length = 0;
      rulerButtons.length = 0;
      makeFeed(topFeed);
      makeFeed(bottomFeed);
      ruler.append(element('span', 'rule-label', '小节'));
      for (let step = 0; step < steps; step++) {
        const tick = element('button', 'tick');
        tick.type = 'button';
        tick.dataset.step = step;
        tick.tabIndex = step === rulerStep ? 0 : -1;
        tick.title = '定位到' + locationText(step);
        tick.setAttribute('aria-label', tick.title);
        if (step % stepsPerBar === 0) {
          tick.dataset.bar = '';
          tick.textContent = String(1 + step / stepsPerBar).padStart(2, '0');
        } else if (step % 2 === 0) {
          tick.dataset.beat = '';
        }
        ruler.append(tick);
        rulerButtons.push(tick);
      }

      const rows = document.createDocumentFragment();
      for (let pitch = pitchCount - 1; pitch >= 0; pitch--) {
        const row = element('div', 'row');
        row.setAttribute('role', 'row');
        row.setAttribute('aria-rowindex', pitchCount - pitch);
        if (tones[pitch][0] === 'C') row.dataset.octave = '';
        const key = element('div', 'key');
        key.setAttribute('role', 'rowheader');
        const tine = element('button', 'tine', tones[pitch]);
        tine.type = 'button';
        tine.dataset.pitch = pitch;
        tine.tabIndex = pitch === keyPitch ? 0 : -1;
        tine.title = '试听 ' + tones[pitch];
        tine.setAttribute('aria-label', tine.title + '，上下方向键切换音高');
        key.append(tine);
        row.append(key);
        tineButtons[pitch] = tine;
        const cells = [];
        for (let step = 0; step < steps; step++) {
          const cell = element('button', 'cell');
          cell.type = 'button';
          cell.dataset.step = step;
          cell.dataset.pitch = pitch;
          if (step % stepsPerBar === 0) cell.dataset.bar = '';
          else if (step % 2 === 0) cell.dataset.beat = '';
          cell.tabIndex = pitch === selectedPitch && step === selectedStep ? 0 : -1;
          cell.setAttribute('role', 'gridcell');
          cell.setAttribute('aria-colindex', step + 2);
          cell.setAttribute('aria-label', tones[pitch] + '，' + locationText(step));
          cell.setAttribute('aria-selected', 'false');
          row.append(cell);
          cells.push(cell);
        }
        cellRows[pitch] = cells;
        rows.append(row);
      }
      grid.append(rows);
      if (hadCellFocus) focusCell(selectedStep, selectedPitch);
      else if (hadRulerFocus) rulerButtons[rulerStep].focus({ preventScroll: true });
      else if (hadKeyFocus) tineButtons[keyPitch].focus({ preventScroll: true });
      setPosition(position);
    }

    function changeHole(index, present) {
      const pitch = index % pitchCount;
      const step = Math.floor(index / pitchCount);
      cellRows[pitch][step].setAttribute('aria-selected', String(present));
    }

    function setScore(score) {
      if (!score || !Number.isInteger(score.steps) || score.steps < 1) return;
      if (score.steps !== steps) buildTape(score.steps);
      grid.setAttribute('aria-label', (score.title || '未命名') + '，纸带音符');
      const next = new Set();
      for (const { step, pitch } of score.notes) {
        if (Number.isInteger(step) && Number.isInteger(pitch) && step >= 0 && step < steps && pitch >= 0 && pitch < pitchCount) {
          next.add(step * pitchCount + pitch);
        }
      }
      for (const index of holes) if (!next.has(index)) changeHole(index, false);
      for (const index of next) if (!holes.has(index)) changeHole(index, true);
      holes = next;
    }

    function moveRuler(step) {
      rulerButtons[rulerStep].tabIndex = -1;
      rulerStep = Math.max(0, Math.min(steps - 1, step));
      const tick = rulerButtons[rulerStep];
      tick.tabIndex = 0;
      tick.focus({ preventScroll: true });
      scrollToStep(rulerStep);
    }

    function moveTine(pitch) {
      tineButtons[keyPitch].tabIndex = -1;
      keyPitch = Math.max(0, Math.min(pitchCount - 1, pitch));
      const tine = tineButtons[keyPitch];
      tine.tabIndex = 0;
      tine.focus({ preventScroll: true });
    }

    paper.addEventListener('click', (event) => {
      const target = event.target.closest('button');
      if (!target) return;
      const step = Number(target.dataset.step);
      const pitch = Number(target.dataset.pitch);
      if (target.classList.contains('pt-strip__cell')) {
        focusCell(step, pitch);
        onToggle?.(step, pitch);
      } else if (target.classList.contains('pt-strip__tine')) {
        moveTine(pitch);
        onAudition?.(pitch);
      } else if (target.classList.contains('pt-strip__tick')) {
        moveRuler(step);
        onSeek?.(step);
      }
    });

    paper.addEventListener('keydown', (event) => {
      const target = event.target;
      if (event.altKey || event.metaKey || target.tagName !== 'BUTTON') return;
      const { key } = event;
      // Preserve the native button's Space/Enter click without toggling global transport.
      if (key === ' ' || key === 'Enter') {
        event.stopPropagation();
        return;
      }
      if (target.classList.contains('pt-strip__cell')) {
        const jumps = {
          ArrowLeft: [selectedStep - 1, selectedPitch], ArrowRight: [selectedStep + 1, selectedPitch],
          ArrowUp: [selectedStep, selectedPitch + 1], ArrowDown: [selectedStep, selectedPitch - 1],
          Home: [0, selectedPitch], End: [steps - 1, selectedPitch],
          PageUp: [selectedStep - stepsPerBar, selectedPitch], PageDown: [selectedStep + stepsPerBar, selectedPitch]
        };
        if (!Object.hasOwn(jumps, key)) return;
        focusCell(...jumps[key]);
      } else if (target.classList.contains('pt-strip__tick')) {
        const jumps = { ArrowLeft: rulerStep - 1, ArrowRight: rulerStep + 1, Home: 0, End: steps - 1 };
        if (!Object.hasOwn(jumps, key)) return;
        moveRuler(jumps[key]);
        onSeek?.(rulerStep);
      } else if (target.classList.contains('pt-strip__tine')) {
        if (key !== 'ArrowUp' && key !== 'ArrowDown') return;
        moveTine(keyPitch + (key === 'ArrowUp' ? 1 : -1));
        onAudition?.(keyPitch);
      } else return;
      event.preventDefault();
      event.stopPropagation();
    });

    function setPlaying(playing) {
      isPlaying = Boolean(playing);
      paper.toggleAttribute('data-playing', isPlaying);
      if (isPlaying && position !== null) scrollToStep(position);
    }

    return { setScore, setPosition, setPlaying, focusCell };
  }

  window.PunchEditor = { mount };
})();
