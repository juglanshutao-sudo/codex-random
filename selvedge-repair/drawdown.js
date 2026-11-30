(function () {
  'use strict';

  const SIZE = 8;
  const number = value => String(value + 1).padStart(2, '0');

  function yarnInk(hex) {
    const [r, g, b] = hex.slice(1).match(/../g).map(channel => {
      const srgb = parseInt(channel, 16) / 255;
      return srgb <= 0.04045 ? srgb / 12.92 : ((srgb + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.179 ? '#161712' : '#fffdf4';
  }

  function element(tag, className, text) {
    const el = document.createElement(tag);
    el.className = className;
    if (text !== undefined) el.textContent = text;
    return el;
  }

  function mount(host) {
    host.classList.add('dd-host');
    const layout = element('div', 'dd-layout');
    const grid = element('div', 'dd-grid');
    grid.setAttribute('role', 'grid');
    grid.setAttribute('aria-label', '经纬组织图，方向键选择交织点');
    const header = element('div', 'dd-row');
    header.setAttribute('role', 'row');
    const corner = element('span', 'dd-axis dd-corner');
    corner.setAttribute('role', 'columnheader');
    corner.setAttribute('aria-label', '纬线行，经线列');
    header.append(corner);
    const colLabels = [];
    const rowLabels = [];
    const cells = [];
    for (let end = 0; end < SIZE; end++) {
      const label = element('span', 'dd-axis', String(end + 1));
      label.setAttribute('role', 'columnheader');
      label.setAttribute('aria-label', '经线 ' + (end + 1));
      colLabels.push(label);
      header.append(label);
    }
    grid.append(header);
    for (let pick = 0; pick < SIZE; pick++) {
      const row = element('div', 'dd-row');
      row.setAttribute('role', 'row');
      const label = element('span', 'dd-axis', String(pick + 1));
      label.setAttribute('role', 'rowheader');
      label.setAttribute('aria-label', '纬线 ' + (pick + 1));
      rowLabels.push(label);
      row.append(label);
      cells[pick] = [];
      for (let end = 0; end < SIZE; end++) {
        const cell = element('button', 'dd-cell');
        cell.type = 'button';
        cell.setAttribute('role', 'gridcell');
        cell.dataset.end = end;
        cell.dataset.pick = pick;
        cell.tabIndex = -1;
        cells[pick].push(cell);
        row.append(cell);
      }
      grid.append(row);
    }
    const inspector = element('div', 'dd-inspector');
    inspector.append(element('div', 'dd-label', '当前交织点'));
    const coordinate = element('div', 'dd-coordinate');
    const yarn = element('div', 'dd-yarn');
    const chip = element('span', 'dd-chip');
    chip.setAttribute('aria-hidden', 'true');
    const yarnLabel = element('span', '');
    yarn.append(chip, yarnLabel);
    const mechanism = element('div', 'dd-mechanism');
    const key = element('div', 'dd-key');
    const warpKey = element('span', 'dd-key-item', '经浮');
    const weftKey = element('span', 'dd-key-item', '纬浮');
    key.append(warpKey, weftKey);
    inspector.append(coordinate, yarn, mechanism, key);
    layout.append(grid, inspector);
    host.replaceChildren(layout);

    let draft;
    let end = 0;
    let pick = 0;

    function select(nextEnd, nextPick) {
      if (!draft) return;
      cells[pick][end].setAttribute('aria-selected', 'false');
      cells[pick][end].tabIndex = -1;
      colLabels[end].classList.remove('dd-current');
      rowLabels[pick].classList.remove('dd-current');

      end = nextEnd;
      pick = nextPick;
      const cell = cells[pick][end];
      cell.tabIndex = 0;
      cell.setAttribute('aria-selected', 'true');
      colLabels[end].classList.add('dd-current');
      rowLabels[pick].classList.add('dd-current');
      coordinate.textContent = '经 ' + number(end) + ' × 纬 ' + number(pick);
      const warp = cell.dataset.top === 'warp';
      chip.style.backgroundColor = cell.style.backgroundColor;
      yarnLabel.textContent = warp ? '经线在上' : '纬线在上';
      mechanism.textContent = (draft.threading[end] + 1) + ' 号综框 · ' + (draft.treadling[pick] + 1) + ' 号踏板';
    }

    function selectTarget(event) {
      const cell = event.target.closest('.dd-cell');
      if (cell) select(Number(cell.dataset.end), Number(cell.dataset.pick));
    }
    grid.addEventListener('focusin', selectTarget);
    grid.addEventListener('click', selectTarget);
    grid.addEventListener('keydown', event => {
      if (!draft || !event.target.matches('.dd-cell')) return;
      let x = end;
      let y = pick;
      switch (event.key) {
        case 'ArrowLeft': x--; break;
        case 'ArrowRight': x++; break;
        case 'ArrowUp': y--; break;
        case 'ArrowDown': y++; break;
        case 'Home': x = 0; if (event.ctrlKey) y = 0; break;
        case 'End': x = SIZE - 1; if (event.ctrlKey) y = SIZE - 1; break;
        default: return;
      }
      event.preventDefault();
      cells[Math.min(SIZE - 1, Math.max(0, y))][Math.min(SIZE - 1, Math.max(0, x))].focus();
    });

    function update(nextDraft) {
      draft = nextDraft;
      for (let y = 0; y < SIZE; y++) {
        for (let x = 0; x < SIZE; x++) {
          const cell = cells[y][x];
          const warp = window.Weave.warpOnTop(draft, x, y);
          const color = warp ? draft.warpColors[draft.warpOrder[x]] : draft.weftColors[draft.weftOrder[y]];
          cell.style.backgroundColor = color;
          cell.style.color = yarnInk(color);
          cell.dataset.top = warp ? 'warp' : 'weft';
          cell.setAttribute('aria-label', '经线 ' + (x + 1) + '，纬线 ' + (y + 1) + '，' +
            (warp ? '经线在上' : '纬线在上') + '，' + (draft.threading[x] + 1) + ' 号综框，' +
            (draft.treadling[y] + 1) + ' 号踏板');
          cell.setAttribute('aria-selected', String(x === end && y === pick));
        }
      }
      select(end, pick);
    }

    return {update, focus: () => cells[pick][end].focus()};
  }

  window.Drawdown = {mount};
})();
