(() => {
  'use strict';

  function init() {
    const el = id => document.getElementById(id);
    const collection = window.DarkroomCollection;
    const gallery = el('album-list');
    const detail = el('print-dialog');
    const remove = el('detail-remove');
    const removeLabel = Array.from(remove.childNodes);
    const slider = el('detail-slider');
    const message = el('album-message');
    const date = new Intl.DateTimeFormat('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit' });
    const toneNames = { neutral: '中性', warm: '暖调', cool: '冷调' };
    let records = [];
    let previewUrls = [];
    let selected = null;
    let detailUrl = null;
    let confirmTimer;
    let toastTimer;
    let queue = Promise.resolve();

    function enqueue(action) {
      const result = queue.then(action);
      queue = result.catch(() => {});
      return result;
    }

    function notify(text) {
      const toast = el('toast');
      const host = document.querySelector('dialog[open]') || document.body;
      if (toast.parentNode !== host) host.append(toast);
      clearTimeout(toastTimer);
      toast.textContent = text;
      toast.hidden = false;
      toast.classList.add('visible');
      toastTimer = setTimeout(() => {
        toast.classList.remove('visible');
        toast.hidden = true;
      }, 4200);
    }

    async function runButton(button, label, action) {
      if (button.disabled) return;
      const children = Array.from(button.childNodes);
      button.disabled = true;
      button.setAttribute('aria-busy', 'true');
      button.textContent = label;
      try {
        await action();
      } catch (error) {
        notify(error.message || '操作未完成，请再试一次。');
      } finally {
        button.replaceChildren(...children);
        button.removeAttribute('aria-busy');
        button.disabled = false;
      }
    }

    function printSettings(record) {
      const ev = Number(record.exposure);
      return `${ev > 0 ? '+' : ''}${ev} EV · ${record.grade} 号纸 · ${toneNames[record.tone] || '中性'}`;
    }

    function renderAlbum(next) {
      const cards = document.createDocumentFragment();
      const urls = [];
      for (const record of next) {
        const card = document.createElement('button');
        card.type = 'button';
        card.className = 'album-card';
        card.dataset.printId = String(record.id);
        const photo = document.createElement('span');
        photo.className = 'album-photo';
        const img = document.createElement('img');
        img.alt = '';
        img.loading = 'lazy';
        img.src = URL.createObjectURL(record.blob);
        urls.push(img.src);
        photo.append(img);
        const meta = document.createElement('span');
        meta.className = 'album-meta';
        const title = document.createElement('strong');
        title.textContent = record.title;
        const info = document.createElement('small');
        info.textContent = `${date.format(record.createdAt)} · ${printSettings(record)}`;
        meta.append(title, info);
        card.append(photo, meta);
        card.addEventListener('click', () => openDetail(record, card));
        cards.append(card);
      }
      gallery.replaceChildren(cards);
      for (const url of previewUrls) URL.revokeObjectURL(url);
      previewUrls = urls;
      records = next;
      el('album-count').textContent = String(next.length);
      el('album-empty').hidden = next.length !== 0;
      gallery.hidden = next.length === 0;
    }

    async function loadAlbum() {
      try {
        renderAlbum(await collection.list());
        message.hidden = true;
        message.replaceChildren();
      } catch (error) {
        el('album-empty').hidden = true;
        const retry = document.createElement('button');
        retry.type = 'button';
        retry.textContent = '重新读取';
        retry.addEventListener('click', () => {
          retry.disabled = true;
          enqueue(loadAlbum);
        });
        message.replaceChildren(error.message || '暂时无法读取本机相册。', ' ', retry);
        message.hidden = false;
      }
    }

    function showAlbum(open) {
      el('workbench-view').hidden = open;
      el('album-view').hidden = !open;
      const active = el(open ? 'open-album' : 'open-bench');
      const inactive = el(open ? 'open-bench' : 'open-album');
      active.setAttribute('aria-current', 'page');
      inactive.removeAttribute('aria-current');
      active.classList.add('is-active');
      inactive.classList.remove('is-active');
      if (open) enqueue(loadAlbum);
    }

    el('open-bench').addEventListener('click', () => showAlbum(false));
    el('open-album').addEventListener('click', () => showAlbum(true));
    el('first-print').addEventListener('click', () => {
      showAlbum(false);
      el('open-bench').focus();
    });

    for (const [id, saving] of [['save-print', true], ['download-print', false]]) {
      const button = el(id);
      button.addEventListener('click', () => runButton(button, saving ? '正在入册…' : '正在导出…', async () => {
        await window.DarkroomBench.ready;
        const print = await window.DarkroomBench.getPrint();
        if (saving) {
          await enqueue(async () => {
            const saved = await collection.save(print);
            renderAlbum([saved, ...records]);
            if (!message.hidden) await loadAlbum();
          });
          notify('印相已收入本机印相册。');
        } else {
          await collection.download(print);
          notify('PNG 相片已开始下载。');
        }
      }));
    }

    const openers = new WeakMap();
    function showDialog(dialog, opener) {
      if (dialog.open) return;
      openers.set(dialog, opener);
      dialog.showModal();
    }

    function prepareDialog(dialog, closeButton) {
      closeButton.addEventListener('click', () => dialog.close());
      const onBackdrop = event => {
        if (event.target !== dialog) return false;
        const box = dialog.getBoundingClientRect();
        return event.clientX < box.left || event.clientX > box.right ||
          event.clientY < box.top || event.clientY > box.bottom;
      };
      let startedOutside = false;
      dialog.addEventListener('pointerdown', event => { startedOutside = onBackdrop(event); });
      dialog.addEventListener('click', event => {
        if (startedOutside && onBackdrop(event)) dialog.close();
        startedOutside = false;
      });
      dialog.addEventListener('close', () => {
        if (dialog.open) return;
        const toast = el('toast');
        if (toast.parentNode === dialog) document.body.append(toast);
        let opener = openers.get(dialog);
        if (opener?.dataset.printId && !opener.isConnected) {
          opener = gallery.querySelector(`[data-print-id="${opener.dataset.printId}"]`) ||
            gallery.querySelector('button') || el('first-print');
        }
        opener?.focus({ preventScroll: true });
      });
    }

    const guide = el('guide-dialog');
    prepareDialog(guide, el('close-guide'));
    prepareDialog(detail, el('detail-close'));
    el('open-guide').addEventListener('click', event => showDialog(guide, event.currentTarget));

    function clearConfirm() {
      clearTimeout(confirmTimer);
      confirmTimer = undefined;
      remove.replaceChildren(...removeLabel);
    }

    const comparison = el('detail-comparison');
    function updateSplit() {
      comparison.style.setProperty('--split', `${slider.value}%`);
      comparison.querySelector('.sample-own').hidden = Number(slider.value) < 20;
      comparison.querySelector('.sample-original').hidden = Number(slider.value) > 80;
      slider.style.setProperty('--fill', `${slider.value}%`);
      slider.setAttribute('aria-valuetext', `相纸显影效果 ${slider.value}%`);
    }
    slider.addEventListener('input', updateSplit);
    function splitAtPointer(event) {
      const box = comparison.getBoundingClientRect();
      slider.value = String(Math.round(100 * (event.clientX - box.left) / box.width));
      updateSplit();
    }
    comparison.addEventListener('pointerdown', event => {
      if (!event.isPrimary || event.button !== 0 || slider.disabled) return;
      event.preventDefault();
      comparison.setPointerCapture(event.pointerId);
      slider.focus({ preventScroll: true });
      splitAtPointer(event);
    });
    comparison.addEventListener('pointermove', event => {
      if (comparison.hasPointerCapture(event.pointerId)) splitAtPointer(event);
    });
    comparison.addEventListener('dragstart', event => event.preventDefault());

    function openDetail(record, card) {
      if (detail.open) return;
      selected = record;
      clearConfirm();
      el('detail-title').textContent = record.title;
      el('detail-meta').textContent = [record.author, record.year, printSettings(record), date.format(record.createdAt)]
        .filter(Boolean).join(' · ');
      const original = (window.DarkroomPhotos || []).find(photo => photo.title === record.title);
      const originalImg = el('detail-original');
      function enableComparison(enabled) {
        originalImg.hidden = !enabled;
        slider.disabled = !enabled;
        el('compare-controls').hidden = !enabled;
        el('comparison-note').hidden = enabled;
        slider.value = enabled ? '50' : '100';
        updateSplit();
      }
      enableComparison(Boolean(original));
      originalImg.onerror = () => {
        if (selected === record) enableComparison(false);
      };
      if (original) originalImg.src = original.src;
      else originalImg.removeAttribute('src');
      detailUrl = URL.createObjectURL(record.blob);
      el('detail-print').src = detailUrl;
      showDialog(detail, card);
    }

    detail.addEventListener('close', () => {
      if (detail.open) return;
      clearConfirm();
      selected = null;
      el('detail-print').removeAttribute('src');
      if (detailUrl) URL.revokeObjectURL(detailUrl);
      detailUrl = null;
    });
    el('detail-save').addEventListener('click', event => {
      const record = selected;
      if (record) runButton(event.currentTarget, '正在导出…', async () => {
        await collection.downloadSaved(record);
        notify('JPEG 相片已开始下载。');
      });
    });
    remove.addEventListener('click', () => {
      const record = selected;
      if (!record || remove.disabled) return;
      if (!confirmTimer) {
        remove.textContent = '确认移除';
        confirmTimer = setTimeout(clearConfirm, 4500);
        return;
      }
      clearConfirm();
      runButton(remove, '正在移除…', async () => {
        await enqueue(async () => {
          await collection.remove(record.id);
          renderAlbum(records.filter(item => item.id !== record.id));
          if (!message.hidden) await loadAlbum();
        });
        if (detail.open && selected?.id === record.id) detail.close();
        notify('印相已从本机印相册移除。');
      });
    });

    showAlbum(false);
    enqueue(loadAlbum);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, { once: true });
  else init();
})();
