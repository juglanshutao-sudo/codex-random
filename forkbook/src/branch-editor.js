(() => {
  'use strict';

  function mount(holder, { getBook, getIndex, change }) {
    const panel = document.createElement('section');
    panel.className = 'branch-editor';
    panel.setAttribute('aria-label', '故事分支');
    panel.innerHTML = `
      <div class="branch-heading">
        <h3>本页选项</h3>
        <button type="button" class="branch-add" data-branch-add>＋ 添加选项</button>
      </div>
      <div class="branch-columns" aria-hidden="true"><span>选项文字</span><span>翻到</span></div>
      <div class="branch-rows"></div>
      <p class="branch-ending">本页是结局。</p>
      <p class="branch-hint" role="status"></p>
      <section class="branch-summary" data-branch-summary aria-label="全书路线检查" aria-live="polite"></section>`;
    holder.replaceChildren(panel);

    const rows = panel.querySelector('.branch-rows');
    const columns = panel.querySelector('.branch-columns');
    const add = panel.querySelector('[data-branch-add]');
    const ending = panel.querySelector('.branch-ending');
    const hint = panel.querySelector('.branch-hint');
    const summary = panel.querySelector('[data-branch-summary]');
    const choices = () => getBook().pages[getIndex()].choices;

    function drawSummary() {
      const pages = getBook().pages;
      const { reachable, unreachable, endings, trapped } = globalThis.ForkRoutes.analyze(pages);
      const heading = document.createElement('div');
      heading.className = 'branch-summary-heading';
      const title = document.createElement('h4');
      title.textContent = '路线检查';
      const count = document.createElement('span');
      count.textContent = `从第 1 页可达 ${reachable.length}/${pages.length} 页`;
      heading.append(title, count);

      const details = document.createElement('ul');
      function addState(key, label, numbers) {
        const item = document.createElement('li');
        item.dataset.branchState = key;
        const term = document.createElement('strong');
        term.textContent = label;
        const value = document.createElement('span');
        value.textContent = numbers.length ? `第 ${numbers.join('、')} 页` : '无';
        item.append(term, value);
        details.append(item);
      }
      addState('endings', '可达结局', endings);
      if (unreachable.length) addState('unreachable', '从起点到不了', unreachable);
      if (trapped.length) addState('trapped', '到不了结局', trapped);
      summary.replaceChildren(heading, details);
    }

    function replaceChoice(position, fields) {
      const next = choices().map((choice, i) => i === position ? { ...choice, ...fields } : choice);
      change(next);
      drawSummary();
    }

    function makeRow(choice, position) {
      const row = document.createElement('div');
      row.className = 'branch-row';
      const number = position + 1;
      const name = document.createElement('input');
      name.type = 'text';
      name.maxLength = 8;
      name.autocomplete = 'off';
      name.dataset.branchLabel = position;
      name.value = choice.label;
      name.setAttribute('aria-label', `选项 ${number} 文字，最多 8 字`);
      function commitLabel() {
        const savedLabel = choices()[position].label;
        const label = name.value.trim();
        if (!label || label.length > 8) {
          name.value = savedLabel;
          hint.textContent = '选项文字需为 1 至 8 字，已恢复原文字。';
          return;
        }
        hint.textContent = '';
        name.value = label;
        if (label !== savedLabel) replaceChoice(position, { label });
      }
      name.addEventListener('change', commitLabel);
      name.addEventListener('keydown', event => {
        if (event.key === 'Enter' && !event.isComposing && event.keyCode !== 229) {
          event.preventDefault();
          commitLabel();
        }
      });

      const target = document.createElement('select');
      target.dataset.branchTarget = position;
      target.setAttribute('aria-label', `选项 ${number} 翻到哪一页`);
      getBook().pages.forEach((_, index) => {
        const option = document.createElement('option');
        option.value = String(index + 1);
        option.textContent = `第 ${index + 1} 页`;
        target.append(option);
      });
      target.value = String(choice.to);
      target.addEventListener('change', () => {
        replaceChoice(position, { to: Number(target.value) });
      });

      const remove = document.createElement('button');
      remove.type = 'button';
      remove.dataset.branchRemove = position;
      remove.className = 'branch-remove';
      remove.textContent = '×';
      remove.setAttribute('aria-label', `删除选项 ${number}`);
      remove.title = '删除选项';
      remove.addEventListener('click', () => {
        change(choices().filter((_, index) => index !== position));
        refresh();
        const next = rows.querySelector(`[data-branch-remove="${position}"]`);
        (next || add).focus();
      });
      row.append(name, target, remove);
      return row;
    }

    function refresh() {
      const current = choices();
      rows.replaceChildren(...current.map(makeRow));
      add.disabled = current.length >= 2;
      columns.hidden = current.length === 0;
      ending.hidden = current.length !== 0;
      hint.textContent = '';
      drawSummary();
    }

    add.addEventListener('click', () => {
      const current = choices();
      if (current.length >= 2) return;
      const total = getBook().pages.length;
      const candidates = Array.from({ length: total }, (_, offset) => (getIndex() + offset + 1) % total + 1);
      const to = candidates.find(page => current.every(choice => choice.to !== page));
      const label = ['继续前行', '换条路走'].find(text => current.every(choice => choice.label !== text));
      change([...current, { label, to }]);
      refresh();
      const input = rows.querySelector(`[data-branch-label="${current.length}"]`);
      input.focus();
      input.select();
    });

    refresh();
    return { refresh };
  }

  globalThis.BranchEditor = Object.freeze({ mount });
})();
