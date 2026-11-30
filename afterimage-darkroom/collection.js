(() => {
  'use strict';

  const storeName = 'prints';

  function storageError(cause) {
    const message = cause?.name === 'QuotaExceededError'
      ? '本机存储空间已满。请导出并删除不再需要的相片后重试。'
      : '无法访问暗房的本地存储。请允许浏览器使用本地存储，或将相片下载到设备。';
    return new Error(message, { cause });
  }

  function openCollection() {
    return new Promise((resolve, reject) => {
      let request;
      try {
        request = window.indexedDB.open('afterimage-darkroom', 1);
      } catch (cause) {
        reject(storageError(cause));
        return;
      }
      let blocked = false;
      request.onblocked = () => {
        blocked = true;
        reject(new Error('其他页面正在使用暗房存储。请关闭其他暗房页面后重试。'));
      };
      request.onupgradeneeded = () => {
        request.result.createObjectStore(storeName, { keyPath: 'id', autoIncrement: true });
      };
      request.onerror = () => reject(storageError(request.error));
      request.onsuccess = () => {
        const db = request.result;
        if (blocked) {
          db.close();
          return;
        }
        db.onversionchange = () => db.close();
        resolve(db);
      };
    });
  }

  async function readOrWrite(mode, operation) {
    const db = await openCollection();
    try {
      return await new Promise((resolve, reject) => {
        const transaction = db.transaction(storeName, mode);
        const request = operation(transaction.objectStore(storeName));
        transaction.oncomplete = () => resolve(request.result);
        transaction.onabort = () => reject(transaction.error || request.error);
      });
    } catch (cause) {
      throw storageError(cause);
    } finally {
      db.close();
    }
  }

  function encode(canvas, mime, quality) {
    return new Promise((resolve, reject) => {
      const failed = () => reject(new Error('无法生成相片文件。请重新显影后再试。'));
      try {
        canvas.toBlob(blob => {
          if (blob?.size && blob.type === mime) resolve(blob);
          else failed();
        }, mime, quality);
      } catch {
        failed();
      }
    });
  }

  async function save({ canvas, title, author, year, exposure, grade, tone }) {
    const createdAt = Date.now();
    const blob = await encode(canvas, 'image/jpeg', 0.88);
    const record = { title, author, year, exposure, grade, tone, createdAt, blob };
    const id = await readOrWrite('readwrite', store => store.add(record));
    return { ...record, id };
  }

  async function list() {
    const records = await readOrWrite('readonly', store => store.getAll());
    return records.sort((a, b) => b.createdAt - a.createdAt || b.id - a.id);
  }

  async function remove(id) {
    await readOrWrite('readwrite', store => store.delete(Number(id)));
  }

  function downloadBlob(blob, title, extension) {
    const stem = String(title || '').trim().replace(/[<>:"/\\|?*\u0000-\u001f\u007f]/g, '-')
      .slice(0, 120).replace(/[.\s]+$/, '') || '暗房相片';
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    try {
      link.href = url;
      link.download = stem + '.' + extension;
      document.body.append(link);
      link.click();
    } finally {
      link.remove();
      // Some browsers start consuming the URL after dispatching the click.
      window.setTimeout(() => URL.revokeObjectURL(url), 60000);
    }
  }

  async function download({ canvas, title }) {
    const blob = await encode(canvas, 'image/png');
    downloadBlob(blob, title, 'png');
  }

  async function downloadSaved({ blob, title }) {
    downloadBlob(blob, title, 'jpg');
  }

  window.DarkroomCollection = { save, list, remove, download, downloadSaved };
})();
