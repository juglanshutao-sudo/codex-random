(() => {
  'use strict';

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function carTag(id, cars) {
    const tag = element('span', 'studio-car-tag', id);
    tag.style.backgroundColor = cars[id].color;
    tag.style.color = cars[id].ink;
    return tag;
  }

  function showFormation(container, tracks, cars) {
    container.replaceChildren();
    tracks.forEach((track, index) => {
      const letter = 'ABC'[index];
      const row = element('div', 'studio-track');
      row.dataset.formationTrack = letter;
      row.setAttribute('role', 'img');
      row.setAttribute('aria-label', letter + ' 股道，' + (track.length ? track.join('、') + ' 号车' : '空轨'));
      row.append(element('b', 'studio-track-letter', letter));
      const rail = element('div', 'studio-rail');
      const capacity = index === 0 ? 5 : 3;
      rail.style.setProperty('--capacity', capacity);
      for (let i = 0; i < capacity - track.length; i++) {
        rail.append(element('span', 'studio-empty-bay', '·'));
      }
      for (const id of track) rail.append(carTag(id, cars));
      row.append(rail);
      container.append(row);
    });
  }

  function showTarget(container, order, cars) {
    container.replaceChildren();
    order.forEach((id, index) => {
      const slot = element('li', 'studio-slot');
      const fixed = index >= 3;
      slot.dataset.targetSlot = index + 1;
      if (fixed) slot.classList.add('studio-fixed');
      const number = String(index + 1).padStart(2, '0');
      slot.append(element('small', 'studio-position', number));
      if (id) {
        slot.dataset.car = id;
        slot.append(carTag(id, cars));
      } else {
        slot.append(element('span', 'studio-placeholder', '—'));
      }
      slot.setAttribute('aria-label', '第 ' + (index + 1) + ' 位，' +
        (id ? id + ' 号' + cars[id].name : '待选') + (fixed ? '，固定' : ''));
      slot.append(element('span', 'studio-slot-caption', fixed ? '固定' : id ? cars[id].name : '待选'));
      container.append(slot);
    });
  }

  function open({dialog, tracks, cars, engine, onPlay}) {
    const start = tracks.map(track => track.slice());
    const fixed = start[0].slice(-2);
    const picks = [];
    let issued = null;
    let redeemed = null;
    const root = element('div', 'yard-studio');
    root.innerHTML = `
      <h2 id="dialog-title">制单室</h2>
      <div class="studio-tabs" role="tablist" aria-label="制单室业务">
        <button type="button" role="tab" id="studio-tab-create" aria-controls="studio-create" aria-selected="true">开货单</button>
        <button type="button" role="tab" id="studio-tab-redeem" aria-controls="studio-redeem" aria-selected="false" tabindex="-1">兑货票</button>
      </div>
      <section id="studio-create" class="studio-panel" role="tabpanel" aria-labelledby="studio-tab-create">
        <div class="studio-head"><h3>起始站位</h3><span>道岔端 → 车挡端</span></div>
        <div id="studio-start" class="studio-formation"></div>
        <div class="studio-head"><h3>A 股道目标</h3></div>
        <ol id="studio-target" class="studio-target" aria-label="A 股道目标顺序"></ol>
        <p class="studio-note">B、C 两道合计只能容纳 6 节车，A 道最右两节固定在第 4、5 位。</p>
        <div class="studio-head"><h3>按顺序选前三节</h3></div>
        <div id="studio-cars" class="studio-picker" role="group" aria-label="可选车厢"></div>
        <div class="studio-edit">
          <button class="studio-link" type="button" id="studio-undo">撤回一节</button>
          <button class="studio-link" type="button" id="studio-clear">清空所选</button>
          <span id="studio-pick-count" aria-live="polite"></span>
        </div>
        <p id="studio-issue-status" class="studio-status" role="status"></p>
        <div id="studio-issued" class="studio-issued" hidden>
          <label for="studio-code">货票码</label>
          <div class="studio-code-row">
            <input id="studio-code" type="text" readonly spellcheck="false">
            <button type="button" class="tool" id="studio-copy">复制</button>
          </div>
          <p id="studio-copy-status" class="studio-status" role="status"></p>
          <button type="button" class="tool primary studio-play" id="studio-play-create">开始调度</button>
        </div>
      </section>
      <section id="studio-redeem" class="studio-panel" role="tabpanel" aria-labelledby="studio-tab-redeem" hidden>
        <label for="studio-import">货票码</label>
        <input id="studio-import" class="studio-import" type="text" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="粘贴货票码" aria-describedby="studio-import-status">
        <p id="studio-import-status" class="studio-status" role="status">输入后可核对起始站位和目标顺序。</p>
        <div id="studio-import-preview" hidden>
          <div class="studio-head"><h3>起始站位</h3><span>道岔端 → 车挡端</span></div>
          <div id="studio-import-formation" class="studio-formation"></div>
          <div class="studio-head"><h3>A 股道目标</h3></div>
          <ol id="studio-import-target" class="studio-target" aria-label="A 股道目标顺序"></ol>
        </div>
        <button type="button" class="tool primary studio-play" id="studio-play-redeem" disabled>开始调度</button>
      </section>`;
    const get = id => root.querySelector('#' + id);
    const createTab = get('studio-tab-create');
    const redeemTab = get('studio-tab-redeem');
    const createPanel = get('studio-create');
    const redeemPanel = get('studio-redeem');
    const input = get('studio-import');
    const code = get('studio-code');
    const issueStatus = get('studio-issue-status');
    const copyStatus = get('studio-copy-status');
    const importStatus = get('studio-import-status');
    const picker = get('studio-cars');

    function selectTab(tab) {
      for (const item of [createTab, redeemTab]) {
        const active = item === tab;
        item.setAttribute('aria-selected', String(active));
        item.tabIndex = active ? 0 : -1;
      }
      createPanel.hidden = tab !== createTab;
      redeemPanel.hidden = tab !== redeemTab;
      tab.focus();
    }
    for (const tab of [createTab, redeemTab]) {
      tab.addEventListener('click', () => selectTab(tab));
      tab.addEventListener('keydown', event => {
        let next;
        if (event.key === 'Home') next = createTab;
        else if (event.key === 'End') next = redeemTab;
        else if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
          next = tab === createTab ? redeemTab : createTab;
        }
        if (next) {
          event.preventDefault();
          selectTab(next);
        }
      });
    }

    function updateIssue() {
      const target = [picks[0], picks[1], picks[2], ...fixed];
      showTarget(get('studio-target'), target, cars);
      const complete = picks.length === 3;
      issued = complete ? engine.issue(start, target) : null;
      for (const button of picker.children) {
        const id = Number(button.dataset.pickCar);
        const picked = picks.includes(id);
        button.setAttribute('aria-pressed', String(picked));
        button.setAttribute('aria-disabled', String(picked || complete));
      }
      get('studio-pick-count').textContent = '已选 ' + picks.length + ' / 3';
      get('studio-undo').disabled = get('studio-clear').disabled = !picks.length;
      get('studio-issued').hidden = !issued;
      code.value = issued ? issued.code : '';
      copyStatus.textContent = '';
      issueStatus.classList.toggle('studio-error', complete && !issued);
      if (!complete) issueStatus.textContent = '';
      else if (issued) issueStatus.textContent = '货单已开好，最短 ' + issued.optimum + ' 步。';
      else {
        const solved = target.every((id, index) => start[0][index] === id);
        issueStatus.textContent = (solved ? '这组车已经全部就位。' : '从起始站位无法调出这个顺序。') + '请撤回或清空后重选。';
      }
    }

    for (const id of start.flat().filter(id => !fixed.includes(id)).sort((a, b) => a - b)) {
      const button = element('button', 'studio-car-option');
      button.type = 'button';
      button.dataset.pickCar = id;
      button.setAttribute('aria-label', id + ' 号' + cars[id].name);
      button.append(carTag(id, cars), element('span', '', cars[id].name));
      button.addEventListener('click', () => {
        if (picks.length < 3 && !picks.includes(id)) {
          picks.push(id);
          updateIssue();
        }
      });
      picker.append(button);
    }
    function removePicks(all) {
      if (all) picks.length = 0;
      else picks.pop();
      updateIssue();
      if (!picks.length) picker.firstElementChild.focus();
    }
    get('studio-undo').addEventListener('click', () => removePicks(false));
    get('studio-clear').addEventListener('click', () => removePicks(true));

    get('studio-copy').addEventListener('click', async () => {
      if (!issued) return;
      const ticket = issued.code;
      try {
        await navigator.clipboard.writeText(ticket);
        if (code.value === ticket) copyStatus.textContent = '货票码已复制。';
      } catch {
        if (!dialog.open || !root.isConnected || createPanel.hidden || code.value !== ticket) return;
        code.focus();
        code.select();
        copyStatus.textContent = '货票码已选中，请使用设备的复制功能。';
      }
    });

    function play(level) {
      if (!level) return;
      onPlay(level);
      if (dialog.open && root.isConnected) dialog.close();
    }
    get('studio-play-create').addEventListener('click', () => play(issued));
    get('studio-play-redeem').addEventListener('click', () => play(redeemed));
    input.addEventListener('input', () => {
      const text = input.value.trim();
      redeemed = text ? engine.redeem(text) : null;
      const invalid = Boolean(text && !redeemed);
      input.setAttribute('aria-invalid', String(invalid));
      importStatus.classList.toggle('studio-error', invalid);
      get('studio-import-preview').hidden = !redeemed;
      get('studio-play-redeem').disabled = !redeemed;
      if (redeemed) {
        showFormation(get('studio-import-formation'), redeemed.initial, cars);
        showTarget(get('studio-import-target'), redeemed.target, cars);
        importStatus.textContent = '货票有效，最短 ' + redeemed.optimum + ' 步。';
      } else {
        importStatus.textContent = invalid ? '货票码无效，请核对后重新输入。' : '输入后可核对起始站位和目标顺序。';
      }
    });

    showFormation(get('studio-start'), start, cars);
    updateIssue();
    dialog.querySelector('#dialog-content').replaceChildren(root);
    dialog.setAttribute('aria-labelledby', 'dialog-title');
    if (!dialog.open) dialog.showModal();
    createTab.focus({preventScroll: true});
  }

  window.YardStudio = Object.freeze({open});
})();
