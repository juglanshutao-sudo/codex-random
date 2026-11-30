(() => {
  'use strict';

  const axes = { warp: '经线', weft: '纬线' };
  const letters = 'ABCD';
  const maxLength = 32;
  const sessions = new WeakMap();

  function open(dialog, source, onApply) {
    sessions.get(dialog)?.abort();
    const events = new AbortController();
    sessions.set(dialog, events);
    const listen = (type, callback) => dialog.addEventListener(type, callback, { signal: events.signal });
    const draft = { ...source, ...window.LoomEngine.clone(source) };
    const brush = { warp: draft.warpOrder[0], weft: draft.weftOrder[0] };
    const opener = document.activeElement;
    const id = dialog.id || 'yarn-dialog';
    let axis = 'warp';

    dialog.classList.add('yarn-sheet');
    dialog.setAttribute('aria-labelledby', id + '-title');
    dialog.innerHTML = `
      <header class="ys-header">
        <h2 id="${id}-title">编辑纱序</h2>
        <button type="button" class="ys-close" data-action="cancel" aria-label="关闭纱序编辑器">×</button>
      </header>
      <div class="ys-body">
        <div class="ys-tabs" role="tablist" aria-label="纱线方向">
          ${Object.entries(axes).map(([key, label]) => `
            <button type="button" role="tab" data-axis="${key}" id="${id}-${key}" aria-controls="${id}-panel">${label}</button>
          `).join('')}
        </div>
        <section id="${id}-panel" role="tabpanel" class="ys-panel">
          <fieldset class="ys-palette">
            <legend>选取纱色</legend>
            <div class="ys-palette-grid">
              ${Array.from(letters, (letter, i) => `
                <label class="ys-yarn">
                  <input type="radio" name="${id}-brush" value="${i}" aria-label="纱色 ${letter}">
                  <span class="ys-sample"></span><span class="ys-letter">${letter}</span>
                </label>
              `).join('')}
            </div>
          </fieldset>
          <label class="ys-change-color">
            <input type="color"><span class="ys-color-label"></span><code></code>
          </label>
          <div class="ys-order">
            <div class="ys-order-title">
              <h3>循环纱序</h3>
              <div class="ys-stepper">
                <button type="button" data-action="remove">−</button>
                <span class="ys-count"></span>
                <button type="button" data-action="add">+</button>
              </div>
            </div>
            <p class="ys-help">选好纱色，再点下方纱线换色。整组顺序会循环排列。</p>
            <div class="ys-slots" role="group"></div>
          </div>
        </section>
      </div>
      <footer class="ys-footer">
        <button type="button" data-action="cancel">取消</button>
        <button type="button" class="ys-apply" data-action="apply">应用纱序</button>
      </footer>`;

    const find = selector => dialog.querySelector(selector);
    const tabs = [...dialog.querySelectorAll('[role="tab"]')];
    const samples = [...dialog.querySelectorAll('.ys-yarn')];
    const slots = find('.ys-slots');
    const picker = find('[type="color"]');
    const order = () => draft[axis + 'Order'];
    const colors = () => draft[axis + 'Colors'];

    function updateSlot(button, index) {
      const colorIndex = order()[index];
      const accessibleName = `第 ${index + 1} 根${axes[axis]}，纱色 ${letters[colorIndex]}`;
      button.style.setProperty('--ys-yarn', colors()[colorIndex]);
      button.setAttribute('aria-label', accessibleName);
      button.title = accessibleName;
      button.querySelector('b').textContent = letters[colorIndex];
    }

    function drawOrder() {
      const fragment = document.createDocumentFragment();
      order().forEach((_, index) => {
        const button = document.createElement('button');
        button.type = 'button';
        button.dataset.slot = index;
        button.innerHTML = `<i></i><span>${index + 1}<b></b></span>`;
        updateSlot(button, index);
        fragment.appendChild(button);
      });
      slots.replaceChildren(fragment);
      slots.setAttribute('aria-label', axes[axis] + '循环纱序');
      find('.ys-count').textContent = order().length + ' 根';
      const add = find('[data-action="add"]');
      const remove = find('[data-action="remove"]');
      add.setAttribute('aria-label', '增加一根' + axes[axis]);
      remove.setAttribute('aria-label', '移除末根' + axes[axis]);
      add.disabled = order().length >= maxLength;
      remove.disabled = order().length <= 1;
    }

    function drawPalette() {
      samples.forEach((label, i) => {
        label.querySelector('input').checked = brush[axis] === i;
        label.style.setProperty('--ys-yarn', colors()[i]);
      });
      const name = '修改纱色 ' + letters[brush[axis]];
      find('.ys-color-label').textContent = name;
      picker.setAttribute('aria-label', name);
      picker.value = colors()[brush[axis]];
      find('.ys-change-color code').textContent = picker.value.toUpperCase();
    }

    function switchAxis(key) {
      axis = key;
      tabs.forEach(tab => {
        const selected = tab.dataset.axis === axis;
        tab.setAttribute('aria-selected', selected);
        tab.tabIndex = selected ? 0 : -1;
      });
      find('[role="tabpanel"]').setAttribute('aria-labelledby', id + '-' + key);
      drawPalette();
      drawOrder();
    }

    listen('close', () => {
      events.abort();
      if (opener instanceof HTMLElement && opener.isConnected &&
          (document.activeElement === document.body || dialog.contains(document.activeElement))) {
        opener.focus({ preventScroll: true });
      }
    });

    listen('click', event => {
      const target = event.target;
      if (target === dialog) {
        const bounds = dialog.getBoundingClientRect();
        if (event.clientX < bounds.left || event.clientX > bounds.right ||
            event.clientY < bounds.top || event.clientY > bounds.bottom) dialog.close();
        return;
      }
      const tab = target.closest('[data-axis]');
      if (tab) return switchAxis(tab.dataset.axis);
      const cell = target.closest('[data-slot]');
      if (cell) {
        const index = Number(cell.dataset.slot);
        order()[index] = brush[axis];
        updateSlot(cell, index);
        return;
      }
      const action = target.closest('[data-action]')?.dataset.action;
      if (action === 'apply') {
        dialog.close();
        onApply(draft);
      } else if (action === 'cancel') {
        dialog.close();
      } else if (action === 'add' && order().length < maxLength) {
        order().push(brush[axis]);
        drawOrder();
      } else if (action === 'remove' && order().length > 1) {
        order().pop();
        drawOrder();
      }
    });

    listen('change', event => {
      if (!event.target.matches('[type="radio"]')) return;
      brush[axis] = Number(event.target.value);
      drawPalette();
    });
    function recolor(event) {
      if (event.target !== picker) return;
      colors()[brush[axis]] = picker.value;
      drawPalette();
      Array.from(slots.children).forEach(updateSlot);
    }
    listen('input', recolor);
    listen('change', recolor);

    listen('keydown', event => {
      if (event.target.matches('[role="tab"]') &&
          ['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) {
        event.preventDefault();
        const opposite = axis === 'warp' ? 'weft' : 'warp';
        switchAxis(event.key === 'Home' ? 'warp' : event.key === 'End' ? 'weft' : opposite);
        tabs.find(tab => tab.dataset.axis === axis).focus();
      } else if (event.target.matches('[data-slot]')) {
        const index = Number(event.target.dataset.slot);
        const last = slots.children.length - 1;
        const neighbors = { ArrowLeft: index - 1, ArrowRight: index + 1, Home: 0, End: last };
        if (!(event.key in neighbors)) return;
        event.preventDefault();
        slots.children[Math.max(0, Math.min(last, neighbors[event.key]))].focus();
      }
    });

    switchAxis('warp');
    if (!dialog.open) dialog.showModal();
    tabs[0].focus({ preventScroll: true });
  }

  window.LoomYarns = { open };
})();
